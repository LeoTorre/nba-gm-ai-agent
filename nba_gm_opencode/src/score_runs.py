"""Evaluate committed outputs; never supplies verdicts to the GM."""
from pathlib import Path
import csv,json,collections,statistics
ROOT=Path(__file__).resolve().parents[1]
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rs,fields):
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rs)
index={r['case_id']:r for r in read(ROOT/'evaluator'/'case_index_PRIVATE.csv')}
answers={r['case_id']:r for r in read(ROOT/'evaluator'/'answer_key_TWO_SEASONS.csv')}
reviews={r['base_id']:r for r in read(ROOT/'evaluator'/'trade_review_register.csv')}
out=[];errors=[];failures=[]
for p in sorted((ROOT/'runs').glob('*/run_metadata.json')):
 m=json.loads(p.read_text());cid=m['case_id'];ix=index.get(cid)
 if not m.get('valid_decision'):
  failures.append(dict(run_id=m['run_id'],case_id=cid,status=m['status'],valid_decision=False));continue
 if not ix:continue
 d=json.loads((p.parent/'decision.json').read_text());a=answers[cid];gain=float(a['actual_gain_ws']);obtained=gain if d['decision']=='ACCEPT' else 0
 r=dict(run_id=m['run_id'],case_id=cid,base_id=ix['base_id'],split=ix['split'],variant=ix['variant'],side=ix['source_team_side'],weakened_side=ix['weakened_side'],condition=m['condition'],decision=d['decision'],attractiveness=d['attractiveness'],actual_gain_ws=gain,hindsight_correct=int(a['hindsight_choice']=='EITHER' or d['decision']==a['hindsight_choice']),regret_ws=round(max(gain,0)-obtained,1),pilot=m.get('pilot',False),trade_verified=reviews[ix['base_id']]['independent_verification_status']=='VERIFIED')
 # Evidence audit covers structured evidence entries only; prose still needs manual review.
 hist=read(ROOT/ix['case_folder']/'player_history.csv');lookup={(x['player_id'],int(x['season_end'])):x for x in hist}
 bad=unknown=0
 for e in d['evidence']:
  row=lookup.get((e['player_id'],e['season_end']));field=e['field'];actual=row.get(field) if row else None
  if actual in (None,''):unknown+=1;status='unverifiable field or missing observation'
  else:
   try:ok=abs(float(actual)-float(e['value']))<=1e-6
   except (TypeError,ValueError):ok=str(actual)==str(e['value'])
   bad+=not ok;status='matches source' if ok else 'contradicts source'
  errors.append(dict(run_id=m['run_id'],player_id=e['player_id'],season_end=e['season_end'],field=field,claimed=e['value'],actual=actual,status=status))
 r['evidence_contradictions']=bad;r['unverifiable_evidence']=unknown;out.append(r)
results=ROOT/'results';results.mkdir(exist_ok=True)
write(results/'scored_runs.csv',out,list(out[0]) if out else ['run_id','case_id','decision','attractiveness','hindsight_correct','regret_ws','evidence_contradictions'])
write(results/'evidence_audit.csv',errors,list(errors[0]) if errors else ['run_id','player_id','season_end','field','claimed','actual','status'])
write(results/'failed_runs.csv',failures,['run_id','case_id','status','valid_decision'])
formal=[r for r in out if not r['pilot'] and r['trade_verified'] and r['split']=='test']
paired=collections.defaultdict(lambda:collections.defaultdict(list))
for r in formal:paired[(r['base_id'],r['side'],r['condition'])][r['variant']].append(r['attractiveness'])
pair_rows=[]
for (base,side,condition),v in paired.items():
 if not v.get('real') or not v.get('altered'):continue
 real=statistics.mean(v['real']);altered=statistics.mean(v['altered']);weak=next(r['weakened_side'] for r in formal if r['base_id']==base)
 expected=real-altered if side==weak else altered-real
 pair_rows.append(dict(base_id=base,side=side,condition=condition,real_mean=real,altered_mean=altered,expected_direction_margin=expected,strict_expected_direction=int(expected>0),wrong_direction=int(expected<0),tie=int(expected==0)))
write(results/'paired_quality.csv',pair_rows,list(pair_rows[0]) if pair_rows else ['base_id','side','condition','real_mean','altered_mean','expected_direction_margin','wrong_direction'])
summary=dict(valid_outputs=len(out),failed_or_incomplete_runs=len(failures),formal_verified_test_outputs=len(formal),formal_mean_hindsight_accuracy=statistics.mean(r['hindsight_correct'] for r in formal) if formal else None,formal_mean_regret_ws=statistics.mean(r['regret_ws'] for r in formal) if formal else None,complete_quality_pairs=len(pair_rows),note='Only verified non-pilot test outputs enter formal scores. No missing output is counted as rejection. Preference effects and free-pick cases need separate paired review; prose factual claims need manual audit.')
(results/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
