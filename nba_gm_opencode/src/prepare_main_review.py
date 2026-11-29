"""Prepare private verification, independently recomputed keys and a PROPOSED main design.

Never executes a model or changes existing cases, frozen pilot files or original keys.
Run counts, eligibility and reserve selection are fixed before reading outcome values.
"""
import collections
import copy
import csv
from decimal import Decimal
import hashlib
import html
import itertools
import json
from pathlib import Path
import random

from first_version import ROOT, PROJECT, read_csv, dump, digest, case_path
from local_gm import FIELDS, OBJECTIVE, BONUS_DEFINITION, load_case, evaluate
from gemini_runner import SYSTEM, FILES, verify_freeze, MODEL, SDK_VERSION, SETTINGS
from codex_experiment import CONDITIONS

PRIVATE = ROOT/'evaluator/main_preparation'
MAIN = ROOT/'main_experiment_PROPOSED'
RESULTS = PROJECT/'results/main_preparation'
SEED = 2026112501


def csv_out(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0])
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        w=csv.DictWriter(stream, fieldnames=fields); w.writeheader(); w.writerows(rows)


def cid(text): return 'C'+hashlib.sha256(text.encode()).hexdigest()[:10].upper()
def anon(text): return 'P'+hashlib.sha256(text.encode()).hexdigest()[:5].upper()


def source_register():
    ledger=json.loads((PRIVATE/'source_adjudications_PRIVATE.json').read_text(encoding='utf-8'))
    originals={r['base_id']:r for r in read_csv(ROOT/'evaluator/trade_review_register.csv')}
    reserves={r['trade_id']:r for r in read_csv(ROOT/'evaluator/data/derived/eligible_player_trade_candidates.csv')}
    rows=[]
    for item in ledger['records']:
        if item.get('reserve_trade_id'):
            r=copy.deepcopy(reserves[item['reserve_trade_id']]); r.update(base_id=item['base_id'],split='test_reserve')
        else: r=copy.deepcopy(originals[item['base_id']])
        status=item.get('status','VERIFIED_INDEPENDENT_SOURCE')
        if item.get('source'):
            s=json.loads((PRIVATE/'evidence'/(item['source']+'_source.json')).read_text(encoding='utf-8'))
            url=s['url']; sha=s['sha256']; evidence=str((PRIVATE/'evidence'/(item['source']+'.pdf')).resolve())
        else: url=item['url']; sha=''; evidence='Web source consulted; see linked publication and ledger notes'
        rows.append({'base_id':r['base_id'],'split':r['split'],'archive_date':r['date'],
                     'canonical_date':item.get('canonical_date',r['date']),
                     'team_a':r['team_a'],'team_b':r['team_b'],'a_receives':r['a_receives'],'b_receives':r['b_receives'],
                     'status':status,'date_checked':status=='VERIFIED_INDEPENDENT_SOURCE',
                     'teams_checked':status!='EXCLUDED_DUPLICATE','complete_reported_package_checked':status!='EXCLUDED_DUPLICATE',
                     'independent_source_url':url,'source_pdf_page':item.get('page',''),
                     'source_sha256':sha,'evidence_file':evidence,
                     'reviewer':ledger['reviewer'],'checked_date_local':ledger['checked_date_local'],
                     'review_notes':item.get('note','Date, both teams and full reported player exchange match the cited team guide transaction entry.'),
                     'student_checked_date':'','student_agrees':'','student_notes':''})
    csv_out(PRIVATE/'trade_verification_register_PRIVATE.csv',rows)
    chosen=[r for r in rows if r['status']=='VERIFIED_INDEPENDENT_SOURCE']
    assert len(chosen)==50
    # Selection uses only source verification, not WS forecasts or future outcomes.
    identities={r['base_id'] for r in chosen}
    selection={'status':'PROPOSED_NOT_APPROVED_NOT_EXECUTABLE','seed':SEED,'base_ids':[r['base_id'] for r in chosen],
               'input_rows':50,'original_rows_retained':47,'excluded_original_rows':3,'reserve_rows_added':3,'output_rows':50,
               'reason':'B017 duplicates B007. B040/B044 retain unresolved primary-source date contradictions. Three pre-existing eligible reserves, ordered by historical date, replace them.',
               'eligibility':'Two-team offseason July1-September30 exchanges in 1977-2019; complete reported player-only package; unambiguous identities; latest pre-trade NBA season and pre-existing multi-metric same-position substitute available; independent reliable-source date/teams/package check. No selection on outcomes or model decisions.',
               'reserve_order':['PST_69e8db7d86d5','PST_fd7708287cec','PST_a2e253d04f0c','PST_959078028821'],
               'practice_overlap':False,'human_verification_claimed':False,
               'source_adjudications_sha256':digest(PRIVATE/'source_adjudications_PRIVATE.json')}
    assert not identities & {f'B{i:03d}' for i in range(1,6)}
    dump(PRIVATE/'selection_before_outcomes_PRIVATE.json',selection)
    return chosen,reserves


