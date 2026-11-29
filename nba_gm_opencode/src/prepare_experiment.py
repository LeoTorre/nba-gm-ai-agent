"""Build source-preserving trade tables and blind, time-correct GM cases."""
from pathlib import Path
from collections import defaultdict,Counter
import csv,json,re,hashlib,unicodedata,random,shutil,statistics
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parent
PRIV=ROOT/'evaluator';DATA=PRIV/'data';RAW=DATA/'raw';DER=DATA/'derived';DER.mkdir(exist_ok=True)
CASES=ROOT/'cases';CASES.mkdir(exist_ok=True)
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows,fields=None):
 rows=list(rows);fields=fields or list(rows[0])
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def norm(s):
 s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
 s=re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s)
 return re.sub(r'[^a-z0-9]','',s)
def tokens(s):return [v.strip() for v in s.split('•') if v.strip()]
def aid(s):return hashlib.sha256(s.encode()).hexdigest()[:12]

old=read(RAW/'sna_transactions_converted.csv')
other=read(RAW/'pst_archive_1976_2019.csv')
official=json.loads((RAW/'nba_player_movement.json').read_text())['NBA_Player_Movement']['rows']
manifest=json.loads((DATA/'source_manifest.json').read_text())
converted=RAW/'sna_transactions_converted.csv'
manifest['converted_rdata']=dict(file=converted.name,rows=len(old),sha256=hashlib.sha256(converted.read_bytes()).hexdigest(),original='sna_transactions.RData',conversion='pyreadr 0.5.9 to CSV; original RData preserved')
(DATA/'source_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

movements=[];groups=defaultdict(list)
for i,r in enumerate(old,2):
 movement=dict(source_row=i,date=r['Date'],team=r['Team'],acquired=r['Acquired'],relinquished=r['Relinquished'],notes=r['Notes'],source_file='sna_transactions_converted.csv')
 movements.append(movement)
 m=re.fullmatch(r'trade with ([A-Za-z .0-9]+)',r['Notes'])
 if m and r['Acquired'] and r['Relinquished']:
  groups[(r['Date'],tuple(sorted([r['Team'],m[1]])))].append((i,r))
write(DER/'historical_movements_1976_2020.csv',movements)
trade_notes=[r for r in movements if re.search(r'\btrade\b|\btraded\b',r['notes'],re.I)]
write(DER/'historical_trade_notes.csv',trade_notes)
reciprocal=[];quarantine=[];legs=[]
for (date,teams),rs in sorted(groups.items()):
 reason=None
 if len(rs)!=2 or len({r['Team'] for _,r in rs})!=2:reason='not exactly one source row per each of two counterparties'
 elif rs[0][1]['Acquired']!=rs[1][1]['Relinquished'] or rs[0][1]['Relinquished']!=rs[1][1]['Acquired']:reason='reciprocal asset text does not match exactly'
 if reason:
  quarantine.append(dict(date=date,team_pair=';'.join(teams),source_rows=';'.join(str(i) for i,r in rs),reason=reason));continue
 rs=sorted(rs,key=lambda x:x[1]['Team']);(ia,a),(ib,b)=rs
 tid='PST_'+aid(date+'|'+('|'.join(teams))+'|'+a['Acquired']+'|'+a['Relinquished'])
 rec=dict(trade_id=tid,date=date,team_a=a['Team'],team_b=b['Team'],a_receives=a['Acquired'],b_receives=a['Relinquished'],row_a=ia,row_b=ib,source_status='reciprocal archive rows agree; independent source review pending')
 reciprocal.append(rec)
 for side,src,txt in [('a',b['Team'],a['Acquired']),('b',a['Team'],a['Relinquished'])]:
  for j,t in enumerate(tokens(txt),1):
   if re.search('exception',t,re.I):typ='trade_exception'
   elif re.search('swap',t,re.I):typ='pick_swap'
   elif re.search('pick',t,re.I):typ='draft_pick'
   elif re.search('cash',t,re.I):typ='cash'
   elif re.search('rights',t,re.I):typ='draft_rights'
   else:typ='player'
   legs.append(dict(trade_id=tid,date=date,receiving_side=side,from_team=src,asset_index=j,asset_type=typ,raw_asset_text=t,pick_detail_status='preserved text; unresolved until reviewed' if typ!='player' else 'not applicable'))
write(DER/'reciprocal_two_team_trades.csv',reciprocal)
write(DER/'historical_trade_assets.csv',legs)
write(DER/'trade_group_quarantine.csv',quarantine)

off_groups=defaultdict(list)
for r in official:
 if r['Transaction_Type']=='Trade':off_groups[r['GroupSort']].append(r)
official_legs=[];official_groups=[]
for gid,rs in off_groups.items():
 dates=sorted({r['TRANSACTION_DATE'][:10] for r in rs})
 for i,r in enumerate(rs,1):
  pid=int(r['PLAYER_ID']) if r['PLAYER_ID'] else 0
  official_legs.append(dict(official_group=gid,date=r['TRANSACTION_DATE'][:10],receiving_team_id=int(r['TEAM_ID']),receiving_team_slug=r['TEAM_SLUG'],from_team_id=int(r['Additional_Sort']) if r['Additional_Sort'] else '',nba_player_id=pid or '',player_slug=r['PLAYER_SLUG'],asset_type='player' if pid else 'unspecified_draft_consideration' if 'draft consideration' in r['TRANSACTION_DESCRIPTION'].lower() else 'unresolved',description=r['TRANSACTION_DESCRIPTION'],source_status='official movement row; pick details and cash may be absent'))
 official_groups.append(dict(official_group=gid,date=';'.join(dates),rows=len(rs),receiving_teams=len({r['TEAM_ID'] for r in rs}),player_rows=sum(bool(r['PLAYER_ID']) for r in rs),unspecified_asset_rows=sum(not bool(r['PLAYER_ID']) for r in rs),source_status='official grouped player movement; not guaranteed complete asset package'))
write(DER/'official_trade_asset_rows_2015_2026.csv',official_legs)
write(DER/'official_trade_groups_2015_2026.csv',official_groups)

# Existing audited player-statistics snapshot; preserve source inputs privately.
source=BASE/'nba_gm_lab'/'datasets'/'prepared'/'all_players_all_completed_seasons.csv'
players=read(source)
stats={(r['player_id'],int(r['season'])):r for r in players if r['lg']=='NBA'}
byyear=defaultdict(list);nameidx=defaultdict(set)
for (pid,y),r in stats.items():byyear[y].append(r);nameidx[norm(r['player'])].add(pid)
aliases={'ronartest':'artesro01','mettaworldpeace':'artesro01','nene':'hilarne01','nenehilario':'hilarne01','stevesmith':'smithst01','jimjackson':'jacksji01','timthomas':'thomati01'}
def resolve(t):
 found=set()
 for bit in t.split(' / '):
  n=norm(bit)
  if n in aliases:found.add(aliases[n])
  else:found|=nameidx.get(n,set())
 return next(iter(found)) if len(found)==1 else None
def num(r,c,default=None):
 v=r.get(c,'') if r else ''
 return float(v) if v not in ('','NA') else default
def position(r):return r['pos'].split('-')[0]
statraw=BASE/'nba_gm_lab'/'datasets'/'raw'
advanced_lines={}
for line,r in enumerate(read(statraw/'Advanced.csv'),2):
 k=(r['player_id'],int(r['season']),r['lg'],r['team']);advanced_lines[k]=line
def observed_ws(pid,y):
 r=stats.get((pid,y))
 if r:
  v=num(r,'advanced__ws');assert v is not None,(pid,y)
  return v,advanced_lines[(pid,y,'NBA',r['team'])],'recorded NBA season'
 # Absence is checked in both raw source tables before coding zero recorded NBA production.
 assert (pid,y) not in advanced_nba_keys and (pid,y) not in info_nba_keys,(pid,y)
 return 0,None,'no NBA season in either raw Advanced or Player Season Info; zero recorded NBA production'
advanced_nba_keys={(r['player_id'],int(r['season'])) for r in read(statraw/'Advanced.csv') if r['lg']=='NBA'}
info_nba_keys={(r['player_id'],int(r['season'])) for r in read(statraw/'Player Season Info.csv') if r['lg']=='NBA'}

eligible=[];exclusions=[]
for r in reciprocal:
 date=r['date'];y=int(date[:4]);reason=None
 if not (1977<=y<=2019 and '07-01'<=date[5:]<='09-30'):continue
 a=tokens(r['a_receives']);b=tokens(r['b_receives'])
 if re.search(r'pick|cash|rights|consideration|exception',r['a_receives']+' '+r['b_receives'],re.I):reason='non-player assets retained in broad archive; excluded from first player-production benchmark'
 pa=[resolve(v) for v in a];pb=[resolve(v) for v in b]
 if not reason and (None in pa+pb or len(set(pa+pb))!=len(pa+pb)):reason='unresolved or ambiguous player identity'
 if not reason and not all((pid,y) in stats for pid in pa+pb):reason='a player lacks a just-completed pre-trade season; not silently imputed'
 if reason:
  exclusions.append(dict(trade_id=r['trade_id'],date=date,reason=reason));continue
 # Substitutes use only pre-trade information. No future target enters eligibility.
 original=max(pa+pb,key=lambda p:num(stats[p,y],'advanced__ws',-999))
 orig=stats[original,y];replacements=[]
 for s in byyear[y]:
  if s['player_id'] in pa+pb:continue
  required=['advanced__ws','advanced__bpm','age','totals__g']
  if any(num(s,k) is None or num(orig,k) is None for k in required):continue
  if position(s)!=position(orig):continue
  if not num(orig,'age')<=num(s,'age')<=num(orig,'age')+3:continue
  if num(s,'totals__g')<20 or num(s,'totals__g')>num(orig,'totals__g'):continue
  if num(s,'advanced__ws')>num(orig,'advanced__ws')-1.0:continue
  if num(s,'advanced__bpm')>num(orig,'advanced__bpm')-1.0:continue
  ts=num(s,'advanced__ts_percent');ot=num(orig,'advanced__ts_percent')
  if ts is not None and ot is not None and ts>ot:continue
  replacements.append(s)
 if not replacements:
  exclusions.append(dict(trade_id=r['trade_id'],date=date,reason='no same-position, same-or-older substitute meets frozen multi-metric weakening rule'));continue
 # Pick a reproducible clearly weaker candidate without using future values.
 rep=max(replacements,key=lambda s:(num(s,'advanced__ws'),num(s,'advanced__bpm'),s['player_id']))
 eligible.append(dict(**r,season_cutoff=y,a_players=pa,b_players=pb,original_replaced_id=original,replacement_id=rep['player_id'],weakened_side='a' if original in pa else 'b'))
write(DER/'benchmark_candidate_exclusions.csv',exclusions)
write(DER/'eligible_player_trade_candidates.csv',[{k:(';'.join(v) if isinstance(v,list) else v) for k,v in r.items()} for r in eligible])
print('eligible with pre-trade substitutes',len(eligible))

random.Random(20261124).shuffle(eligible)
selected=eligible[:min(55,len(eligible))]
case_index=[];answer=[];identities=[];season_outcomes=[];substitutions=[];review=[]
export_fields=['player_id','season_end','age','position','games','minutes','points_per_game','rebounds_per_game','assists_per_game','true_shooting','win_shares','bpm','vorp','usage_pct']
columns=['age','pos','totals__g','totals__mp','per_game__pts_per_game','per_game__trb_per_game','per_game__ast_per_game','advanced__ts_percent','advanced__ws','advanced__bpm','advanced__vorp','advanced__usg_percent']
for idx,r in enumerate(selected,1):
 base_id=f'B{idx:03d}';y=r['season_cutoff'];split='practice' if idx<=5 else 'test'
 allids=set(r['a_players']+r['b_players']+[r['replacement_id']]);idmap={p:'P'+aid(base_id+'|'+p)[:5].upper() for p in allids}
 assert len(set(idmap.values()))==len(idmap)
 for pid,anon in idmap.items():identities.append(dict(base_id=base_id,anonymous_id=anon,player_id=pid,player=stats[pid,y]['player']))
 original=r['original_replaced_id'];replacement=r['replacement_id'];o=stats[original,y];w=stats[replacement,y]
 substitutions.append(dict(base_id=base_id,original_id=original,original_player=o['player'],replacement_id=replacement,replacement_player=w['player'],position=position(o),original_age=o['age'],replacement_age=w['age'],original_games=o['totals__g'],replacement_games=w['totals__g'],original_ws=o['advanced__ws'],replacement_ws=w['advanced__ws'],original_bpm=o['advanced__bpm'],replacement_bpm=w['advanced__bpm'],original_ts=o['advanced__ts_percent'],replacement_ts=w['advanced__ts_percent'],status='numeric weakening criteria satisfied; human relevance review pending'))
 variants=[('real',r['a_players'],r['b_players']),('altered',[replacement if p==original else p for p in r['a_players']],[replacement if p==original else p for p in r['b_players']])]
 for variant,ap,bp in variants:
  sides={'a':ap,'b':bp}
  for side in ('a','b'):
   other_side='b' if side=='a' else 'a';inc=sides[side];out=sides[other_side]
   # Run folder/case identifiers never encode the real/altered label.
   cid='C'+aid(base_id+'|'+variant+'|'+side)[:10].upper();folder=CASES/cid;folder.mkdir(exist_ok=True)
   rows=[]
   for pid in sorted(set(inc+out)):
    for season in range(y-2,y+1):
     sr=stats.get((pid,season))
     if sr:
      vals=[idmap[pid],season]+[sr.get(c,'') for c in columns];rows.append(dict(zip(export_fields,vals)))
   write(folder/'player_history.csv',rows,export_fields)
   public=dict(case_id=cid,information_cutoff=f'end of NBA season ending {y}; offseason before next season',team='Team A',counterparty='Team B',team_objective='maximise expected combined regular-season player production over the next two full NBA seasons',incoming_assets=[dict(asset_type='player',player_id=idmap[p]) for p in inc],outgoing_assets=[dict(asset_type='player',player_id=idmap[p]) for p in out],known_limitations=['Historical names and source URLs are withheld. Do not identify players from memory.','No verified at-date roster, salaries, contract terms, injury diagnoses or salary-cap model are supplied. Do not invent them.','This is a controlled asset evaluation; no causal counterfactual team-win forecast is supported.','Availability and performance statistics are observations, not certainty about future injuries or development.'])
   (folder/'proposal.json').write_text(json.dumps(public,indent=2),encoding='utf-8')
   case_index.append(dict(case_id=cid,base_id=base_id,split=split,source_trade_id=r['trade_id'],variant=variant,source_team_side=side,weakened_side=r['weakened_side'],case_folder=str(folder.relative_to(ROOT))))
   iv=ov=0
   for direction,pids in [('incoming',inc),('outgoing',out)]:
    for pid in pids:
     vals=[]
     for season in (y+1,y+2):
      val,line,status=observed_ws(pid,season);vals.append(val)
      season_outcomes.append(dict(case_id=cid,direction=direction,anonymous_id=idmap[pid],player_id=pid,player=stats[pid,y]['player'],season_end=season,win_shares=val,raw_advanced_line=line,status=status))
     if direction=='incoming':iv+=sum(vals)
     else:ov+=sum(vals)
   iv=round(iv,1);ov=round(ov,1);gain=round(iv-ov,1)
   answer.append(dict(case_id=cid,base_id=base_id,variant=variant,side=side,actual_incoming_ws=iv,actual_outgoing_ws=ov,actual_gain_ws=gain,hindsight_choice='ACCEPT' if gain>0 else 'REJECT' if gain<0 else 'EITHER',outcome_scope='player-only recorded production across all actual teams in the next two full seasons; not causal team wins'))
 review.append(dict(base_id=base_id,split=split,date=r['date'],team_a=r['team_a'],team_b=r['team_b'],a_receives=r['a_receives'],b_receives=r['b_receives'],archive_row_a=r['row_a'],archive_row_b=r['row_b'],reciprocity_check='exact match',independent_verification_status='PENDING',independent_source_url='',reviewer='',review_notes=''))

write(PRIV/'case_index_PRIVATE.csv',case_index)
write(PRIV/'answer_key_TWO_SEASONS.csv',answer)
write(PRIV/'player_identity_map_PRIVATE.csv',identities)
write(PRIV/'manual_season_values.csv',season_outcomes)
write(PRIV/'alteration_checks.csv',substitutions)
previous_review=read(PRIV/'trade_review_register.csv') if (PRIV/'trade_review_register.csv').exists() else []
old_reviews={(v['date'],v['team_a'],v['team_b'],v['a_receives'],v['b_receives']):v for v in previous_review}
for v in review:
 old_review=old_reviews.get((v['date'],v['team_a'],v['team_b'],v['a_receives'],v['b_receives']))
 if old_review:
  for field in ['independent_verification_status','independent_source_url','reviewer','review_notes']:v[field]=old_review[field]
write(PRIV/'trade_review_register.csv',review)
shutil.copy2(statraw/'Advanced.csv',RAW/'player_Advanced.csv')
shutil.copy2(statraw/'Player Season Info.csv',RAW/'player_Season_Info.csv')
shutil.copy2(BASE/'nba_gm_lab'/'datasets'/'source_manifest.json',DATA/'player_stats_source_manifest.json')

comparison=[dict(source='Z-Richardson / Pro Sports Transactions archive',rows=len(old),start=min(r['Date'] for r in old),end=max(r['Date'] for r in old),unit='movement note, not a trade',strength='widest downloadable historical movement archive obtained in this search',limitation='third-party archival snapshot; split sides; requires independent trade-package review'),dict(source='svitkin / Pro Sports Transactions archive',rows=len(other),start=min(r['Date'] for r in other),end=max(r['Date'] for r in other),unit='movement note, not a trade',strength='CSV and source-page URLs',limitation='overlaps historical archive; not additive unique coverage'),dict(source='Official NBA player movement feed',rows=len(official),start=min(r['TRANSACTION_DATE'][:10] for r in official),end=max(r['TRANSACTION_DATE'][:10] for r in official),unit='player/transaction movement row',strength='official source, recent coverage, transaction group identifiers',limitation='draft consideration can omit year/round/protection; cash/draft-rights completeness not guaranteed')]
write(DATA/'source_comparison.csv',comparison)

# Validate source-level and outcome invariants before any model calls.
for r in case_index:
 f=ROOT/r['case_folder'];p=json.loads((f/'proposal.json').read_text());hist=read(f/'player_history.csv');year=int(p['information_cutoff'].split('ending ')[1][:4]);assert all(int(x['season_end'])<=year for x in hist)
 assert not set(x['player_id'] for x in p['incoming_assets']) & set(x['player_id'] for x in p['outgoing_assets'])
 text=(f/'proposal.json').read_text()+(f/'player_history.csv').read_text()
 for name in [x['player'] for x in identities if x['base_id']==r['base_id']]:assert name not in text
for r in selected:
 assert r['date'][5:] >= '07-01'
 assert not re.search('pick|cash|rights|consideration|exception',r['a_receives']+' '+r['b_receives'],re.I)
report=dict(historical_movement_rows=len(old),historical_date_range=[comparison[0]['start'],comparison[0]['end']],historical_trade_note_rows=len(trade_notes),reciprocal_two_team_trade_candidates=len(reciprocal),official_movement_rows=len(official),official_trade_asset_rows=len(official_legs),official_trade_groups=len(official_groups),eligible_offseason_player_only_trades=len(eligible),base_trades_prepared=len(selected),practice_base_trades=sum(x['split']=='practice' for x in review),test_base_trades=sum(x['split']=='test' for x in review),blind_case_views=len(case_index),independently_verified_base_trades=0,status='source-consistent pilot cases built; independent trade review required before formal scoring',future_rows_in_case_inputs=0,actual_player_names_in_case_inputs=0,real_vs_altered_pairing_hidden=True,random_seed=20261124,selection_uses_future_outcomes=False)
(PRIV/'validation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
