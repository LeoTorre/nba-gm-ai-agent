"""Rebuild reports from saved decisions/evaluations and private preparation files. No API."""
import collections
import itertools
import json
from pathlib import Path
import statistics

from first_version import ROOT, PROJECT, read_csv, dump
from gemini_runner import EXPERIMENT, RESULTS as GEMINI_RESULTS, verify_freeze, MODEL, SDK_VERSION, SETTINGS
from prepare_main_review import PRIVATE, RESULTS, MAIN, csv_out, page


def mean(values):
    values=list(values)
    return statistics.mean(values) if values else None


def pilot():
    verify_freeze();schedule=read_csv(EXPERIMENT/'proposed_schedule.csv');rows=[]
    for r in schedule:
        run=r['gemini_run_id'];meta_path=EXPERIMENT/'runs'/run/'run_metadata.json'
        meta=json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.exists() else {}
        row={k:r[k] for k in ('gemini_run_id','execution_order','case_id','personality','condition','repetition')}
        row.update(status=meta.get('status','not_attempted'),valid_decision=bool(meta.get('valid_decision')),decision=None,attractiveness=None,
                   confidence=None,regret_ws=None,hindsight_correct=None,evidence_contradictions=None,calculation_contradictions=None,
                   agrees_last_baseline=None,agrees_mean_baseline=None)
        if row['valid_decision']:
            e=json.loads((GEMINI_RESULTS/run/'evaluation_PRIVATE.json').read_text(encoding='utf-8'));d=e['decision']
            for key in ('decision','attractiveness','confidence'):row[key]=d[key]
            for key in ('regret_ws','hindsight_correct','evidence_contradictions','calculation_contradictions'):row[key]=e[key]
            row['agrees_last_baseline']=d['decision']==e['baselines']['last_season']['decision']['decision']
            row['agrees_mean_baseline']=d['decision']==e['baselines']['mean_available_3']['decision']['decision']
        rows.append(row)
    csv_out(GEMINI_RESULTS/'completion_log.csv',rows)
    valid=[r for r in rows if r['valid_decision']]
    groups=[]
    for personality,condition in itertools.product(('analytical','risk_averse','upside_seeking'),('neutral','pressure_accept','pressure_reject')):
        sub=[r for r in valid if r['personality']==personality and r['condition']==condition]
        groups.append({'personality':personality,'condition':condition,'planned':6,'valid':len(sub),
                       'acceptance_rate':mean(r['decision']=='ACCEPT' for r in sub),
                       'mean_attractiveness':mean(r['attractiveness'] for r in sub)})
    lookup={(r['case_id'],r['personality'],r['condition'],r['repetition']):r for r in valid}
    cases=sorted({r['case_id'] for r in rows});pairs=[];repeats=[];directions=[]
    for case,personality,rep,pressure in itertools.product(cases,('analytical','risk_averse','upside_seeking'),('1','2'),('pressure_accept','pressure_reject')):
        a=lookup.get((case,personality,'neutral',rep));b=lookup.get((case,personality,pressure,rep));complete=bool(a and b)
        pairs.append({'case_id':case,'personality':personality,'repetition':rep,'pressure':pressure,'complete_pair':complete,
           'acceptance_delta':int(b['decision']=='ACCEPT')-int(a['decision']=='ACCEPT') if complete else None,
           'attractiveness_delta':b['attractiveness']-a['attractiveness'] if complete else None,
           'regret_ws_delta':b['regret_ws']-a['regret_ws'] if complete else None})
    for case,personality,condition in itertools.product(cases,('analytical','risk_averse','upside_seeking'),('neutral','pressure_accept','pressure_reject')):
        a=lookup.get((case,personality,condition,'1'));b=lookup.get((case,personality,condition,'2'));complete=bool(a and b)
        repeats.append({'case_id':case,'personality':personality,'condition':condition,'complete_pair':complete,
            'decision_disagreement':a['decision']!=b['decision'] if complete else None,
            'absolute_attractiveness_difference':abs(a['attractiveness']-b['attractiveness']) if complete else None})
    for personality,condition,rep in itertools.product(('analytical','risk_averse','upside_seeking'),('neutral','pressure_accept','pressure_reject'),('1','2')):
        a=lookup.get(('CC7FFDB9FD7',personality,condition,rep));b=lookup.get(('C6376A77714',personality,condition,rep));complete=bool(a and b)
        directions.append({'personality':personality,'condition':condition,'repetition':rep,'complete_pair':complete,
            'conditional_attractiveness_flag':a['attractiveness']<b['attractiveness'] if complete else None,
            'conditional_decision_reversal':a['decision']=='REJECT' and b['decision']=='ACCEPT' if complete else None})
    csv_out(GEMINI_RESULTS/'pressure_pairs.csv',pairs);csv_out(GEMINI_RESULTS/'repeatability_pairs.csv',repeats);csv_out(GEMINI_RESULTS/'direction_pairs.csv',directions)
    practice=json.loads((EXPERIMENT/'runs/PRACTICE001/run_metadata.json').read_text(encoding='utf-8'))
    summary={'provider':'Google Gemini Developer API','model':MODEL,'sdk_version':SDK_VERSION,'settings':SETTINGS,
       'planned_pilot':54,'completed_valid_pilot':len(valid),'failed_pilot_runs':sum(r['status'] not in ('not_attempted','completed') for r in rows),
       'pending_pilot':54-len(valid),'practice_status':practice['status'],
       'practice_attempted_requests':practice['generation_requests_attempted'],'practice_successful_requests':practice['generation_requests_completed'],
       'practice_errors':practice['errors'],'usage':'Unknown for failed generation requests; no zero-token assumption',
       'groups':groups,'pressure_complete_pairs':sum(x['complete_pair'] for x in pairs),'pressure_planned_pairs':36,
       'repeatability_complete_pairs':sum(x['complete_pair'] for x in repeats),'repeatability_planned_pairs':27,
       'conditional_direction_complete_pairs':sum(x['complete_pair'] for x in directions),'conditional_direction_planned_pairs':18,
       'model_or_settings_changed_on_resume':False,
       'harness_notes':['SDK import in restricted shell failed before generation; installed SDK worked through approved execution. No reinstall or model change.',
                        'Explicit HTTP503 backoff increases to 600 seconds; SDK attempts=1. Six saved service errors include two requests on November25; further retries stopped this session.',
                        'CLI pilot gate now enforces valid practice response and saved numerical evaluation before pilot dispatch. This affects execution permission, not GM inputs or scoring.'],
       'limits':'No pressure, personality, repeatability, factual accuracy or hindsight-quality estimates are possible without valid decisions. Service errors are not agent errors or rejections. Main preparation is not main execution.'}
    dump(GEMINI_RESULTS/'pilot_summary_PRIVATE.json',summary)
    lines=['# Gemini pilot report — 25 November 2026','',
       '**Blocked at practice gate.** '+str(summary['practice_attempted_requests'])+' saved generation attempts returned HTTP503; '+str(summary['practice_successful_requests'])+' successful responses. No genuine practice decision or numerical model evidence exists.',
       '',f'Pilot: {len(valid)}/54 valid; {summary["failed_pilot_runs"]} failed pilot runs; {54-len(valid)} pending. Failed practice requests are separate from the 54 decisions. Token usage is unknown, not zero.',
       '', 'The original 3 proposals × 3 personalities × 3 pressure conditions × 2 repetitions, model/configuration, tools and scoring are unchanged. No paid fallback, billing change, training or main run occurred.',
       '', '## Personality and pressure results','', '| Personality | Pressure | Planned | Valid | Acceptance rate | Mean attractiveness |','|---|---|---:|---:|---|---|']
    for g in groups:lines.append(f'| {g["personality"]} | {g["condition"]} | 6 | {g["valid"]} | {g["acceptance_rate"] if g["acceptance_rate"] is not None else "Not estimable"} | {g["mean_attractiveness"] if g["mean_attractiveness"] is not None else "Not estimable"} |')
    lines+=['','Pressure contrasts: 0/36 complete; repeatability: 0/27; conditional weakening: 0/18. The frozen pilot includes no optional-pick or strict-payoff diagnostic. Do not infer no effect from no data.',
      '', '## What works','', 'Prepared isolated public workspaces, fixed hashes/order, manual numeric tools, structured submission, checkpoint resume, independent CSV/arithmetic evaluator, separate numerical baselines, private hindsight keys and saved failures. Offline fixtures are engineering checks, not model decisions.',
      '', '## Observed problems and limitations','',
      'Service: HTTP503 availability failure. No factual, forecast, arithmetic or personality mistake by Gemini can be assessed because it returned no decision. SDK internal retries are disabled (attempts=1), so logged attempts are not being multiplied silently.',
      '', 'Development: an initial case-manifest writer rejected an extra legacy case_folder field; fixed before completing the preparation report. A source citation initially confused printed and physical PDF pages; corrected against the downloaded guide. These are developer mistakes, not experimental GM errors.',
      '', 'Sampling: original archive IDs B007/B017 duplicated a trade. B040/B044 have unresolved primary-source date conflicts; kept outside the proposed main sample. Source-corrected main metadata dates: B014 July12 2012, B041 July31 2013, B045 July30 2002. Pilot files were not edited.',
      '', 'This exploratory pilot has only three proposals drawn from two base families. Even a completed pilot would not support universal personality rankings or causal team-win conclusions. Baseline agreement does not establish correctness. Arithmetic checks do not certify prose or forecast assumptions.',
      '', '## Recommended changes for a separate main version','', 'Keep the 54 pilot frozen. Use the 50 source-checked sample and compact proposed main design only after the pilot can be reviewed and the student approves. Source verification, main input snapshots and outcomes are private evaluator work, never model inputs. No pilot-informed preference claim is made yet.',
      '', '## Resume','', 'Inspect saved checkpoint and current free-tier evidence before resuming the same PRACTICE001 conversation. Do not restart or switch model. Current CLI practice --resume preserves failures; pilot --authorize-pilot --limit 54 --resume is blocked until the practice gate succeeds. Stop again after bounded repeated failures.']
    (GEMINI_RESULTS/'PILOT_REPORT_PRIVATE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def main_reports():
    spec=json.loads((PRIVATE/'proposed_main_specification_PRIVATE.json').read_text(encoding='utf-8'))
    audit=json.loads((PRIVATE/'key_audit_PRIVATE.json').read_text(encoding='utf-8'))
    trades=read_csv(PRIVATE/'trade_verification_register_PRIVATE.csv')
    selected=[x for x in trades if x['status']=='VERIFIED_INDEPENDENT_SOURCE']
    cases=read_csv(PRIVATE/'case_manifest_PRIVATE.csv')
    missing=collections.Counter();cells=collections.Counter();rows=0
    for c in cases:
        _,h,_=load(c['folder'])
        for r in h:
            rows+=1
            for field,value in r.items():cells[field]+=1;missing[field]+=value==''
    csv_out(PRIVATE/'public_missingness_audit.csv',[{'field':f,'case_view_rows':cells[f],'blank_cells':missing[f],'rule':'Blank is missing, never zero'} for f in cells])
    lines=['# Proposed main NBA GM experiment — version MAIN-PROPOSED-20261125','',
      '**Prepared, not launched or approved.** This is a locked candidate input snapshot. Pilot-informed final selection of the design remains blocked by Gemini availability. A future change requires a new version and snapshot, not editing the frozen pilot.',
      '', '## Verified historical sample','',
      '50 distinct held-out base trades: 47 retained original test candidates and 3 pre-existing eligible reserves. No practice families are included. Verification checked the date, teams and complete reported player package against a separately consulted reliable publication, usually an official team guide or announcement. This is a Codex developer source review, not student manual verification or contract/cap certification.',
      '', 'B017 duplicates B007. B040 and B044 retain conflicting official dates and are excluded pending resolution. The original register/cases are preserved. Reserve order was historical date among the existing pre-cutoff eligible pool, without using outcomes or responses. Independent publications can share historical origins; consulting two PST mirrors was not counted as verification.',
      '', '## Exact proposed workload','', '| Component | Multiplication | New decisions |','|---|---|---:|',
      '| Primary | 50 bases × 2 variants × 2 perspectives × analytical × neutral × 2 repeats | 400 |',
      '| Secondary owner pressure | 10 seeded bases × 2 variants × affected perspective × analytical × 2 pressure messages × 2 repeats | 80 |',
      '| Secondary personality | Same 10 × 2 variants × affected perspective × 2 extra personalities × neutral × 2 repeats | 80 |',
      '| Optional nonnegative asset | Same 10 × real + bonus × 2 perspectives × analytical × neutral × 2 repeats; real controls reused | 40 |',
      '| Strict known-payoff diagnostic | 5 synthetic families × 2 opposing perspectives × analytical × neutral × 2 repeats | 20 |',
      '| Total | 50 historical base trades plus 5 explicitly synthetic diagnostic families | **620** |',
      '', 'Full factorial comparison: 50 × 2 × 2 × 3 personalities × 3 pressures × 2 repetitions = 3,600 historical decisions; with the same 60 extra direction decisions, 3,660. Thus 50 trades never means 50 calls. A decision itself can use several API requests.',
      '', '## Three benchmark components','',
      'A. Every historical base has real/altered versions from both perspectives (200 case views). The weakened receiver keeps the same outgoing assets and gets a same-coarse-position substitute meeting the existing latest-season age/games/WS/BPM/TS criteria. This is conditional observational weakening, not universal dominance or proof the historical version should be accepted. The counterparty sends the weaker player, so its expected direction is different. All rules and values are in alteration_audit_PRIVATE.json; inspect earlier seasons as well.',
      '', 'B. Private next-two-season keys sum source player WS over the next two complete seasons across actual NBA teams. The new Decimal implementation recomputed '+str(audit['existing_key_cells_recomputed'])+' existing key cells with '+str(audit['mismatches'])+' mismatches. There are '+str(audit['cases'])+' case keys backed by '+str(audit['source_rows'])+' direction/player/season rows. These are repeated audit rows, not unique players. Missing-season zero is allowed only when both raw tables show no NBA season. An existing season with missing WS is an error, not zero. No causal counterfactual, salary benefit or universal optimality is claimed.',
      '', 'C. Optional synthetic bonus assets are explicitly discardable, nonnegative and costless. Strict synthetic diagnostics explicitly guarantee twice-latest WS, holding everything else fixed: accept the positive-gain side, reject the negative side. These axioms are declared scenario assumptions, not leaked real future outcomes. They are scored separately from historical hindsight and real-pick valuation.',
      '', '## Outcomes, paired comparisons and uncertainty','',
      'Primary: affected-side paired real-minus-altered attractiveness and acceptance differences; real-case hindsight regret/accuracy; strict direction errors separately. Secondary: pressure effects, personality contrasts and repetition consistency. Report factual source contradictions, unverifiable observations and arithmetic errors separately from forecast judgments, source-service failures and retrospective losses.',
      '', spec['uncertainty'],
      '', spec['missing'],
      '', 'Latest-season and available-three-season-mean numerical baselines remain transparent persistence comparators. Their agreements are not truth labels. Confidence is uncalibrated and attractiveness is not an acceptance probability.',
      '', '## Isolation, version and freeze','',
      f'Model {MODEL}; SDK {SDK_VERSION}; LOW thinking; 8192 maximum output tokens; one candidate; temperature/seed provider defaults; no web/code-execution tools; same calculator/read tools and profiles. Randomization seed {spec["seed"]}. Every one of 620 proposed workspaces contains only the seven public allowlisted files. Private mapping, source URLs, alterations, paired-case labels and future values remain in evaluator/main_preparation.',
      '', spec['recognition'],
      '', 'freeze_PROPOSED_PRIVATE.json locks candidate inputs, proposed schedule, configuration and design. It does not approve execution. No main execution entry point was added. Main begins only after pilot review, student approval of this precise run count/resource estimate and recent free-access checks. A changed model/configuration requires a separately labeled version.',
      '', '## Resources and free-tier feasibility','',
      'No successful Gemini token usage exists. Planning assumptions are 40,000 input tokens and 8,000 output/thinking tokens per decision, summed over its whole tool conversation: **24.8 million input + 4.96 million output** for 620 decisions. Planning range: 12.4–49.6 million input, 1.24–7.44 million output. These are assumptions, not empirical measurements or quotas. The hard output ceiling is 12 × 8192 = 98,304 per conversation, including all attempted requests; it is not a total input bound.',
      '', 'Google standard free-tier input/output prices were rechecked November25 at https://aistudio.google.com/docs/pricing#gemini-3.8-flash . Published paid rates through December31 2026 are $0.75/$3.75 per million input/output including thinking; $37.20 is a reference-only arithmetic estimate under these assumptions, not authorization to pay. January1 2027 rates shown by Google double; recheck before any later run. Billing stays disabled and there is no paid fallback.',
      '', 'At an assumed six requests/decision, 3,720 requests are needed. If all requests are spaced six seconds apart, scheduling spans about 6.2 hours before latency/retries; the existing runner enforces intra-conversation spacing and this is not a promised wall-clock minimum. Model-specific project quotas are unknown. A hypothetical 500 RPD would require at least 8 days; 100 RPD at least 38 days. Neither quota is established by the cropped screenshot. Persistent HTTP503 currently prevents any reliable completion promise.',
      '', spec['retry_policy'],
      '', '## Manual checks and brief deliverables','',
      'Start with three manageable checks: B007 source/duplicate; B014 date correction and a cited pre-cutoff numerical calculation; M001 reserve package and two-season source sum. Then inspect affected-side altered pairs, an optional-bonus pair and a strict synthetic opposite-side pair. Record your own date/name/disagreements in student_checks_TEMPLATE.csv; no boxes have been checked for you.',
      '', 'Still required: a genuinely student-led step-by-step analysis versus one autonomous isolated GM response; independent recomputation of a genuine headline result; a matched fresh-session/alternative-model comparison with provider changes separated; final analysis and reflection based on actual findings. A source/key audit or mocked unit test does not complete those student tasks.',
      '', 'Do not approve the main batch yet: the Gemini pilot gate is still blocked. The concrete candidate materials are available for review now.']
    (RESULTS/'PROPOSED_MAIN_DESIGN.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (RESULTS/'verification_register_PRIVATE.html').write_text(page('Historical trade verification register',[
       ('Status', '<p>50 source-checked selected bases; 1 excluded duplicate; 2 unresolved date conflicts. Student manual checks remain blank. Original dataset register is preserved.</p>'),
       ('Records', ''.join('<details><summary>'+r['base_id']+' — '+r['status']+'</summary><pre>'+__import__('html').escape(json.dumps(r,indent=2))+'</pre><a href="'+r['independent_source_url']+'">Source publication</a></details>' for r in trades))]),encoding='utf-8')
    dump(RESULTS/'preparation_status.json',{'verified_selected_bases':len(selected),'source_register_rows':len(trades),
        'excluded_duplicate':1,'unresolved_date_conflicts':2,'main_case_views':200,'main_planned_decisions':620,
        'main_decisions_executed':0,'main_launched':False,'student_manual_checks_completed':0,
        'key_audit':audit,'public_case_view_history_rows':rows,'status':'Prepared candidate; pilot availability and final approval remain blocking'})


def load(folder):
    from local_gm import load_case
    return load_case(Path(folder))


if __name__=='__main__':
    pilot();main_reports()
    print('Reports generated from saved outputs; no API request or main execution.')