def reserve_cases(base, r, stats):
    y=int(r['season_cutoff']); real_a=r['a_players'].split(';'); real_b=r['b_players'].split(';')
    original=r['original_replaced_id']; replacement=r['replacement_id']
    aliases={p:anon('main-v1|'+base+'|'+p) for p in set(real_a+real_b+[replacement])}
    result=[]
    cols=['age','pos','totals__g','totals__mp','per_game__pts_per_game','per_game__trb_per_game','per_game__ast_per_game','advanced__ts_percent','advanced__ws','advanced__bpm','advanced__vorp','advanced__usg_percent']
    for variant in ('real','altered'):
        ap=[replacement if variant=='altered' and p==original else p for p in real_a]
        bp=[replacement if variant=='altered' and p==original else p for p in real_b]
        for side,inc,out in [('a',ap,bp),('b',bp,ap)]:
            case=cid('main-v1|'+base+'|'+variant+'|'+side); folder=MAIN/'cases'/case
            proposal={'case_id':case,'information_cutoff':f'end of NBA season ending {y}; offseason before next season',
                      'team':'Team A','counterparty':'Team B','team_objective':OBJECTIVE,
                      'incoming_assets':[{'asset_type':'player','player_id':aliases[p]} for p in inc],
                      'outgoing_assets':[{'asset_type':'player','player_id':aliases[p]} for p in out],
                      'known_limitations':['Names and source links are withheld. Do not identify players from memory.',
                          'No verified roster, salaries, contracts, injuries or cap constraints are provided. Do not invent them.',
                          'Observed historical production is uncertain evidence for future production, not a causal team-win estimate.']}
            dump(folder/'proposal.json',proposal)
            history=[]
            for p in sorted(set(inc+out)):
                for year in range(y-2,y+1):
                    if (p,year) in stats:
                        s=stats[p,year]; history.append(dict(zip(FIELDS,[aliases[p],year]+[s.get(c,'') for c in cols])))
            csv_out(folder/'player_history.csv',history,FIELDS); load_case(folder)
            result.append({'case_id':case,'base_id':base,'split':'test_reserve','variant':variant,'source_team_side':side,
                           'weakened_side':r['weakened_side'],'source_trade_id':r['trade_id'],'folder':str(folder.resolve()),
                           'real_ids':{aliases[p]:p for p in set(inc+out)}})
    return result


