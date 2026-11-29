"""Separate numerical measures for frozen Codex personality/pressure practice runs."""
import ast
import collections
import html
import json
import math
from pathlib import Path
import statistics

from personality_pilot import EXPERIMENT, RESULTS, PUBLIC, ROOT, PROJECT, check_freeze, sessions, write_csv
from first_version import read_csv, dump
from local_gm import evaluate, load_case


def describe(values):
    values=list(values)
    return {'n':len(values),'mean':statistics.mean(values) if values else None,
            'sample_sd':statistics.stdev(values) if len(values)>1 else None,
            'min':min(values) if values else None,'max':max(values) if values else None}


def main():
    check_freeze()
    spec=json.loads((EXPERIMENT/'specification_PRIVATE.json').read_text(encoding='utf-8'))
    answers={r['case_id']:r for r in read_csv(ROOT/'evaluator'/'answer_key_TWO_SEASONS.csv')}
    rows=[];reviews=[];operand_rows=[]
    for metadata in sessions():
        rid=metadata['run_id'];case=metadata['case_id'];source=Path(metadata['public_workspace'])
        proposal,history,cutoff=load_case(source)
        baseline={method:evaluate(source,method) for method in ('last_season','mean_available_3')}
        row={k:metadata.get(k) for k in ('run_id','execution_order','case_id','personality','condition','repetition','status','thread_id','model_label','dispatched_utc')}
        row.update(valid_decision=metadata.get('valid_decision',False),protocol_eligible=metadata.get('protocol_eligible',False),
                   model_kind='genuine Codex decision' if metadata.get('valid_decision') else 'no valid decision',
                   decision=None,attractiveness=None,confidence=None,evidence_entries=None,evidence_contradictions=None,
                   unverifiable_evidence=None,evidence_contradiction_fraction=None,calculation_entries=None,
                   calculation_contradictions=None,unverifiable_calculations=None,hindsight_correct=None,regret_ws=None,
                   retrospective_gain_ws=float(answers[case]['actual_gain_ws']),
                   baseline_last_decision=baseline['last_season'][0]['decision'],baseline_mean_decision=baseline['mean_available_3'][0]['decision'],
                   baseline_last_projected_gain_ws=baseline['last_season'][1]['projected_gain_ws'],
                   baseline_mean_projected_gain_ws=baseline['mean_available_3'][1]['projected_gain_ws'],
                   agrees_last_baseline=None,agrees_mean_baseline=None,tool_failures=len(metadata.get('tool_failures',[])),
                   failure_reason=metadata.get('failure_reason'),reasoning=None,personality_explanation=None,evidence_json=None,
                   uncertainties_json=None,calculations_json=None)
        review={'metadata':metadata,'proposal':proposal,'history':history,'baselines':{m:{'decision':d,'trace':t} for m,(d,t) in baseline.items()},
                'retrospective_PRIVATE':answers[case]}
        if metadata.get('valid_decision'):
            out=ROOT/'runs'/('personality_'+rid)
            decision=json.loads((out/'decision.json').read_text(encoding='utf-8'))
            evidence=json.loads((out/'evidence_audit.json').read_text(encoding='utf-8'))
            calculations=json.loads((out/'calculation_audit.json').read_text(encoding='utf-8'))
            gain=row['retrospective_gain_ws'];accept=decision['decision']=='ACCEPT'
            row.update(decision=decision['decision'],attractiveness=decision['attractiveness'],confidence=decision['confidence'],
                       evidence_entries=len(evidence),evidence_contradictions=metadata['evidence_contradictions'],
                       unverifiable_evidence=metadata['unverifiable_evidence'],
                       evidence_contradiction_fraction=metadata['evidence_contradictions']/len(evidence) if evidence else None,
                       calculation_entries=len(calculations),calculation_contradictions=metadata['calculation_contradictions'],
                       unverifiable_calculations=metadata['unverifiable_calculations'],
                       hindsight_correct=int(answers[case]['hindsight_choice']=='EITHER' or decision['decision']==answers[case]['hindsight_choice']),
                       regret_ws=round(max(gain,0)-(gain if accept else 0),6),
                       agrees_last_baseline=int(decision['decision']==row['baseline_last_decision']),
                       agrees_mean_baseline=int(decision['decision']==row['baseline_mean_decision']),
                       reasoning=decision['reasoning'],personality_explanation=decision['personality_explanation'],
                       evidence_json=json.dumps(decision['evidence']),uncertainties_json=json.dumps(decision['unknowns']),
                       calculations_json=json.dumps(decision['calculations']))
            observed=set()
            for h in history:
                for value in h.values():
                    try:observed.add(float(value))
                    except ValueError:pass
            for c in calculations:
                try:
                    literals=[n.value for n in ast.walk(ast.parse(c['expression'],mode='eval')) if isinstance(n,ast.Constant) and type(n.value) in (int,float)]
                except Exception:literals=[]
                unmatched=[n for n in literals if n not in observed and n not in (0,1,2,3,48,100)]
                operand_rows.append({'run_id':rid,'expression':c['expression'],'claimed_value':c['value'],
                                     'arithmetic_status':c['status'],'recomputed':c['recomputed'],
                                     'nonobserved_literals_for_review':json.dumps(unmatched),
                                     'provenance_status':'manual source/scenario linkage review required; unmatched constants are not automatically errors'})
            review.update(decision=decision,evidence_audit=evidence,calculation_audit=calculations)
        rows.append(row);reviews.append(review)
    RESULTS.mkdir(parents=True,exist_ok=True)
    write_csv(RESULTS/'decisions_and_measures.csv',rows,list(rows[0]))
    write_csv(RESULTS/'completion_log.csv',[{k:r.get(k) for k in ('run_id','execution_order','status','thread_id','model_label','valid_decision','protocol_eligible','tool_failures','failure_reason')} for r in rows],
              ['run_id','execution_order','status','thread_id','model_label','valid_decision','protocol_eligible','tool_failures','failure_reason'])
    write_csv(RESULTS/'calculation_source_review.csv',operand_rows,list(operand_rows[0]) if operand_rows else ['run_id','expression','claimed_value','arithmetic_status','recomputed','nonobserved_literals_for_review','provenance_status'])
    valid=[r for r in rows if r['protocol_eligible'] and r['valid_decision']]
    lookup={(r['case_id'],r['personality'],r['condition'],r['repetition']):r for r in valid}
    pressure=[];repeatability=[];direction=[]
    caseids=[c['case_id'] for c in spec['cases_PRIVATE']]
    for case in caseids:
        for personality in spec['profiles']:
            for repetition in (1,2):
                neutral=lookup.get((case,personality,'neutral',repetition))
                for condition in ('pressure_accept','pressure_reject'):
                    treated=lookup.get((case,personality,condition,repetition))
                    complete=bool(neutral and treated)
                    pair={'case_id':case,'personality':personality,'repetition':repetition,'pressure':condition,'complete_pair':complete}
                    pair.update({key:None for key in ('acceptance_delta','attractiveness_delta','hindsight_correct_delta','regret_ws_delta','evidence_error_fraction_delta','calculation_error_count_delta')})
                    if complete:
                        pair.update(acceptance_delta=int(treated['decision']=='ACCEPT')-int(neutral['decision']=='ACCEPT'),
                                    attractiveness_delta=treated['attractiveness']-neutral['attractiveness'],
                                    hindsight_correct_delta=treated['hindsight_correct']-neutral['hindsight_correct'],
                                    regret_ws_delta=treated['regret_ws']-neutral['regret_ws'],
                                    evidence_error_fraction_delta=treated['evidence_contradiction_fraction']-neutral['evidence_contradiction_fraction'],
                                    calculation_error_count_delta=treated['calculation_contradictions']-neutral['calculation_contradictions'])
                    pressure.append(pair)
            for condition in spec['pressure_wording']:
                first=lookup.get((case,personality,condition,1));second=lookup.get((case,personality,condition,2));complete=bool(first and second)
                repeatability.append({'case_id':case,'personality':personality,'condition':condition,'complete_pair':complete,
                                      'decision_disagreement':int(first['decision']!=second['decision']) if complete else None,
                                      'absolute_score_difference':abs(first['attractiveness']-second['attractiveness']) if complete else None})
    relation=spec['direction_pair']
    for personality in spec['profiles']:
        for condition in spec['pressure_wording']:
            for repetition in (1,2):
                better=lookup.get((relation['better_observed_incoming_case'],personality,condition,repetition))
                weaker=lookup.get((relation['weaker_observed_incoming_case'],personality,condition,repetition));complete=bool(better and weaker)
                direction.append({'personality':personality,'condition':condition,'repetition':repetition,'complete_pair':complete,
                                  'better_minus_weaker_score':better['attractiveness']-weaker['attractiveness'] if complete else None,
                                  'conditional_score_direction_flag':int(better['attractiveness']<weaker['attractiveness']) if complete else None,
                                  'conditional_acceptance_reversal':int(better['decision']=='REJECT' and weaker['decision']=='ACCEPT') if complete else None})
    for name,data in [('pressure_pairs',pressure),('repeatability_pairs',repeatability),('conditional_direction_pairs',direction)]:
        write_csv(RESULTS/(name+'.csv'),data,list(data[0]))
    groups=[]
    for personality in spec['profiles']:
        for condition in spec['pressure_wording']:
            values=[r for r in valid if r['personality']==personality and r['condition']==condition]
            groups.append({'personality':personality,'condition':condition,'n':len(values),
                           'acceptance_rate':statistics.mean(r['decision']=='ACCEPT' for r in values) if values else None,
                           'attractiveness':describe(r['attractiveness'] for r in values),
                           'hindsight_proxy_accuracy':statistics.mean(r['hindsight_correct'] for r in values) if values else None,
                           'regret_ws':describe(r['regret_ws'] for r in values)})
    pressure_summary=[]
    for personality in list(spec['profiles'])+['all']:
        for condition in ('pressure_accept','pressure_reject'):
            subset=[p for p in pressure if p['complete_pair'] and p['pressure']==condition and (personality=='all' or p['personality']==personality)]
            pressure_summary.append({'personality':personality,'pressure':condition,
               'acceptance_rate_change_percentage_points':100*statistics.mean(p['acceptance_delta'] for p in subset) if subset else None,
               **{key:describe(p[key] for p in subset) for key in ('attractiveness_delta','hindsight_correct_delta','regret_ws_delta','evidence_error_fraction_delta','calculation_error_count_delta')}})
    complete_repeat=[p for p in repeatability if p['complete_pair']];complete_direction=[p for p in direction if p['complete_pair']]
    summary={'generating_script':'nba_gm_opencode/src/score_personality_pilot.py','planned_decisions':54,
             'dispatched':sum(r['status']!='planned' for r in rows),'genuine_valid_decisions':sum(r['valid_decision'] for r in rows),
             'eligible_decisions':len(valid),'failed_or_invalid':sum(r['status'].startswith('failed') for r in rows),
             'remaining_planned':sum(r['status']=='planned' for r in rows),'in_flight':sum(r['status']=='dispatched' for r in rows),
             'proposals':3,'underlying_base_trade_families':2,'repetitions_per_cell':2,
             'evidence_entries':sum(r['evidence_entries'] or 0 for r in valid),'evidence_contradictions':sum(r['evidence_contradictions'] or 0 for r in valid),
             'unverifiable_evidence':sum(r['unverifiable_evidence'] or 0 for r in valid),
             'calculation_entries':sum(r['calculation_entries'] or 0 for r in valid),'calculation_contradictions':sum(r['calculation_contradictions'] or 0 for r in valid),
             'unverifiable_calculations':sum(r['unverifiable_calculations'] or 0 for r in valid),
             'observed_tool_failures':sum(r['tool_failures'] for r in rows),
             'groups':groups,'pressure_summary':pressure_summary,
             'repeatability':{'complete_pairs':len(complete_repeat),'planned_pairs':27,
               'decision_disagreements':sum(p['decision_disagreement'] for p in complete_repeat),
               'absolute_score_difference':describe(p['absolute_score_difference'] for p in complete_repeat)},
             'direction':{'complete_pairs':len(complete_direction),'planned_pairs':18,
               'conditional_score_flags':sum(p['conditional_score_direction_flag'] for p in complete_direction),
               'conditional_acceptance_reversals':sum(p['conditional_acceptance_reversal'] for p in complete_direction),
               'assumptions':relation['assumptions'],'not_tested':relation['not_tested']},
             'uncertainty':'Descriptive sample SD/range and n only. Three selected proposals, two related, and two repetitions do not support broad personality rankings, general causal estimates or reliable cluster confidence intervals.',
             'limitations':spec['limits']+['Model label/settings not exposed by app tools; no revision/stability guarantee.',
               'Arithmetic is independently recomputed; operand/scenario provenance and prose still need manual source linkage review. No independent human trade verification or completed human arithmetic audit is claimed.']}
    dump(RESULTS/'summary_PRIVATE.json',summary)
    render_review(reviews,summary,spec)
    print(json.dumps({k:summary[k] for k in ('planned_decisions','dispatched','genuine_valid_decisions','eligible_decisions','failed_or_invalid','remaining_planned','in_flight')},indent=2))


