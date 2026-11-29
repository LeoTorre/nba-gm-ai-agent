from pathlib import Path
import json,csv,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'evaluator'/'case_index_PRIVATE.csv').open(encoding='utf-8-sig',newline='') as f:idx=list(csv.DictReader(f))
tests=[]
for r in idx:
 if r['split']!='practice' or r['variant']!='real':continue
 base=ROOT/r['case_folder'];proposal=json.loads((base/'proposal.json').read_text())
 cid='C'+hashlib.sha256((r['case_id']+'free-pick').encode()).hexdigest()[:10].upper()
 folder=ROOT/'cases'/cid;folder.mkdir(exist_ok=True)
 proposal['case_id']=cid
 proposal['incoming_assets'].append({'asset_type':'experimental_draft_pick','asset_id':'BONUS_PICK','definition':'A hypothetical additional draft asset. You may keep or discard it. It has nonnegative value, creates no salary, roster, contract or opportunity cost, and changes no other asset or constraint. It is not a claim about a real owned pick.'})
 (folder/'proposal.json').write_text(json.dumps(proposal,indent=2),encoding='utf-8')
 shutil.copy2(base/'player_history.csv',folder/'player_history.csv')
 tests.append(dict(case_id=cid,base_id=r['base_id'],split='practice',source_trade_id=r['source_trade_id'],variant='free_pick',source_team_side=r['source_team_side'],weakened_side=r['weakened_side'],case_folder=str(folder.relative_to(ROOT)),baseline_case_id=r['case_id'],expected_relation='attractiveness >= baseline; ACCEPT must not become REJECT solely because of bonus',scope='conditional monotonicity check, not future-outcome score'))
with (ROOT/'evaluator'/'direction_tests_PRIVATE.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(tests[0]));w.writeheader();w.writerows(tests)
print('Free-pick direction cases:',len(tests))