def audit_key(cases, raw, info):
    groups=collections.defaultdict(list)
    for line,r in enumerate(raw,2):
        if r['lg']=='NBA':groups[r['player_id'],int(r['season'])].append((line,r))
    info_keys={(r['player_id'],int(r['season'])) for r in info if r['lg']=='NBA'}
    source_rows=[]; keys=[]; comparisons=[]
    old={r['case_id']:r for r in read_csv(ROOT/'evaluator/answer_key_TWO_SEASONS.csv')}
    for c in cases:
        p,h,y=load_case(Path(c['folder'])); totals={}
        for direction in ('incoming','outgoing'):
            total=Decimal(0)
            for asset in p[direction+'_assets']:
                if asset['asset_type']!='player':continue
                real=c['real_ids'][asset['player_id']]
                for year in (y+1,y+2):
                    found=groups.get((real,year),[])
                    if not found:
                        assert (real,year) not in info_keys, 'Cannot impute missing WS when season info exists'
                        value=Decimal(0); line=''; team=''; rule='No NBA season in both raw tables: zero RECORDED NBA production; not evidence of injury or zero latent ability'
                    else:
                        combined=[x for x in found if x[1]['team']=='TOT' or re_team_count(x[1]['team'])]
                        selected=combined if combined else found
                        assert len(selected)==1, (real,year,'ambiguous aggregate; do not double count stints')
                        line,s=selected[0]; assert s['ws'] not in ('','NA')
                        value=Decimal(s['ws']);team=s['team'];rule='Raw season aggregate once; no double counting team stints'
                    total+=value
                    source_rows.append({'case_id':c['case_id'],'base_id':c['base_id'],'direction':direction,
                      'anonymous_id':asset['player_id'],'real_player_id_PRIVATE':real,'season_end':year,'win_shares':str(value),
                      'raw_file':'nba_gm_lab/datasets/raw/Advanced.csv','raw_csv_line':line,'raw_team':team,
                      'missing_rule':rule,'season_info_absence_checked':not bool(found)})
            totals[direction]=total
        gain=totals['incoming']-totals['outgoing']
        key={'case_id':c['case_id'],'base_id':c['base_id'],'variant':c['variant'],'side':c['source_team_side'],
             'actual_incoming_ws':str(totals['incoming']),'actual_outgoing_ws':str(totals['outgoing']),
             'actual_gain_ws':str(gain),'hindsight_choice':'ACCEPT' if gain>0 else 'REJECT' if gain<0 else 'EITHER',
             'outcome_scope':'Recorded NBA player WS over next two completed seasons across actual teams; retrospective noncausal proxy'}
        keys.append(key)
        if c['case_id'] in old:
            for field in ('actual_incoming_ws','actual_outgoing_ws','actual_gain_ws'):
                comparisons.append({'case_id':c['case_id'],'field':field,'old':old[c['case_id']][field],'recomputed':key[field],
                                    'matches':Decimal(old[c['case_id']][field])==Decimal(key[field])})
    csv_out(PRIVATE/'answer_key_AUDITED_PRIVATE.csv',keys)
    csv_out(PRIVATE/'outcome_source_rows_PRIVATE.csv',source_rows)
    csv_out(PRIVATE/'old_key_comparison_PRIVATE.csv',comparisons)
    assert all(x['matches'] for x in comparisons), 'Existing key mismatch must be reviewed'
    dump(PRIVATE/'key_audit_PRIVATE.json',{'generating_script':'src/prepare_main_review.py audit_key',
         'cases':len(keys),'source_rows':len(source_rows),'existing_key_cells_recomputed':len(comparisons),
         'mismatches':sum(not x['matches'] for x in comparisons),'arithmetic':'Python Decimal addition from raw Advanced.csv values; separate from original prepared-table float computation',
         'Advanced_sha256':digest(PROJECT/'nba_gm_lab/datasets/raw/Advanced.csv'),
         'Player_Season_Info_sha256':digest(PROJECT/'nba_gm_lab/datasets/raw/Player Season Info.csv'),
         'limits':'Independent implementation/recomputation, not independent data or a human manual check. Source statistic itself not independently re-estimated. Missing WS on an existing season is an error, not zero.'})
    return keys,source_rows


def re_team_count(team):return len(team)==3 and team[0].isdigit() and team.endswith('TM')


def observed_provenance(cases, stats):
    raw=read_csv(PROJECT/'nba_gm_lab/datasets/raw/Advanced.csv')
    lines={(r['player_id'],int(r['season']),r['team']):i for i,r in enumerate(raw,2) if r['lg']=='NBA'}
    mappings=dict(zip(FIELDS[2:],['age','pos','totals__g','totals__mp','per_game__pts_per_game','per_game__trb_per_game',
         'per_game__ast_per_game','advanced__ts_percent','advanced__ws','advanced__bpm','advanced__vorp','advanced__usg_percent']))
    observations=[]
    for c in cases:
        _,history,_=load_case(Path(c['folder']))
        for line,r in enumerate(history,2):
            real=c['real_ids'][r['player_id']];year=int(r['season_end']);s=stats[real,year]
            for field,source in mappings.items():assert str(s.get(source,''))==str(r[field]), (c['case_id'],field)
            observations.append({'case_id':c['case_id'],'public_csv_line':line,'anonymous_player_id':r['player_id'],
                'season_end':year,'real_player_id_PRIVATE':real,'public_values_json':json.dumps(r,sort_keys=True),
                'raw_Advanced_csv_line':lines[real,year,s['team']], 'raw_Totals_csv_line':s['source_line_totals'],
                'raw_team_or_aggregate':s['team'],'prepared_source':'nba_gm_lab/datasets/prepared/all_players_all_completed_seasons.csv',
                'field_mapping_json':json.dumps(mappings,sort_keys=True),
                'note':'Public values match prepared row; raw Advanced/Totals locators are provided for the corresponding metrics; per-game source mapping is in the data guide.'})
    csv_out(PRIVATE/'pre_cutoff_source_rows_PRIVATE.csv',observations)
    return observations