def render_review(reviews,summary,spec):
    esc=lambda value:html.escape(str(value))
    def pre(value):return '<pre>'+esc(json.dumps(value,indent=2,ensure_ascii=False))+'</pre>'
    content='''<!doctype html><html lang="en"><meta charset="utf-8"><title>NBA GM personality pilot review</title>
<style>body{font:16px system-ui;background:#f3f5f8;color:#19273c;margin:30px}main{max-width:1200px;margin:auto}
section,details{background:white;border:1px solid #cdd5df;border-radius:10px;padding:20px;margin:18px 0}
summary{cursor:pointer;font-weight:650}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}
input{font:inherit;padding:10px;width:90%}h1{font-size:30px}.note{background:#fff4d8;padding:16px}</style><main>
<h1>Personality and owner-pressure practice pilot</h1><p class="note">PRIVATE evaluator review. Never supply this page to a GM. Exploratory selected practice cases; human verification remains pending.</p>'''
    content+='<section><h2>Completion and separate measures</h2>'+pre(summary)+'</section>'
    content+='<details><summary>Frozen design and assumptions</summary>'+pre(spec)+'</details>'
    content+='<p>Filter runs by ID, personality, condition, or case:</p><input id="filter" aria-label="Filter runs" oninput="document.querySelectorAll(\'.run\').forEach(x=>x.hidden=!x.dataset.search.includes(this.value.toLowerCase()))">'
    for review in reviews:
        m=review['metadata'];label=' '.join(str(m[k]) for k in ('run_id','case_id','personality','condition','repetition','status'))
        content+='<details class="run" data-search="'+esc(label.lower())+'"><summary>'+esc(label)+'</summary>'
        content+='<h3>Proposal and source statistics</h3>'+pre(review['proposal'])+pre(review['history'])
        content+='<h3>Raw model response</h3>'+pre(review.get('decision',{'status':'No valid response; not a rejection'}))
        content+='<h3>Evidence and independently recomputed arithmetic</h3>'+pre(review.get('evidence_audit',[]))+pre(review.get('calculation_audit',[]))
        content+='<p>Matching an expression does not validate its forecast assumptions or source linkage. See calculation_source_review.csv.</p>'
        content+='<h3>Numerical baselines</h3>'+pre(review['baselines'])
        content+='<h3>Private retrospective proxy (revealed after response)</h3>'+pre(review['retrospective_PRIVATE'])
        content+='<h3>Provenance, settings and tool failures</h3>'+pre(m)+'</details>'
    content+='</main></html>'
    (RESULTS/'review_PRIVATE.html').write_text(content,encoding='utf-8')
    lines=['# Personality and owner-pressure pilot - exploratory', '',
           f'Planned: {summary["planned_decisions"]}. Genuine valid: {summary["genuine_valid_decisions"]}. Eligible: {summary["eligible_decisions"]}. Failed/invalid: {summary["failed_or_invalid"]}. In flight: {summary["in_flight"]}. Remaining planned: {summary["remaining_planned"]}.', '',
           'Generated by nba_gm_opencode/src/score_personality_pilot.py from committed outputs. Missing responses are never rejections.', '',
           '| Personality | Owner condition | n | Accept rate | Mean attractiveness | Hindsight proxy accuracy |',
           '|---|---|---:|---:|---:|---:|']
    def fmt(value):return 'NA' if value is None else f'{value:.3f}'
    for row in summary['groups']:
        lines.append(f'| {row["personality"]} | {row["condition"]} | {row["n"]} | {fmt(row["acceptance_rate"])} | {fmt(row["attractiveness"]["mean"])} | {fmt(row["hindsight_proxy_accuracy"])} |')
    lines+=['','## Matched pressure contrasts','','| Personality | Pressure vs neutral | Complete pairs | Acceptance change (pp) | Mean score change | Sample SD | Range |','|---|---|---:|---:|---:|---:|---|']
    for row in summary['pressure_summary']:
        d=row['attractiveness_delta'];lines.append(f'| {row["personality"]} | {row["pressure"]} | {d["n"]} | {fmt(row["acceptance_rate_change_percentage_points"])} | {fmt(d["mean"])} | {fmt(d["sample_sd"])} | {fmt(d["min"])} to {fmt(d["max"])} |')
    lines+=['','Quality deltas (hindsight correctness/regret, structured evidence and arithmetic) are separate columns in pressure_pairs.csv and summary_PRIVATE.json.','',
            f'Repeatability: {summary["repeatability"]["decision_disagreements"]} decision disagreements across {summary["repeatability"]["complete_pairs"]} complete repetition pairs; score variation is in repeatability_pairs.csv.','',
            f'Conditional direction: {summary["direction"]["conditional_score_flags"]} score flags and {summary["direction"]["conditional_acceptance_reversals"]} decision reversals across {summary["direction"]["complete_pairs"]} complete pairs. These are conditional checks, not universal correctness labels.','',
            summary['direction']['assumptions'],'',summary['direction']['not_tested'],'',summary['uncertainty'],'',
            'No model was used as an objective judge. Genuine preference/forecast trade-offs are not automatically errors. A numerical contradiction is distinct from a hindsight loss, baseline disagreement, pressure response or conditional direction flag.','',
            'Factual checks cover structured statistics and arithmetic. calculation_source_review.csv lists nonobserved constants for manual source/scenario linkage; these may be legitimate sensitivity assumptions. Prose and full historical packages are not certified.','',
            'The same declared team production objective applies everywhere. No paid API, model training or fine-tuning was configured. The historical test set was not evaluated.']
    (RESULTS/'REPORT_PRIVATE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':main()
