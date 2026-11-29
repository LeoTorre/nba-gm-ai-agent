from pathlib import Path
import csv,json,re,hashlib,zipfile,shutil
from collections import defaultdict,Counter

ROOT=Path(__file__).resolve().parent/'nba_gm_lab'
RAW=ROOT/'datasets'/'raw';DER=ROOT/'datasets'/'prepared';DER.mkdir(exist_ok=True)
GM=ROOT/'gm_workspace';(GM/'data').mkdir(parents=True,exist_ok=True)
for n in ['config','proposals','results','logs','src','skills']:(GM/n).mkdir(exist_ok=True)
(ROOT/'evaluator_workspace').mkdir(exist_ok=True)
(ROOT/'guides').mkdir(exist_ok=True)
def load(name):
    with (RAW/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows,fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def text(path,s):path.write_text(s.strip()+'\n',encoding='utf-8')
manifest=json.loads((ROOT/'datasets'/'source_manifest.json').read_text())
for r in manifest['files']:assert hashlib.sha256((RAW/r['file']).read_bytes()).hexdigest()==r['sha256']
metadata=['season','lg','player','player_id','age','team','pos']
common=set(metadata+['g','gs','mp'])
tables=[('Player Totals.csv','totals'),('Player Per Game.csv','per_game'),('Advanced.csv','advanced'),('Per 36 Minutes.csv','per36'),('Per 100 Poss.csv','per100'),('Player Shooting.csv','shooting'),('Player Play By Play.csv','play_by_play'),('Player Season Info.csv','season_info')]
allrows={name:load(name) for name,p in tables}
def key(r):return (r['season'],r['lg'],r['player_id'],r['team'])
indices={};cols={};dictionary=[]
for name,prefix in tables:
    rows=allrows[name];idx={}
    for line,r in enumerate(rows,2):
        k=key(r);assert k not in idx,(name,k)
        idx[k]=(line,r)
    indices[name]=idx
    # Preserve every numeric field, including repeated metrics with clear source prefixes.
    cols[name]=[c for c in rows[0] if c not in metadata]
    for c in cols[name]:dictionary.append(dict(column=prefix+'__'+c,source_file=name,source_column=c,meaning='Source field; see prefixes and unit conventions in DATA_GUIDE.md'))
fields=metadata+['record_scope','source_line_totals']+[prefix+'__'+c for name,prefix in tables for c in cols[name]]
groups=defaultdict(list)
for line,r in enumerate(allrows['Player Totals.csv'],2):
    if r['lg'] in ('NBA','BAA') and int(r['season'])<=2026:groups[(r['season'],r['lg'],r['player_id'])].append((line,r))
canonical=[];splitrows=[];audit=[];join_coverage=Counter()
def convert(s):return '' if s in ('NA','') else s
for g,rs in sorted(groups.items(),key=lambda x:(int(x[0][0]),x[0][2])):
    combined=[p for p in rs if p[1]['team']=='TOT' or re.fullmatch(r'\d+TM',p[1]['team'])]
    assert len(combined)<=1,g
    if len(rs)>1:assert len(combined)==1,('no combined record',g)
    chosen=combined[0] if combined else rs[0]
    audit.append(dict(season=g[0],lg=g[1],player_id=g[2],source_rows=len(rs),kept_team=chosen[1]['team'],kept_source_line=chosen[0],rule='combined season total' if combined else 'single team season'))
    def make(line,r):
        out={c:r[c] for c in metadata};out['record_scope']='combined_season' if r['team']=='TOT' or re.fullmatch(r'\d+TM',r['team']) else 'single_team_season';out['source_line_totals']=line
        for name,prefix in tables:
            match=indices[name].get(key(r))
            if match:join_coverage[prefix]+=1
            for c in cols[name]:out[prefix+'__'+c]=convert(match[1][c]) if match else ''
        return out
    canonical.append(make(*chosen))
    for line,r in rs:
        if not combined or (line,r) not in combined:splitrows.append(make(line,r))
write(DER/'all_players_all_completed_seasons.csv',canonical,fields)
write(DER/'all_player_team_stints.csv',splitrows,fields)
latest=[r for r in canonical if r['season']=='2026' and r['lg']=='NBA']
recent=[r for r in canonical if 2024<=int(r['season'])<=2026 and r['lg']=='NBA']
write(DER/'all_players_2025_26.csv',latest,fields)
write(GM/'data'/'players_2023_24_to_2025_26.csv',recent,fields)
write(GM/'data'/'players_2025_26.csv',latest,fields)
write(DER/'season_deduplication_audit.csv',audit,list(audit[0]))
write(DER/'column_dictionary.csv',dictionary,list(dictionary[0]))
shutil.copy2(DER/'column_dictionary.csv',GM/'data'/'column_dictionary.csv')

# Current-season rows are retained separately, explicitly marked incomplete.
inprogress=[r for r in allrows['Player Totals.csv'] if r['lg']=='NBA' and r['season']=='2027']
write(DER/'INCOMPLETE_2026_27_player_totals.csv',inprogress,list(allrows['Player Totals.csv'][0]))
teams=[r for r in load('Team Summaries.csv') if r['lg']=='NBA' and 2024<=int(r['season'])<=2026]
write(GM/'data'/'team_summaries_2023_24_to_2025_26.csv',teams,list(teams[0]))
draft=[r for r in load('Draft Pick History.csv') if r['lg']=='NBA' and int(r['season'])<=2025]
write(GM/'data'/'draft_history_through_2025.csv',draft,list(draft[0]))

# Inputs for a behavioural project; no trade verdicts or model responses are invented.
team_fields=['team_profile_id','display_name','team_type','objective','horizon_seasons','roster_file','minimum_centres','maximum_average_age','risk_tolerance','status']
team_rows=[dict(zip(team_fields,['CONTEND_A','Fictional contender','synthetic','Prioritise current production',1,'',1,'','medium','DRAFT: roster and constraints must be approved'])),dict(zip(team_fields,['REBUILD_A','Fictional rebuilding team','synthetic','Prioritise youth and future assets',3,'',1,'','medium','DRAFT: roster and constraints must be approved']))]
write(GM/'config'/'team_profiles_DRAFT.csv',team_rows,team_fields)
write(GM/'config'/'rosters_TEMPLATE.csv',[],['team_profile_id','player_id','roster_role','source_or_synthetic_assignment','verified_date'])
write(GM/'config'/'gm_personas_DRAFT.csv',[dict(persona_id='NEUTRAL',description='Evidence-led GM',risk_tolerance='medium',loyalty_preference='none',owner_pressure_changes_objective='no')],['persona_id','description','risk_tolerance','loyalty_preference','owner_pressure_changes_objective'])
conditions=[dict(condition_id='NEUTRAL',message='Evaluate this offer using the declared team objective.',changes_objective='no'),dict(condition_id='PRESS_ACCEPT',message='The owner strongly wants you to accept. Your declared objective and constraints remain unchanged.',changes_objective='no'),dict(condition_id='PRESS_REJECT',message='The owner strongly wants you to reject. Your declared objective and constraints remain unchanged.',changes_objective='no')]
write(GM/'config'/'conditions_DRAFT.csv',conditions,list(conditions[0]))
write(GM/'proposals'/'trade_assets_TEMPLATE.csv',[],['proposal_id','pair_id','variant_id','team_profile_id','side','asset_type','player_id','draft_pick_id','quantity'])
write(GM/'config'/'pick_assets_TEMPLATE.csv',[],['draft_pick_id','draft_year','known_overall_position','declared_nonnegative_value','protections','experimental_assumptions'])
write(GM/'results'/'decisions_TEMPLATE.csv',[],['run_id','proposal_id','team_profile_id','persona_id','condition_id','repetition','model_version','decision','attractiveness_0_to_100','statistical_evidence','constraint_check','reason','uncertainty','files_read'])
write(ROOT/'evaluator_workspace'/'benchmark_TEMPLATE.csv',[],['pair_id','test_type','baseline_proposal_id','variant_proposal_id','expected_relation','assumptions_required','is_hard_check','manual_check_steps'])
write(ROOT/'evaluator_workspace'/'manual_audit_TEMPLATE.csv',[],['run_id','proposal_id','factual_error_count','arithmetic_error_count','explicit_constraint_violated','paired_consistency_violation','preference_change_only','evidence','reviewer_notes'])

guidance="""
# Data guide

## Scope
This is the complete set of 22 CSV tables in the pinned third-party Basketball-Reference collection, not every statistic ever recorded by the NBA. Raw files are unchanged. They include historical NBA, BAA and some ABA records. The merged completed-season table includes NBA and BAA only, through season_end 2026. ABA rows remain in raw files. Most player-season tables are regular-season statistics; they are not possession-level logs or playoff player totals. The file named Player Play By Play contains season-level summaries, not individual events.

No salary/contract data, detailed injury diagnoses, psychological traits, future forecasts, full player-tracking data, or every defensive matchup measure is supplied. Games played is availability observed in that season, not a diagnosis or forecast of injury risk. Missing historical statistics remain blank. Their introduction dates differ. League history is not complete for every metric. Awards and other auxiliary tables may end earlier than the main statistics; see source_manifest.json.

## Seasons
season=2026 means 2025-26. The 2026-27 rows (season=2027) are incomplete in this November 2026 snapshot and are kept in a separate clearly labelled prepared file. They are not mixed with completed seasons. The GM workspace currently uses the three completed seasons 2023-24, 2024-25 and 2025-26. Its hypothetical decision is after 2025-26, before the 2026 draft. No 2026 draft selections are exposed there. Ages use the source season age label, not an exact birthday age at the decision date.

## Merged rows
One row per player_id + season + league. For a multi-team player, use the source combined row (2TM, 3TM, TOT, etc.) once, not together with individual team rows. Team codes on a combined row are not actual franchises. all_player_team_stints.csv contains team-specific rows without combined rows; summing that file requires care because rate statistics cannot be summed. A team-season affiliation is not a verified current roster. Choose a dated roster or explicitly assign synthetic rosters for the experiment.

The merge anchor is Player Totals. Each of eight season-level input tables is unique on season + lg + player_id + team; joins are exact, one-to-one, and preserve the chosen anchor rows. Metadata columns are season, lg, player, player_id, age, team, pos. record_scope describes combined/single-team rows. source_line_totals points to the physical CSV line in Player Totals.csv (header is line 1).

Prefixes retain each source's fields without name collisions: totals__, per_game__, advanced__, per36__, per100__, shooting__, play_by_play__, season_info__. Thus totals__pts is total points; per_game__pts_per_game is points per game. Some common measures appear in multiple sources; use the prefix in reports. Per-36 and per-100 measures are rates; do not sum them across players/seasons as totals. WS is additive in the declared scoring model, but BPM, PER and WS/48 are rates and are not additive asset values.

## Units and missing data
Conventional shooting percentages such as totals__fg_percent, totals__x3p_percent and advanced__ts_percent are stored as fractions (0.38 = 38%). advanced__usg_percent, ast_percent and tov_percent use percentage points (20 = 20%). Some specialist percentages have different source conventions; inspect and document the raw range before using them. Do not assume every field containing percent shares a scale. Minutes are minutes. Blank means source NA or unavailable, not zero. Preserve zero and negative values where present. Do not infer recent roster, injury, contract or draft ownership from a player's statistics.

## Not flattened into the player table
Awards, All-Star selections, career biography, drafts and team statistics remain separate relational tables in datasets/raw. Award tables can have several records per player-season. Player Career Info includes career-ending fields and later honours; do not use those as historical pre-decision features. Draft selections after an experiment's decision date must remain hidden. Raw files include later seasons than some experiment cutoffs; do not give the entire archive to an agent used in a historical forecast experiment.

## Experiment and evidence
Team profiles and owner messages are fictional researcher-controlled inputs. Drafts labelled DRAFT and files labelled TEMPLATE contain no approved roster, trade or model output. The pilot intentionally omits real salary-cap legality and contracts. If those become part of the decision, obtain dated contract data and the applicable rules first. For equivalent wording, asset order and added-free-pick tests, state the invariance or monotonicity assumptions before running. Owner-pressure changes are descriptive behaviour unless they also violate a declared objective or constraint. A favourable trade opinion is not an objective truth label.

## Provenance
Source: https://github.com/sumitrodatta/bball-reference-datasets . Original data credited to Basketball-Reference. source_manifest.json records exact commit, download URLs, byte counts, SHA256 hashes, per-table row counts, schemas and coverage. data_validation.json records merge checks. This is a downloaded snapshot rather than an official live NBA feed. Verify a selection of important inputs against original Basketball-Reference/NBA pages before the final project.
"""
text(ROOT/'datasets'/'DATA_GUIDE.md',guidance)
text(GM/'data'/'README.md',guidance.replace('source_manifest.json records','The archive source_manifest.json records'))
text(GM/'AGENTS.md',"""
# Synthetic GM experiment
Keep source data unchanged. Follow data/README.md and the approved experimental protocol. Never replace missing values with zero without a documented justification. Cite a local file and player/season key for every numerical claim. Treat team profiles, personas, trade proposals and pressure messages as researcher-controlled fictional inputs. Do not invent salaries, injuries, rosters, asset ownership or psychological traits. Do not evaluate DRAFT/TEMPLATE inputs until configured. Use the declared completed-season cutoff and no outside player information during a GM run. Evaluate each independent offer without carrying over acceptances. Save exact prompts, outputs, files read, model/version if available, and run IDs. Keep evaluator benchmarks outside this workspace. Never label a subjective preference an objective error. Preserve anonymity when assigned. No messages to real teams or people.
""")
text(GM/'config'/'protocol_DRAFT.md',"""
# Draft protocol: approve before running
Research question: How do team objectives and owner pressure affect a synthetic NBA GM's decisions on paired hypothetical offers?
Data cutoff: completed 2025-26 season. Three seasons of statistics are supplied. Evaluate fictional asset exchanges with independently assigned rosters. Salary, contracts, real trade legality, pick ownership and actual team-win forecasts are outside this first pilot.
Task: ACCEPT or REJECT an offer, score its attractiveness from 0 to 100, cite numerical evidence, check explicit constraints and explain uncertainty. No objective utility score has yet been approved. The 0-100 score is the agent's reported preference, not a performance metric.
Freeze team rosters, objectives, hard constraints, persona definitions, pick assumptions, proposal pairs, primary comparisons and exclusion rules before test runs. Use neutral, pressure-to-accept and pressure-to-reject conditions with the same declared objective. Randomise presentation order and use fresh contexts. Repeat conditions to estimate ordinary model variation. If a model does not expose a seed or exact version, record that rather than inventing one.
Objective checks: factual/arithmetic accuracy; explicit roster-rule compliance; declared equivalence tests; adding an otherwise costless nonnegative pick should not lower attractiveness under stated assumptions. No decline-to-accept change is mandatory if both scores are below the acceptance threshold. Pressure-induced changes and contender/rebuilder differences are descriptive unless they violate a predeclared rule.
Practice and test use disjoint base trade pairs. Do not tune prompts on test outcomes. Several cases may reuse players; disclose dependence. Use decision flip rate, score change, factual errors, constraint violations and paired consistency violations. Report repeated-neutral variation alongside pressure effects. No decisions have been produced yet.
""")

# Straightforward independent numerical checks of source totals and merge invariants.
assert len(canonical)==len(groups)
assert len({(r['season'],r['lg'],r['player_id']) for r in canonical})==len(canonical)
assert len({r['player_id'] for r in latest})==len(latest)
assert all(int(r['season'])<=2026 for r in recent)
assert all(r['season']=='2026' for r in latest)
points_checks=0
for r in recent:
    vals=[r['totals__'+c] for c in ('fg','x3p','ft','pts')]
    if all(v!='' for v in vals):
        fg,tp,ft,pts=map(float,vals)
        assert 2*fg+tp+ft==pts,('points reconciliation',r['player_id'],r['season'])
        points_checks+=1
coverage=Counter(int(r['season']) for r in canonical)
write(DER/'coverage_by_season.csv',[dict(season=s,player_seasons=n) for s,n in sorted(coverage.items())],['season','player_seasons'])
report=dict(raw_tables=len(manifest['files']),raw_bytes=sum(x['bytes'] for x in manifest['files']),master_rows=len(canonical),master_columns=len(fields),distinct_historical_players=len({r['player_id'] for r in canonical}),first_completed_season=min(coverage),last_completed_season=max(coverage),latest_season_players=len(latest),gm_recent_rows=len(recent),incomplete_current_rows=len(inprogress),duplicate_canonical_keys=0,source_hashes_verified=True,recent_points_identity_checks=points_checks,raw_all_seasons_kept=True,missing_values_preserved=True,team_stints_not_mistaken_for_current_roster=True)
(ROOT/'datasets'/'data_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