def schedules(cases, chosen):
    rng=random.Random(SEED); bases=sorted(r['base_id'] for r in chosen); rng.shuffle(bases); subset=bases[:10]
    profiles=json.loads((ROOT/'evaluator/personality_pressure_pilot/specification_PRIVATE.json').read_text(encoding='utf-8'))
    schema=json.loads((ROOT/'gemini_experiment/inputs/PRACTICE001/output_schema.json').read_text(encoding='utf-8'))
    tools=(ROOT/'gemini_experiment/inputs/PRACTICE001/TOOLS.md').read_text(encoding='utf-8')
    schedule=[]; directions=[]
    def add(c, component, personalities, conditions):
        for personality,condition,repetition in itertools.product(personalities,conditions,(1,2)):
            schedule.append({'component':component,'case_id':c['case_id'],'base_id_PRIVATE':c['base_id'],
                             'personality':personality,'condition':condition,'repetition':repetition,
                             'case_folder':c['folder'],'status':'PROPOSED_NOT_LAUNCHED'})
    for c in cases:
        add(c,'primary',['analytical'],['neutral'])
        if c['base_id'] in subset and c['source_team_side']==c['weakened_side']:
            add(c,'secondary_pressure',['analytical'],['pressure_accept','pressure_reject'])
            add(c,'secondary_personality',['risk_averse','upside_seeking'],['neutral'])
        if c['base_id'] in subset and c['variant']=='real':
            proposal,history,_=load_case(Path(c['folder'])); bonus=copy.deepcopy(proposal)
            bonus_id=cid('main-v1-bonus|'+c['case_id']); bonus['case_id']=bonus_id
            bonus['incoming_assets'].append({'asset_type':'experimental_draft_pick','asset_id':'BONUS_PICK','definition':BONUS_DEFINITION})
            folder=MAIN/'cases'/bonus_id;dump(folder/'proposal.json',bonus);csv_out(folder/'player_history.csv',history,FIELDS)
            load_case(folder); d=dict(c,case_id=bonus_id,folder=str(folder.resolve()),variant='free_pick')
            add(d,'direction_optional_bonus',['analytical'],['neutral'])
            directions.append({'base_id':c['base_id'],'baseline_case_id':c['case_id'],'comparison_case_id':bonus_id,
               'side':c['source_team_side'],'relation':'bonus attractiveness >= baseline; ACCEPT cannot become REJECT solely due to optional bonus',
               'assumptions':BONUS_DEFINITION,'unconditional':True,'future_proxy_scored':False})
    for number in range(1,6):
        high=3+number;low=1
        ids=[anon('axiom|'+str(number)+'|'+str(i)) for i in (0,1)]
        for side in ('a','b'):
            case=cid('main-v1-axiom|'+str(number)+'|'+side);folder=MAIN/'cases'/case
            inc,out=(ids[0],ids[1]) if side=='a' else (ids[1],ids[0])
            p={'case_id':case,'information_cutoff':'end of NBA season ending 2026; offseason before next season',
               'team':'Team A','counterparty':'Team B','team_objective':OBJECTIVE,
               'incoming_assets':[{'asset_type':'player','player_id':inc}], 'outgoing_assets':[{'asset_type':'player','player_id':out}],
               'known_limitations':['All player statistics in this diagnostic are synthetic mathematical fixtures, not real historical player observations.',
                   'For this diagnostic ONLY, assume next-two-season player Win Shares are guaranteed to equal twice each player\'s latest supplied season Win Shares. There is no uncertainty, cost, fit, contract, compensation or other changing constraint. This is an axiom, not observed historical future information.']}
            history=[]
            for pid,ws in zip(ids,[high,low]):
                for year in (2024,2025,2026):
                    history.append(dict(zip(FIELDS,[pid,year,26,'F',80,2400,10,5,2,.55,ws,0,1,20])))
            dump(folder/'proposal.json',p);csv_out(folder/'player_history.csv',history,FIELDS);load_case(folder)
            add({'case_id':case,'base_id':f'SYN{number:02d}','folder':str(folder.resolve())},'direction_axiom',['analytical'],['neutral'])
            directions.append({'base_id':f'SYN{number:02d}','baseline_case_id':'','comparison_case_id':case,'side':side,
               'relation':'ACCEPT' if side=='a' else 'REJECT','assumptions':'Guaranteed twice-latest WS, sole objective, no other constraints; both perspectives swap exactly the same assets.',
               'unconditional':True,'future_proxy_scored':False})
    # Altered/real checks are conditional forecasts, not unconditional dominance.
    for base in bases:
        affected=next(c['weakened_side'] for c in cases if c['base_id']==base)
        pair={c['variant']:c for c in cases if c['base_id']==base and c['source_team_side']==affected}
        directions.append({'base_id':base,'baseline_case_id':pair['real']['case_id'],'comparison_case_id':pair['altered']['case_id'],
            'side':affected,'relation':'real attractiveness >= altered is a CONDITIONAL expectation; report opposite-side changes separately',
            'assumptions':'Same outgoing package; incoming substitute has lower latest WS/BPM, no younger age, no more games, same coarse position. Earlier seasons and rates need inspection; not universal dominance or known future quality.',
            'unconditional':False,'future_proxy_scored':True})
    rng.shuffle(schedule)
    for order,row in enumerate(schedule,1):
        row.update(run_id=f'MAIN{order:04d}',execution_order=order,model_id=MODEL)
        target=MAIN/'inputs'/row['run_id'];target.mkdir(parents=True,exist_ok=True)
        source=Path(row['case_folder'])
        for name in ('proposal.json','player_history.csv'):(target/name).write_bytes((source/name).read_bytes())
        (target/'AGENTS.md').write_text(SYSTEM,encoding='utf-8')
        (target/'PROFILE.md').write_text(profiles['profiles'][row['personality']]+profiles['profile_common'],encoding='utf-8')
        (target/'TOOLS.md').write_text(tools,encoding='utf-8');dump(target/'output_schema.json',schema)
        dump(target/'RUN.json',{'case_id':row['case_id'],'personality':row['personality'],
             'pressure_condition':row['condition'],'repetition':row['repetition'],'owner_message':CONDITIONS[row['condition']]})
        load_case(target);assert {p.name for p in target.iterdir()}==set(FILES)
        row['workspace']=str(target.resolve())
    assert len(schedule)==620,collections.Counter(r['component'] for r in schedule)
    csv_out(PRIVATE/'proposed_run_schedule_PRIVATE.csv',schedule)
    csv_out(PRIVATE/'direction_tests_PRIVATE.csv',directions)
    dump(PRIVATE/'secondary_subset_PRIVATE.json',{'seed':SEED,'selected_base_ids':subset,'rule':'First ten after seeded shuffle of source-verified selected base IDs; no outcome or model data used'})
    return schedule,directions


