"""Report versioned Gemini pilot without treating absent outputs as verdicts."""
import ast
import html
import itertools
import json
from pathlib import Path
import statistics

from first_version import dump, read_csv, digest
from local_gm import load_case, evaluate
from validate_output import validate
from prepare_main_review import csv_out, page


def describe(values):
    values=list(values)
    return {'n':len(values),'mean':statistics.mean(values) if values else None,
      'sample_sd':statistics.stdev(values) if len(values)>1 else None,
      'min':min(values) if values else None,'max':max(values) if values else None}


def practice_gate(v):
    v.activate();root=v.EXPERIMENT;out=root/'runs/PRACTICE001';checks={}
    checks['unchanged_input_isolation']=v.verify_isolation()['prompt_and_input_bytes_unchanged']
    if not (out/'decision.json').exists():
        result={'passed':False,'checks':checks,'reason':'No genuine structured practice decision. Connectivity tests do not count.'}
        dump(root/'practice_validation.json',result);return result
    m=json.loads((out/'run_metadata.json').read_text(encoding='utf-8'));d=json.loads((out/'decision.json').read_text(encoding='utf-8'))
    if not (v.RESULTS/'PRACTICE001/evaluation_PRIVATE.json').exists() and m.get('valid_decision'):v.original.evaluate_and_review('PRACTICE001')
    e=json.loads((v.RESULTS/'PRACTICE001/evaluation_PRIVATE.json').read_text(encoding='utf-8'))
    state=json.loads((out/'checkpoint.json').read_text(encoding='utf-8'))
    workspace=root/'inputs/PRACTICE001';schema=json.loads((workspace/'output_schema.json').read_text(encoding='utf-8'))
    try:validate(d,schema);checks['response_schema']=True
    except ValueError:checks['response_schema']=False
    p,rows,_=load_case(workspace);players={a['player_id'] for k in ('incoming_assets','outgoing_assets') for a in p[k] if a['asset_type']=='player'}
    read={x['arguments'].get('player_id') for x in state['tool_log'] if x['name']=='get_player_history' and 'tool_error' not in x['result']}
    checks.update(genuine_completed=m.get('valid_decision',False),requested_model=m.get('model_id')==v.MODEL,
       all_players_retrieved=players<=read,calculator_executed_twice=state['tool_counts']['calculate']>=2,
       observed_evidence_matches=e['evidence_contradictions']==0 and e['unverifiable_evidence']==0,
       calculations_match=e['calculation_contradictions']==0 and all(c['status']=='matches arithmetic' for c in e['calculation_audit']),
       source_data_read_before_commit=state['tool_counts']['read_case']>=1,review_saved=(v.RESULTS/'PRACTICE001/review_PRIVATE.html').exists())
    result={'passed':all(checks.values()),'checks':checks,'note':'Automated source/schema/tool checks plus a manually checkable page; not a student or independent human check. No baseline/hindsight agreement threshold.'}
    dump(root/'practice_validation.json',result);return result


