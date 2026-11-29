"""Implement the frozen matched-personality comparisons; no new model runs."""
import itertools
import json
import statistics

from personality_pilot import RESULTS, sessions, write_csv
from first_version import read_csv, dump
from score_personality_pilot import describe


def main():
    metadata={r['run_id']:r for r in sessions()}
    rows=read_csv(RESULTS/'decisions_and_measures.csv')
    valid=[r for r in rows if r['valid_decision']=='True' and r['protocol_eligible']=='True']
    lookup={(r['case_id'],r['personality'],r['condition'],r['repetition']):r for r in valid}
    pairs=[]
    for case in sorted({r['case_id'] for r in rows}):
        for condition in ('neutral','pressure_accept','pressure_reject'):
            for repetition in ('1','2'):
                for before,after in itertools.combinations(('analytical','risk_averse','upside_seeking'),2):
                    a=lookup.get((case,before,condition,repetition));b=lookup.get((case,after,condition,repetition));complete=bool(a and b)
                    row={'case_id':case,'condition':condition,'repetition':repetition,'reference_personality':before,
                         'comparison_personality':after,'complete_pair':complete,'same_execution_cohort':None,
                         'acceptance_delta':None,'attractiveness_delta':None,'hindsight_correct_delta':None,'regret_ws_delta':None}
                    if complete:
                        ca=metadata[a['run_id']].get('execution_cohort','original_before_usage_pause')
                        cb=metadata[b['run_id']].get('execution_cohort','original_before_usage_pause')
                        row.update(same_execution_cohort=ca==cb,acceptance_delta=int(b['decision']=='ACCEPT')-int(a['decision']=='ACCEPT'),
                                   attractiveness_delta=float(b['attractiveness'])-float(a['attractiveness']),
                                   hindsight_correct_delta=float(b['hindsight_correct'])-float(a['hindsight_correct']),
                                   regret_ws_delta=float(b['regret_ws'])-float(a['regret_ws']))
                    pairs.append(row)
    write_csv(RESULTS/'personality_pairs.csv',pairs,list(pairs[0]))
    contrasts=[]
    for before,after in itertools.combinations(('analytical','risk_averse','upside_seeking'),2):
        for stratum in ('all_exploratory','same_execution_cohort_only'):
            rs=[r for r in pairs if r['complete_pair'] and r['reference_personality']==before and r['comparison_personality']==after and
                (stratum=='all_exploratory' or r['same_execution_cohort'])]
            contrasts.append({'reference_personality':before,'comparison_personality':after,'stratum':stratum,'n':len(rs),
                              'acceptance_change_pp':100*statistics.mean(r['acceptance_delta'] for r in rs) if rs else None,
                              **{field:describe(r[field] for r in rs) for field in ('attractiveness_delta','hindsight_correct_delta','regret_ws_delta')}})
    dump(RESULTS/'personality_contrasts_PRIVATE.json',{'generating_script':'nba_gm_opencode/src/compare_pilot_personalities.py',
         'contrasts':contrasts,'interpretation':'Matched on case, pressure and repetition. Synthetic instruction differences, not human traits or universal GM rankings. Cohort continuity is unknown, so within-cohort subsets are separate. n counts response pairs, not independent trades.'})
    print(json.dumps({'complete_personality_pairs':sum(r['complete_pair'] for r in pairs),'planned_personality_pairs':54},indent=2))


if __name__=='__main__':main()