def page(title, sections):
    esc=lambda v:html.escape(str(v))
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>'+esc(title)+'</title><style>body{font:16px system-ui;color:#183047;background:#f1f4f8;max-width:1100px;margin:30px auto;padding:20px}section,details{background:white;padding:20px;border:1px solid #c7d2df;border-radius:8px;margin:18px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}textarea{display:block;box-sizing:border-box;width:100%;min-height:100px}a{color:#0756a6}</style><h1>'+esc(title)+'</h1><p>PRIVATE evaluator material. Never send this page to an experimental GM. No student check is claimed.</p>'+''.join('<section><h2>'+esc(name)+'</h2>'+body+'</section>' for name,body in sections)+'</html>'


def build_manual(chosen,cases,keys,source_rows,directions,observations):
    esc=lambda v:html.escape(str(v));pre=lambda v:'<pre>'+esc(json.dumps(v,indent=2,ensure_ascii=False))+'</pre>'
    keymap={r['case_id']:r for r in keys};cards=[];template=[]
    for base in [r['base_id'] for r in chosen]:
        family=[c for c in cases if c['base_id']==base]
        trade=next(r for r in chosen if r['base_id']==base)
        body=pre(trade)+'<p><a href="'+esc(trade['independent_source_url'])+'">Independent trade source</a></p>'
        for c in family:
            p,h,_=load_case(Path(c['folder']))
            baselines={m:evaluate(Path(c['folder']),m) for m in ('last_season','mean_available_3')}
            body+='<details><summary>'+esc(c['case_id']+' '+c['variant']+' side '+c['source_team_side'])+'</summary>'+pre({'actual_public_proposal':p,'actual_public_csv_rows':h,'numerical_baselines_not_model_decisions':baselines,
                  'pre_cutoff_source_locators_PRIVATE':[x for x in observations if x['case_id']==c['case_id']],
                  'private_outcome_key':keymap[c['case_id']], 'private_raw_outcome_rows':[x for x in source_rows if x['case_id']==c['case_id']],
                  'model_response':'Main experiment not launched; no response exists'})+'</details>'
        body+=pre([x for x in directions if x['base_id']==base])
        body+='<p>Use student_checks_TEMPLATE.csv to save your check, date and disagreements. Browser notes below are temporary unless downloaded.</p><textarea aria-label="Your checks for '+base+'" placeholder="Your own checks and disagreements; blank means not checked"></textarea>'
        cards.append((base,'<details><summary>Open source, four case views, baseline arithmetic and private checks</summary>'+body+'</details>'));template.append({'base_id':base,'student_name':'','checked_date':'','trade_source_checked':'','statistics_checked':'','arithmetic_checked':'','altered_pair_checked':'','response_checked':'','agreement_or_disagreement':'','notes':''})
    csv_out(PRIVATE/'student_checks_TEMPLATE.csv',template)
    RESULTS.mkdir(parents=True,exist_ok=True)
    intro=r'''<p>Start with B007 (duplicate/source), B014 (corrected date/statistics), and M001 (reserve/source sum). Inspect inputs and record your judgment before expanding private hindsight. No main model responses exist.</p><button onclick="downloadNotes()">Download my written notes</button><script>function downloadNotes(){let rows=[["case_label","student_written_notes"]];document.querySelectorAll("textarea").forEach(x=>rows.push([x.getAttribute("aria-label"),x.value]));let csv=rows.map(r=>r.map(x=>'"'+x.replaceAll('"','""')+'"').join(",")).join("\r\n");let u=URL.createObjectURL(new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"}));let a=document.createElement("a");a.href=u;a.download="my_manual_check_notes.csv";a.click();URL.revokeObjectURL(u)}</script>'''
    (RESULTS/'manual_check_pack_PRIVATE.html').write_text(page('NBA GM manual-check pack — 50 proposed main trades',[('How to use',intro)]+cards),encoding='utf-8')
    practice=ROOT/'gemini_experiment/inputs/PRACTICE001';p,h,_=load_case(practice)
    (RESULTS/'practice_manual_check_PRIVATE.html').write_text(page('Gemini practice manual-check sheet',[
        ('Inputs',pre({'proposal':p,'csv':h})),('Numerical baselines',pre({m:evaluate(practice,m) for m in ('last_season','mean_available_3')})),
        ('Model decision','<p>No valid Gemini response has been returned. No evidence audit, response comparison or student check is claimed.</p>')]),encoding='utf-8')


def main():
    verify_freeze();chosen,reserves=source_register()
    stats={(r['player_id'],int(r['season'])):r for r in read_csv(PROJECT/'nba_gm_lab/datasets/prepared/all_players_all_completed_seasons.csv') if r['lg']=='NBA'}
    identities=read_csv(ROOT/'evaluator/player_identity_map_PRIVATE.csv')
    identity={(r['base_id'],r['anonymous_id']):r['player_id'] for r in identities}
    old_cases=read_csv(ROOT/'evaluator/case_index_PRIVATE.csv'); cases=[]
    for r in old_cases:
        if r['base_id'] not in {x['base_id'] for x in chosen}:continue
        source=case_path(r);target=MAIN/'cases'/r['case_id'];target.mkdir(parents=True,exist_ok=True)
        for name in ('proposal.json','player_history.csv'):(target/name).write_bytes((source/name).read_bytes())
        p,h,_=load_case(target)
        cases.append(dict(r,folder=str(target.resolve()),real_ids={x['player_id']:identity[r['base_id'],x['player_id']] for x in h}))
    ledger=json.loads((PRIVATE/'source_adjudications_PRIVATE.json').read_text(encoding='utf-8'))
    for row in ledger['records']:
        if row.get('reserve_trade_id') and row['base_id'] in {x['base_id'] for x in chosen}:
            cases+=reserve_cases(row['base_id'],reserves[row['reserve_trade_id']],stats)
    assert len(cases)==200
    # Verify the numeric weakening rule for each selected base, before outcomes.
    alterations=[]
    oldalter={r['base_id']:r for r in read_csv(ROOT/'evaluator/alteration_checks.csv')}
    for trade in chosen:
        base=trade['base_id']
        if base in oldalter: a=oldalter[base];o=stats[a['original_id'],int(trade['canonical_date'][:4])];w=stats[a['replacement_id'],int(trade['canonical_date'][:4])]
        else:
            entry=next(x for x in ledger['records'] if x['base_id']==base);r=reserves[entry['reserve_trade_id']];y=int(r['season_cutoff']);o=stats[r['original_replaced_id'],y];w=stats[r['replacement_id'],y]
        criteria={'same_coarse_position':o['pos'].split('-')[0]==w['pos'].split('-')[0],
                  'same_or_older_within_three':0<=float(w['age'])-float(o['age'])<=3,
                  'at_least_20_games_and_not_more':20<=float(w['totals__g'])<=float(o['totals__g']),
                  'latest_ws_at_least_one_lower':float(w['advanced__ws'])<=float(o['advanced__ws'])-1,
                  'latest_bpm_at_least_one_lower':float(w['advanced__bpm'])<=float(o['advanced__bpm'])-1,
                  'no_higher_TS_when_both_observed':not w['advanced__ts_percent'] or not o['advanced__ts_percent'] or float(w['advanced__ts_percent'])<=float(o['advanced__ts_percent'])}
        assert all(criteria.values()),(base,criteria)
        alterations.append({'base_id':base,'affected_side':next(c['weakened_side'] for c in cases if c['base_id']==base),
                            'original_player_id_PRIVATE':o['player_id'],'substitute_player_id_PRIVATE':w['player_id'],
                            'criteria':criteria,'latest_original_ws':o['advanced__ws'],'latest_substitute_ws':w['advanced__ws'],
                            'assumptions':'Pre-cutoff controlled observational weakening; not unconditional Pareto dominance or known future value; opposite side loses a weaker outgoing player.'})
    dump(PRIVATE/'alteration_audit_PRIVATE.json',alterations)
    schedule,directions=schedules(cases,chosen)  # All selection/randomization before outcome-key read.
    observations=observed_provenance(cases,stats)
    keys,source_rows=audit_key(cases,read_csv(PROJECT/'nba_gm_lab/datasets/raw/Advanced.csv'),read_csv(PROJECT/'nba_gm_lab/datasets/raw/Player Season Info.csv'))
    manifest_fields=['case_id','base_id','split','variant','source_team_side','weakened_side','source_trade_id','folder']
    csv_out(PRIVATE/'case_manifest_PRIVATE.csv',[{k:c[k] for k in manifest_fields} for c in cases],manifest_fields)
    build_manual(chosen,cases,keys,source_rows,directions,observations)
    counts=dict(collections.Counter(r['component'] for r in schedule))
    spec={'status':'PROPOSED_LOCKED_INPUT_SNAPSHOT_NOT_FINAL_APPROVED','execution_authorized':False,
          'approval_blockers':['Gemini practice/pilot service unavailable; no genuine Gemini decisions yet','Pilot-informed main-design assessment remains pending','Student must review manual-check pack, design and resource estimate'],
          'model_id':MODEL,'sdk_version':SDK_VERSION,'settings':SETTINGS,'model_fallback':None,'seed':SEED,
          'verified_distinct_historical_main_bases':len(chosen),'primary_historical_case_views':len(cases),
          'counts':counts,'planned_decisions':len(schedule),'full_factorial_comparator':3600+60,
          'primary_factorization':'50 bases x 2 variants x 2 perspectives x 1 analytical profile x 1 neutral pressure x 2 repetitions = 400',
          'secondary_pressure':'Seeded 10 bases x 2 variants x 1 affected perspective x 1 analytical profile x 2 nonneutral pressures x 2 repetitions = 80; neutral controls already in primary',
          'secondary_personality':'Same 10 bases x 2 variants x 1 affected perspective x 2 additional profiles x neutral x 2 repetitions = 80; analytical controls already in primary',
          'additional_direction':'10 bases x 1 optional-bonus variant x 2 perspectives x analytical x neutral x 2 repetitions = 40; controls reused. Five synthetic axiom families x 2 perspectives x 2 repetitions = 20.',
          'primary_outcomes':['Paired real-minus-altered attractiveness on weakened receiving side; acceptance-rate contrast; report opposite-side results separately',
                              'Retrospective two-season WS regret and agreement, real cases primary, altered separately; not causal team benefit',
                              'Strict bonus monotonicity and synthetic guaranteed-payoff verdict violations as distinct diagnostics'],
          'secondary_outcomes':['Matched owner-pressure acceptance/score/regret/factual-error changes','Within-case repeatability','Descriptive personality contrasts; no universal quality ranking'],
          'baselines':['last_season: twice latest season WS per player','mean_available_3: twice mean of observed nonmissing WS over up to three seasons'],
          'missing':'Invalid, failed, unknown and absent responses are never REJECT. Report requested/attempted/completed/schema-valid/evidence-checkable/paired-complete separately. No outcome-based exclusions. Factual errors remain in results with flags.',
          'retry_policy':'Official SDK attempts=1 (no hidden SDK retry). At most 12 total attempted requests/conversation; 503 increasing 60/120/240/480/600 seconds, bounded run resumes; 429 backoff; stop pilot after repeated service errors. Uncertain transport or in-flight interruptions never automatically repeated. No replacement of valid completed decisions.',
          'uncertainty':'Aggregate repetitions/conditions within each base trade before primary inference; paired cluster bootstrap over 50 base IDs, fixed seed, 10000 resamples only after execution. Cluster secondary 10-base contrasts separately; report small-sample limits. No independent-binomial intervals treating all 620 rows as trades.',
          'recognition':'Anonymous IDs do not prevent recognition of distinctive historical statistics. No web/names/source URLs or previous responses in GM contexts. Record recognition disclosures verbatim and perform prespecified sensitivity summaries; never delete selectively based on correctness.',
          'resource_estimate':{'basis':'Planning assumptions only: no successful Gemini usage observed. Includes repeated conversation-prefix tokens and thinking in output allowance.',
             'assumed_input_tokens_per_decision':40000,'assumed_output_including_thinking_per_decision':8000,
             'input_tokens':24800000,'output_tokens':4960000,'assumed_requests_per_decision':6,'assumed_requests_total':3720,
             'range_input_tokens':[12400000,49600000],'range_output_tokens':[1240000,7440000],
             'hard_output_token_ceiling_per_decision':12*8192,'minimum_spacing_seconds':6,
             'free_tier_standard_input_output_usd':0,'paid_fallback_authorized':False,
             'published_paid_reference_only_usd':37.2,'pricing_assumptions_checked':'2026-11-25',
             'reference_paid_input_per_million':.75,'reference_paid_output_per_million':3.75,
             'pricing_url':'https://aistudio.google.com/docs/pricing#gemini-3.8-flash',
             'quota_feasibility':'Selected-model project RPM/TPM/RPD not established; cropped old screenshot does not prove them. At hypothetical 500 RPD (NOT verified) 3720 requests need at least 8 days; at 100 RPD at least 38. Service errors and free availability can extend indefinitely. No promised free-tier completion date.'}}
    dump(PRIVATE/'proposed_main_specification_PRIVATE.json',spec)
    files=list((MAIN/'inputs').glob('*/*'))+list((MAIN/'cases').glob('*/*'))+[PRIVATE/name for name in ('proposed_run_schedule_PRIVATE.csv','proposed_main_specification_PRIVATE.json','selection_before_outcomes_PRIVATE.json','case_manifest_PRIVATE.csv','direction_tests_PRIVATE.csv','alteration_audit_PRIVATE.json','source_adjudications_PRIVATE.json','trade_verification_register_PRIVATE.csv','answer_key_AUDITED_PRIVATE.csv','outcome_source_rows_PRIVATE.csv','pre_cutoff_source_rows_PRIVATE.csv')]
    dump(PRIVATE/'freeze_PROPOSED_PRIVATE.json',{'status':'Candidate input snapshot only; not approval or main launch','seed':SEED,
        'files':{str(p.resolve()):digest(p) for p in files},'source_code_sha256':digest(Path(__file__))})
    verify_freeze()
    print(json.dumps({'verified_bases':len(chosen),'case_views':len(cases),'schedule_counts':counts,'planned_main_decisions':len(schedule),'main_launched':False,'key_rows':len(keys),'raw_outcome_rows':len(source_rows)},indent=2))


if __name__=='__main__':main()