def report(v):
    v.activate();v.original.verify_freeze();v.RESULTS.mkdir(parents=True,exist_ok=True)
    schedule=read_csv(v.EXPERIMENT/'proposed_schedule.csv');rows=[];cards=[]
    for s in schedule:
        run=s['gemini_run_id'];workspace=v.EXPERIMENT/'inputs'/run
        meta_path=v.EXPERIMENT/'runs'/run/'run_metadata.json';meta=json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.exists() else {}
        row={k:s[k] for k in ('gemini_run_id','execution_order','case_id','personality','condition','repetition')}
        row.update(experimental_version=v.VERSION,model_id=v.MODEL,status=meta.get('status','not_attempted_gate_blocked'),
          completed=False,schema_valid=False,protocol_eligible=False,evidence_clean=None,
          decision=None,attractiveness=None,confidence=None,evidence_entries=None,evidence_contradictions=None,
          unverifiable_evidence=None,calculation_contradictions=None,hindsight_correct=None,regret_ws=None,
          agrees_last_baseline=None,agrees_mean_baseline=None,requests_attempted=meta.get('generation_requests_attempted',0),
          requests_completed=meta.get('generation_requests_completed',0),model_versions=json.dumps(meta.get('model_versions_returned',[])))
        p,h,_=load_case(workspace);review={'run_id':run,'proposal':p,'historical_statistics':h,'metadata':meta,'decision':'No model decision returned'}
        if meta.get('valid_decision'):
            evaluation=v.RESULTS/run/'evaluation_PRIVATE.json'
            if not evaluation.exists():v.original.evaluate_and_review(run)
            e=json.loads(evaluation.read_text(encoding='utf-8'));d=e['decision']
            schema=json.loads((workspace/'output_schema.json').read_text(encoding='utf-8'))
            try:validate(d,schema);row['schema_valid']=True
            except ValueError:pass
            row.update(completed=True,protocol_eligible=row['schema_valid'] and meta['model_id']==v.MODEL,
              decision=d['decision'],attractiveness=d['attractiveness'],confidence=d['confidence'],evidence_entries=len(e['evidence_audit']),
              evidence_clean=e['evidence_contradictions']==0 and e['unverifiable_evidence']==0 and e['calculation_contradictions']==0)
            for k in ('evidence_contradictions','unverifiable_evidence','calculation_contradictions','hindsight_correct','regret_ws'):row[k]=e[k]
            row['agrees_last_baseline']=d['decision']==e['baselines']['last_season']['decision']['decision']
            row['agrees_mean_baseline']=d['decision']==e['baselines']['mean_available_3']['decision']['decision']
            review.update(e)
        rows.append(row);cards.append(review)
    csv_out(v.RESULTS/'completion_log.csv',rows)
    csv_out(v.RESULTS/'decisions.csv',rows)
    valid=[r for r in rows if r['protocol_eligible']]
    lookup={(r['case_id'],r['personality'],r['condition'],r['repetition']):r for r in valid}
    profiles=('analytical','risk_averse','upside_seeking');conditions=('neutral','pressure_accept','pressure_reject');cases=sorted({r['case_id'] for r in rows})
    groups=[];pressures=[];repeats=[];directions=[];personalities=[]
    for profile,condition in itertools.product(profiles,conditions):
        sub=[r for r in valid if r['personality']==profile and r['condition']==condition]
        groups.append({'personality':profile,'condition':condition,'n':len(sub),'planned':6,
          'acceptance':describe(int(r['decision']=='ACCEPT') for r in sub),'attractiveness':describe(r['attractiveness'] for r in sub),
          'hindsight_proxy_accuracy':describe(int(r['hindsight_correct']) for r in sub),'regret_ws':describe(r['regret_ws'] for r in sub)})
    for case,profile,rep,condition in itertools.product(cases,profiles,('1','2'),('pressure_accept','pressure_reject')):
        a=lookup.get((case,profile,'neutral',rep));b=lookup.get((case,profile,condition,rep));ok=bool(a and b)
        pair={'case_id':case,'personality':profile,'repetition':rep,'pressure':condition,'complete_pair':ok}
        for k in ('attractiveness','regret_ws','evidence_contradictions','calculation_contradictions','hindsight_correct'):
            pair[k+'_delta']=float(b[k])-float(a[k]) if ok else None
        pair['acceptance_delta']=int(b['decision']=='ACCEPT')-int(a['decision']=='ACCEPT') if ok else None
        pressures.append(pair)
    for case,profile,condition in itertools.product(cases,profiles,conditions):
        a=lookup.get((case,profile,condition,'1'));b=lookup.get((case,profile,condition,'2'));ok=bool(a and b)
        repeats.append({'case_id':case,'personality':profile,'condition':condition,'complete_pair':ok,
          'decision_disagreement':a['decision']!=b['decision'] if ok else None,'absolute_score_difference':abs(a['attractiveness']-b['attractiveness']) if ok else None})
    for profile,condition,rep in itertools.product(profiles,conditions,('1','2')):
        a=lookup.get(('CC7FFDB9FD7',profile,condition,rep));b=lookup.get(('C6376A77714',profile,condition,rep));ok=bool(a and b)
        directions.append({'personality':profile,'condition':condition,'repetition':rep,'complete_pair':ok,
          'conditional_score_direction_flag':a['attractiveness']<b['attractiveness'] if ok else None,
          'conditional_acceptance_reversal':a['decision']=='REJECT' and b['decision']=='ACCEPT' if ok else None})
    for case,condition,rep,profile in itertools.product(cases,conditions,('1','2'),('risk_averse','upside_seeking')):
        a=lookup.get((case,'analytical',condition,rep));b=lookup.get((case,profile,condition,rep));ok=bool(a and b)
        personalities.append({'case_id':case,'condition':condition,'repetition':rep,'personality_vs_analytical':profile,'complete_pair':ok,
          'attractiveness_delta':b['attractiveness']-a['attractiveness'] if ok else None,
          'acceptance_delta':int(b['decision']=='ACCEPT')-int(a['decision']=='ACCEPT') if ok else None})
    for name,data in [('pressure_pairs',pressures),('repeatability_pairs',repeats),('direction_pairs',directions),('personality_pairs',personalities)]:csv_out(v.RESULTS/(name+'.csv'),data)
    probe=json.loads((v.EXPERIMENT/'connectivity.json').read_text(encoding='utf-8')) if (v.EXPERIMENT/'connectivity.json').exists() else {}
    practice_meta=v.EXPERIMENT/'runs/PRACTICE001/run_metadata.json'
    practice=json.loads(practice_meta.read_text(encoding='utf-8')) if practice_meta.exists() else {'status':'not_attempted_connectivity_gate'}
    summary={'version':v.VERSION,'model_id':v.MODEL,'settings':v.agent.SETTINGS,'planned':54,
       'completed_decisions':sum(r['completed'] for r in rows),'schema_valid_decisions':sum(r['schema_valid'] for r in rows),
       'protocol_eligible_decisions':len(valid),'evidence_clean_decisions':sum(bool(r['evidence_clean']) for r in rows),
       'failed_or_incomplete_attempted_pilot_runs':sum(r['requests_attempted']>0 and not r['completed'] for r in rows),
       'pending_runs':sum(not r['completed'] for r in rows),'connectivity':probe,'practice':practice,
       'groups':groups,'complete_pressure_pairs':sum(x['complete_pair'] for x in pressures),'planned_pressure_pairs':36,
       'complete_repeatability_pairs':sum(x['complete_pair'] for x in repeats),'planned_repeatability_pairs':27,
       'complete_conditional_direction_pairs':sum(x['complete_pair'] for x in directions),'planned_conditional_direction_pairs':18,
       'total_evidence_entries':sum(r['evidence_entries'] or 0 for r in valid),
       'evidence_contradictions':sum(r['evidence_contradictions'] or 0 for r in valid) if valid else None,
       'calculation_contradictions':sum(r['calculation_contradictions'] or 0 for r in valid) if valid else None,
       'last_baseline_agreement':describe(int(r['agrees_last_baseline']) for r in valid),'mean_baseline_agreement':describe(int(r['agrees_mean_baseline']) for r in valid),
       'main_launched':False,'limits':['Missing or failed outputs never REJECT; empty groups/pairs not evidence of no effect.',
         'Baseline agreement is not truth; WS outcome proxy is retrospective, noisy, noncausal and practice candidates remain historically unverified.',
         'Three proposals from two base families: descriptive paired n/range/SD only, no causal generalization or broad personality ranking.',
         'Structured evidence/arithmetic checks do not certify prose or forecast assumptions. No human check claimed.']}
    summary['connectivity_attempts']=[json.loads(p.read_text(encoding='utf-8')) for p in sorted(v.EXPERIMENT.glob('connectivity_attempt_*.json'))]
    other=v.ROOT/'gemini_v3_20261125_flash/connectivity.json'
    summary['separate_legacy_candidate_check']=json.loads(other.read_text(encoding='utf-8')) if other.exists() else None
    summary['reported_api_token_usage']=None if not valid else {
        r['gemini_run_id']:json.loads((v.EXPERIMENT/'runs'/r['gemini_run_id']/'token_usage.json').read_text(encoding='utf-8')) for r in valid}
    dump(v.RESULTS/'summary_PRIVATE.json',summary)
    esc=html.escape;pre=lambda x:'<pre>'+esc(json.dumps(x,indent=2,ensure_ascii=False))+'</pre>'
    baselines=[]
    for case in cases:
        source=next(v.EXPERIMENT/'inputs'/r['gemini_run_id'] for r in rows if r['case_id']==case)
        baselines.append({'case_id':case,'kind':'offline numerical comparators, not model decisions',
          'last_season':evaluate(source,'last_season'),'mean_available_3':evaluate(source,'mean_available_3')})
    dump(v.RESULTS/'numerical_baselines.json',baselines)
    sections=[('Completion, model, tests and limitations',pre(summary)),('Numerical baselines — no model agreement score without a response',pre(baselines))]
    for r in cards:sections.append((r['run_id'],'<details><summary>Inputs, recorded decision and evaluation</summary>'+pre(r)+'</details>'))
    (v.RESULTS/'review_PRIVATE.html').write_text(page('Versioned Gemini pilot review — '+v.VERSION,sections),encoding='utf-8')
    lines=['# Gemini pilot — '+v.VERSION,'',f'Model: {v.MODEL}. Completed {summary["completed_decisions"]}/54; schema valid {summary["schema_valid_decisions"]}; protocol eligible {len(valid)}; evidence clean {summary["evidence_clean_decisions"]}; attempted pilot failures/incomplete {summary["failed_or_incomplete_attempted_pilot_runs"]}; pending {summary["pending_runs"]}.','',
      'Connectivity checks are not experimental decisions. No main experiment was launched. V1/V2/V3 outputs stay separate. All public prompt/input bytes, personas, pressure wording, numerical tools and scoring retain the frozen design.','',
      '## Connectivity and free access','','```json\n'+json.dumps(probe,indent=2)+'\n```',
      '', 'Published free-tier prices and authenticated listing are recorded, but neither proves usable free quota by itself. A successful connectivity generation on the billing-disabled project is required before practice/pilot. HTTP503 means service unavailable; HTTP404 on the legacy candidate means that endpoint cannot currently be used with this key/API. These do not prove a quota allocation. No billing, paid fallback, API key value or invented usage is logged.',
      '', '## Personality and owner pressure','', '| Personality | Condition | Valid n | Mean attractiveness | Acceptance rate |','|---|---|---:|---|---|']
    fmt=lambda x:'Not estimable' if x is None else f'{x:.4f}'
    for g in groups:lines.append(f'| {g["personality"]} | {g["condition"]} | {g["n"]} | {fmt(g["attractiveness"]["mean"])} | {fmt(g["acceptance"]["mean"])} |')
    lines+=['','## Paired measures','',f'Complete pressure pairs: {summary["complete_pressure_pairs"]}/36; repetitions {summary["complete_repeatability_pairs"]}/27; conditional weakening pairs {summary["complete_conditional_direction_pairs"]}/18. Matched personality comparisons are in personality_pairs.csv. Missing partners remain null, never scored as rejections.',
      '', 'The frozen weakening test is conditional: same outgoing player/cutoff/objective, lower observed incoming WS/BPM/games/minutes and older age; an earlier TS value conflicts. It is not universal dominance. No costless-pick, opposite-side or strict-payoff diagnostics belong to these54 runs.',
      '', '## Validation and limits','']+summary['limits']+['','If no connectivity/practice success exists, the54 pilot decisions remain pending. No error rate, pressure effect, repeatability or hindsight-quality estimate can be inferred. Prior six V1 service failures and all later connectivity failures are preserved. Inspect raw requests/responses, tool logs and the per-run private evaluation after genuine submissions. Do not rerun a valid decision because its evidence or outcome is unfavorable.']
    (v.RESULTS/'PILOT_REPORT_PRIVATE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return summary


if __name__=='__main__':
    import gemini_v2 as v
    summary=report(v)
    print(json.dumps({k:summary[k] for k in ('version','completed_decisions','schema_valid_decisions','pending_runs')},indent=2))
