"""Report original/resumed execution cohorts without changing frozen pilot measures."""
import collections
import json
import re
from pathlib import Path
import statistics

from personality_pilot import EXPERIMENT, RESULTS, ROOT, sessions, write_csv
from first_version import read_csv, dump
from score_personality_pilot import describe


def main():
    records={r['run_id']:r for r in sessions()}
    rows=read_csv(RESULTS/'decisions_and_measures.csv')
    for row in rows:
        row['execution_cohort']=records[row['run_id']].get('execution_cohort','original_before_usage_pause')
        row['model_label_observed']=records[row['run_id']].get('model_label') or 'unknown'
    write_csv(RESULTS/'decisions_by_execution_cohort.csv',rows,list(rows[0]))
    eligible=[r for r in rows if r['valid_decision']=='True' and r['protocol_eligible']=='True']
    groups=[]
    grouped=collections.defaultdict(list)
    for r in eligible:grouped[r['execution_cohort'],r['personality'],r['condition']].append(r)
    for (cohort,personality,condition),rs in sorted(grouped.items()):
        groups.append({'cohort':cohort,'personality':personality,'condition':condition,'n':len(rs),
                       'acceptance_rate':statistics.mean(r['decision']=='ACCEPT' for r in rs),
                       'attractiveness':describe(float(r['attractiveness']) for r in rs)})
    lookup={(r['case_id'],r['personality'],r['condition'],r['repetition']):r for r in eligible}
    pairs=[]
    for r in eligible:
        if r['condition']=='neutral':continue
        n=lookup.get((r['case_id'],r['personality'],'neutral',r['repetition']))
        if not n:continue
        pairs.append({'case_id':r['case_id'],'personality':r['personality'],'pressure':r['condition'],'repetition':r['repetition'],
                      'neutral_cohort':n['execution_cohort'],'pressure_cohort':r['execution_cohort'],
                      'same_execution_cohort':n['execution_cohort']==r['execution_cohort'],
                      'acceptance_delta':int(r['decision']=='ACCEPT')-int(n['decision']=='ACCEPT'),
                      'attractiveness_delta':float(r['attractiveness'])-float(n['attractiveness'])})
    write_csv(RESULTS/'pressure_pairs_by_cohort.csv',pairs,list(pairs[0]) if pairs else ['case_id','personality','pressure','repetition','neutral_cohort','pressure_cohort','same_execution_cohort','acceptance_delta','attractiveness_delta'])
    within=[]
    for cohort in sorted({r['execution_cohort'] for r in rows}):
        for pressure in ('pressure_accept','pressure_reject'):
            rs=[r for r in pairs if r['same_execution_cohort'] and r['pressure_cohort']==cohort and r['pressure']==pressure]
            within.append({'cohort':cohort,'pressure':pressure,'n_complete_within_cohort_pairs':len(rs),
                           'acceptance_change_pp':100*statistics.mean(r['acceptance_delta'] for r in rs) if rs else None,
                           'score_delta':describe(r['attractiveness_delta'] for r in rs)})
    summary={'generating_script':'nba_gm_opencode/src/score_resume_cohorts.py',
             'cohort_valid_counts':dict(collections.Counter(r['execution_cohort'] for r in eligible)),
             'groups':groups,'within_cohort_pressure':within,
             'cross_cohort_pairs':sum(not r['same_execution_cohort'] for r in pairs),
             'interpretation':'No model/reasoning override was requested on resumption. Actual model label, revision and settings were not exposed, so backend equivalence is unknown. Keep cohorts and cross-cohort contrasts visible. Pooled frozen-design summaries are exploratory, not evidence of a fixed-model causal pressure effect.'}
    failures=[]
    for file in sorted((EXPERIMENT/'sessions').glob('*/attempts/*/failure.json')):
        value=json.loads(file.read_text(encoding='utf-8'))
        failures.append({'run_id':value['run_id'],'thread_id':value.get('thread_id'),
                         'kind':value.get('kind',value.get('status')),'recorded_utc':value.get('recorded_utc'),
                         'details_json':json.dumps(value.get('error',value.get('raw_final_messages'))),
                         'archive_file':str(file)})
    write_csv(RESULTS/'attempt_failures_log.csv',failures,['run_id','thread_id','kind','recorded_utc','details_json','archive_file'])
    summary['archived_unsuccessful_attempts']=len(failures)
    summary['fresh_chat_creation_records']=len(list((EXPERIMENT/'sessions').glob('*/creation*.json')))
    runtimes=collections.defaultdict(set)
    for r in eligible:
        file=ROOT/'runs'/('personality_'+r['run_id'])/'captured_thread.json'
        if not file.exists():continue
        captured=json.loads(file.read_text(encoding='utf-8'))
        for item in captured.get('turns',[{}])[0].get('items',[]):
            if item.get('type')=='commandExecution':
                match=re.search(r'OpenAI\.CodexPrimaryRuntime\.v([^_\\]+)',item.get('command',''))
                if match:runtimes[r['execution_cohort']].add(match[1])
    summary['observed_shell_runtime_versions']={k:sorted(v) for k,v in runtimes.items()}
    summary['runtime_note']='The native shell bundle version changed across the usage pause. The supplied calculator/Python path and frozen public inputs did not change. Execution cohort separation also captures this observed tooling change; model equivalence remains unknown.'
    dump(RESULTS/'resume_cohorts_PRIVATE.json',summary)
    print(json.dumps({'cohorts':summary['cohort_valid_counts'],'cross_cohort_pairs':summary['cross_cohort_pairs']},indent=2))


if __name__=='__main__':main()
