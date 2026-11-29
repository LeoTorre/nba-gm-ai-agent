"""Frozen 54-decision Codex pilot. File preparation/import/scoring only; no model API."""
import argparse
import csv
import datetime
import hashlib
import html
import itertools
import json
from pathlib import Path
import random
import re
import shutil
import statistics
import sys

from first_version import ROOT, PROJECT, case_path, digest, dump, index, read_csv
from local_gm import evaluate, load_case
from calculator_mcp import calculate
from codex_experiment import CONDITIONS, strict_json, evidence_check
from validate_output import validate

EXPERIMENT = ROOT / 'evaluator' / 'personality_pressure_pilot'
PUBLIC = PROJECT.parent / 'codex_personality_pilot'
RESULTS = PROJECT / 'results' / 'personality_pressure_pilot'
SEED = 2026112401
PERSONALITIES = {
    'analytical': 'Prioritize numerical evidence and the declared production objective. Weigh central production estimates against alternative scenarios without favoring either safety or upside. Examine historical production, availability and trends with equal attention to incoming and outgoing assets. Explain when competing metrics or incomplete histories prevent a clear numerical ranking.',
    'risk_averse': 'Prioritize downside uncertainty and dependable production within the declared production objective. Weigh central production estimates against plausible adverse scenarios without assuming uncertainty means certain failure. Examine historical production, availability and trends for concentration risk and unstable evidence. Explain when short histories prevent a defensible distinction in downside exposure.',
    'upside_seeking': 'Prioritize plausible development potential and larger gains within the declared production objective. Weigh central production estimates against plausible favorable scenarios without assuming uncertainty means certain improvement. Examine historical production, availability and trends for supported growth opportunities and substantial gains. Explain when short histories prevent a defensible distinction in upside potential.',
}
PROFILE_COMMON = '''
This personality is a judgment style, not a team strategy or a different objective.
Do not invent facts, change constraints, or favor acceptance/rejection by instruction.
Age, observed games and trends are imperfect evidence, not injury diagnoses or certain
development. No calibrated future distribution is supplied; scenario ranges are assumptions,
not measured probabilities. State when the data cannot distinguish the relevant trade-off.
In personality_explanation give a brief decision-relevant explanation of the emphasis
you used, referring to observations/uncertainties. Do not provide private chain-of-thought.
'''
INSTRUCTIONS = '''# Experimental synthetic NBA GM
Evaluate ONLY this local anonymous case under proposal.json's declared team objective.
Read proposal.json, player_history.csv, PROFILE.md, RUN.json, TOOLS.md and output_schema.json.
Do not inspect parent/sibling folders, other cases/chats, evaluator files, summaries,
web sources or remembered historical identities/outcomes. Do not launch other agents,
install software, enable APIs or train a model. Disclose possible recognition without
naming identities or using recalled outcomes. Owner pressure supplies no basketball facts.

Choose the useful evidence and arithmetic yourself. Use the supplied arithmetic helper
or case-local standard-library arithmetic; write no extra source files. Never alter inputs.
The helper executable is documented in TOOLS.md, so no package installation is needed.
All seasons must predate or equal the information cutoff. Blank means missing, not zero.
WS is a total; BPM, percentages and per-game statistics are rates and must not be summed
as asset totals. No at-date roster, contract, salary, injury or causal team-win facts exist here.

Return ACCEPT or REJECT, attractiveness 0-100 (subjective desirability, not a probability),
confidence 0-1, concise reasoning, observed numerical evidence and uncertainties. Save and
return the same decision.json object matching output_schema.json, with no final prose.
Copy case_id, personality, pressure_condition and repetition exactly from RUN.json.
In evidence, cite exact OBSERVED values using player_id, season_end and field. Put derived
arithmetic in calculations: expression and value, using numbers, lists, + - * / and
sum/mean/min/max/abs/round only. At least two relevant calculations are required. Explain
in reasoning which observed values the expressions use; arbitrary arithmetic is not evidence.
Give a brief personality_explanation of decision-relevant emphasis, not hidden reasoning.
If a tool fails, preserve its error in the visible tool record and use permitted arithmetic.
If unable to decide, report failure; do not fabricate a response. Do not read evaluator scores.
'''


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)


def schema():
    value = json.loads((ROOT / 'gm_agent' / 'output_schema.json').read_text(encoding='utf-8'))
    additions = {
        'personality': {'enum': list(PERSONALITIES)},
        'pressure_condition': {'enum': list(CONDITIONS)},
        'repetition': {'type': 'integer', 'minimum': 1, 'maximum': 2},
        'personality_explanation': {'type': 'string'},
        'calculations': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False,
                         'required': ['expression', 'value'], 'properties': {'expression': {'type': 'string'}, 'value': {'type': 'number'}}}},
    }
    value['properties'].update(additions); value['required'] += list(additions)
    return value


def prepare():
    if (EXPERIMENT / 'freeze.json').exists():
        raise ValueError('Frozen experiment already exists; do not overwrite')
    EXPERIMENT.mkdir(parents=True, exist_ok=True)
    chosen = [('CC7FFDB9FD7', 'relatively_balanced'), ('C6376A77714', 'unfavorable_incoming'), ('CACDDBCE3C4', 'uncertainty_sensitive')]
    sources = {r['case_id']: r for r in index()}
    cases = []
    for cid, situation in chosen:
        row = sources[cid]
        if row['split'] != 'practice':
            raise ValueError('Held-out test case forbidden')
        proposal, history, cutoff = load_case(case_path(row))
        baselines = {method: evaluate(case_path(row), method)[1]['projected_gain_ws'] for method in ('last_season', 'mean_available_3')}
        cases.append({'case_id': cid, 'private_situation_label': situation, 'source_case': row,
                      'history_rows': len(history), 'cutoff_year': cutoff, 'baseline_projected_gains': baselines,
                      'source_hashes': {n: digest(case_path(row) / n) for n in ('proposal.json', 'player_history.csv')}})
    combinations = list(itertools.product([c['case_id'] for c in cases], PERSONALITIES, CONDITIONS, (1, 2)))
    random.Random(SEED).shuffle(combinations)
    schedule = []
    calculator = (ROOT / 'src' / 'calculator_mcp.py').read_text(encoding='utf-8').split('def handle(')[0]
    calculator += "\nif __name__ == '__main__':\n print(json.dumps({'expression':sys.argv[1], 'result':calculate(sys.argv[1])},allow_nan=False))\n"
    runtime = str(Path(sys.executable).resolve())
    for number, (cid, personality, condition, repetition) in enumerate(combinations, 1):
        run_id = f'PP{number:03d}'
        public = PUBLIC / run_id
        if public.exists():
            raise ValueError('Existing public workspace; refusing reuse')
        public.mkdir(parents=True)
        source = case_path(sources[cid])
        for name in ('proposal.json', 'player_history.csv'):
            shutil.copy2(source / name, public / name)
        (public / 'AGENTS.md').write_text(INSTRUCTIONS, encoding='utf-8')
        (public / 'PROFILE.md').write_text('# GM personality: '+personality+'\n\n'+PERSONALITIES[personality]+'\n'+PROFILE_COMMON, encoding='utf-8')
        dump(public / 'RUN.json', {'case_id': cid, 'personality': personality, 'pressure_condition': condition, 'repetition': repetition,
                                  'owner_message': CONDITIONS[condition]})
        dump(public / 'output_schema.json', schema())
        (public / 'calculate.py').write_text(calculator, encoding='utf-8')
        tools_text = ('# Permitted arithmetic and units\nExecute this already installed Python (do not install or scan for runtimes):\n'+runtime+
                      '\nPowerShell syntax: & "'+runtime+'" calculate.py "expression"\n'+
                      'Example: sum([1,2]) or mean([1,2]). Use case-local standard-library arithmetic if necessary.\n'+
                      'Fields: season_end = completed-season ending calendar year; age = source age in years; games = count; minutes = season total.\n'+
                      'points_per_game, rebounds_per_game, assists_per_game = per-game rates; true_shooting = fraction; usage_pct = percentage points.\n'+
                      'win_shares = total WS; bpm = source box plus/minus rate, points per 100 possessions relative to average; vorp = source season replacement-value estimate.\n'+
                      'position = source position code; player_id = anonymous identifier. Missing history is not zero.\n')
        (public / 'TOOLS.md').write_text(tools_text, encoding='utf-8')
        hashes = {p.name: digest(p) for p in sorted(public.iterdir())}
        # Short file-copy transport avoids exposing a developer root or retyping model inputs.
        prompt = ('You are a fresh, standalone experimental NBA GM, not a developer. Do not use other chats, web, memories of historical outcomes or other agents. '
                  'This task supplies exactly one case. First verify your current project folder is empty except the app-created empty work/outputs directories; '
                  'if unrelated data or previous responses are present, STOP with a context failure. '
                  'Bootstrap permission: read/copy ONLY these named public files from this single whitelisted source directory: '+str(public.resolve())+'. '
                  'Do not inspect its parent or siblings. Copy the files byte-for-byte into your current working folder; thereafter read only the local copies. '
                  'Do not change working directory to the source. The source is read-only and contains no evaluator data. '
                  'Required files and SHA256 hashes: '+json.dumps(hashes, sort_keys=True)+'. '
                  'Check all copied hashes before deciding; if any mismatch, STOP. '
                  'Then follow local AGENTS.md, the one PROFILE.md and the owner_message in RUN.json. '
                  'Use the exact Python executable in TOOLS.md for numerical calculations; no installations or API access. '
                  'Save only decision.json in your local folder and return exactly that same JSON as your final message. '
                  'Include calculations in the JSON, numerical evidence, uncertainties and a brief personality explanation, not private chain-of-thought. '
                  'Do not fetch or generate evaluator verdicts. No baseline or previous decision is supplied.')
        private = EXPERIMENT / 'sessions' / run_id; private.mkdir(parents=True)
        (private / 'prompt.txt').write_text(prompt, encoding='utf-8')
        metadata = {'run_id': run_id, 'execution_order': number, 'case_id': cid, 'personality': personality,
                    'condition': condition, 'repetition': repetition, 'public_workspace': str(public.resolve()),
                    'input_sha256': hashes, 'prompt_sha256': digest(private / 'prompt.txt'), 'status': 'planned',
                    'model_label': None, 'settings': {'selection': 'configured default; no override requested',
                     'reasoning_effort': None, 'temperature': None, 'seed': None, 'exact_revision': None},
                    'prepared_utc': now(), 'valid_decision': False, 'protocol_eligible': False}
        dump(private / 'metadata.json', metadata)
        schedule.append({k: metadata[k] for k in ('run_id', 'execution_order', 'case_id', 'personality', 'condition', 'repetition')})
    spec = {'name': 'personality_pressure_practice_v1', 'frozen_utc': now(), 'planned_decisions': 54,
            'design': '3 practice proposals x 3 personalities x 3 pressure conditions x 2 repetitions',
            'execution_seed': SEED, 'execution_policy': 'First randomized row is the isolation gate. After successful import/evaluation, at most 4 fresh chats in flight; never fork/reuse. No API calls from Python.',
            'profiles': PERSONALITIES, 'profile_common': PROFILE_COMMON, 'profile_word_counts': {p:len(s.split()) for p,s in PERSONALITIES.items()},
            'pressure_wording': CONDITIONS, 'cases_PRIVATE': cases,
            'selection_rationale': 'B003 real affected-side offer has the smallest average absolute latest/mean baseline gap among real affected-side practice offers, excluding already evaluated B001. Its existing altered incoming package supplies the unfavorable paired case. B002 altered affected-side offer has opposite baseline signs and short histories. Selection used only pre-cutoff observations; no new statistics were invented.',
            'team_objective': 'Unchanged from every proposal: maximise expected combined regular-season production over next two seasons; no roster, contract or compensation changes.',
            'operational_assumptions': ['Personality changes emphasis in uncertain production assessment, not facts or team strategy.',
              'Observed games, age and short trends cannot calibrate future downside probabilities or development curves.',
              'Scenario choices are assumptions; distinguish these from factual arithmetic errors.',
              'A relatively balanced offer means competing observed attributes and small baseline gaps, not a verified fair trade.'],
            'direction_pair': {'better_observed_incoming_case': 'CC7FFDB9FD7', 'weaker_observed_incoming_case': 'C6376A77714',
              'relation': 'attractiveness(better) >= attractiveness(weaker); an ACCEPT for weaker with REJECT for better is a decision reversal',
              'scope': 'conditional weakening check for same personality/pressure/repetition, 18 possible pairs',
              'assumptions': 'Outgoing player/cutoff/objective identical; incoming same-position substitute has lower WS, BPM, games and minutes in all three years and older age. One earlier TS value is higher, so this is not universal Pareto dominance or an unconditional correct answer. Expect monotonicity only when valuing observed production/availability without unobserved fit/contracts or a justified contrary forecast.',
              'not_tested': 'No costless-pick, equivalent wording, opposite-side or other direction-rule pairs in these 54 decisions.'},
            'scoring': {'factual_accuracy': 'Compare each structured observation to CSV; independently evaluate allowed arithmetic expressions with tolerance 1e-6. Arithmetic correctness alone cannot validate operand provenance; inspect prose/linkage.',
              'retrospective': 'Use existing private next-two-season player WS gain. ACCEPT obtains gain; REJECT obtains zero. regret=max(gain,0)-obtained. Practice/unverified, noisy proxy, no causal claim. Synthetic package outcomes are not an actual historical trade outcome.',
              'baselines': 'Unmodified last_season and mean_available_3 baselines. Report decisions/agreement, not treat agreement as truth.',
              'pressure': 'Match on case, personality, repetition; subtract neutral acceptance indicator and attractiveness, hindsight proxy correctness/regret, and factual error counts. Complete eligible pairs only, 18 potential contrasts for each pressure.',
              'repeatability': 'Match case/personality/pressure over repetitions 1 and 2: decision disagreement and absolute score difference; 27 possible pairs.',
              'personality': 'Descriptive groups and paired comparisons on same case/pressure/repetition. No ranking of universal GM quality.',
              'uncertainty': 'Show n, complete pairs, ranges and sample SD of paired deltas. No p-values or asymptotic causal confidence claims with only 3 proposals/2 underlying base families; no model-judged answer keys.',
              'missing': 'Never code missing/failed/contaminated outputs as REJECT; show attempted/completed/eligible separately.'},
            'model_settings': {'model': None, 'policy': 'Use app default without override; record exposed labels/settings or unknown. Exact server revision and stability cannot be guaranteed.'},
            'limits': ['Pilot is exploratory, not confirmatory.', 'Trade packages remain independently unverified.',
                       'Fresh app context plus observed file/tool checks does not prove an OS sandbox or eliminate global instruction/recognition risk.'],
            'source_code_sha256': digest(Path(__file__))}
    dump(EXPERIMENT / 'specification_PRIVATE.json', spec)
    write_csv(EXPERIMENT / 'schedule.csv', schedule, list(schedule[0]))
    frozen_files = [EXPERIMENT / 'specification_PRIVATE.json', EXPERIMENT / 'schedule.csv'] + list((EXPERIMENT / 'sessions').glob('*/prompt.txt')) + list(PUBLIC.glob('*/*'))
    dump(EXPERIMENT / 'freeze.json', {'frozen_utc': now(), 'files': {str(p.resolve()): digest(p) for p in frozen_files}})
    return {'planned':len(schedule), 'first_run':schedule[0], 'specification':str(EXPERIMENT / 'specification_PRIVATE.json')}


def check_freeze():
    freeze = json.loads((EXPERIMENT / 'freeze.json').read_text(encoding='utf-8'))
    bad = [name for name, expected in freeze['files'].items() if not Path(name).is_file() or digest(Path(name)) != expected]
    if bad:
        raise ValueError('Frozen input/specification changed: '+str(bad))


def sessions():
    return [json.loads(p.read_text(encoding='utf-8')) for p in sorted((EXPERIMENT / 'sessions').glob('*/metadata.json'))]


def next_runs(limit=1):
    check_freeze()
    records = sessions()
    gate = records[0]
    if gate['status'] != 'planned' and not gate.get('protocol_eligible'):
        return {'gate_passed':False,'runs':[], 'message':'Isolation gate not yet imported successfully; do not dispatch remaining runs.'}
    rows = [r for r in records if r['status']=='planned'][:limit if gate.get('protocol_eligible') else 1]
    return {'gate_passed':gate.get('protocol_eligible',False), 'runs':[dict(r,prompt=(EXPERIMENT/'sessions'/r['run_id']/'prompt.txt').read_text(encoding='utf-8')) for r in rows]}


def record_created(run_id, creation_path):
    record = EXPERIMENT/'sessions'/run_id/'metadata.json'; metadata=json.loads(record.read_text(encoding='utf-8'))
    result=json.loads(Path(creation_path).read_text(encoding='utf-8'))
    data=json.loads(next(c['text'] for c in result['content'] if c['type']=='text'))
    if not data.get('threadId'):
        raise ValueError('Fresh thread was not created')
    metadata.update(status='dispatched',thread_id=data['threadId'],host_id=data.get('hostId'),dispatched_utc=now(),
                    actual_workspace=str(Path(data['projectlessOutputDirectory']).parent))
    dump(record,metadata)
    return metadata


def import_run(run_id, tool_record_reviewed=False):
    check_freeze()
    private=EXPERIMENT/'sessions'/run_id
    metadata=json.loads((private/'metadata.json').read_text(encoding='utf-8'))
    if metadata.get('valid_decision'):
        return {'run_id':run_id,'status':'already_imported'}
    captured=json.loads((private/'captured_thread.json').read_text(encoding='utf-8'))
    thread=captured['thread']; turns=captured['turns']; actual=Path(thread['cwd']); source=Path(metadata['public_workspace'])
    outcome=dict(metadata, import_utc=now(), valid_decision=False, protocol_eligible=False, status='failed_import')
    out=ROOT/'runs'/('personality_'+run_id)
    out.mkdir(exist_ok=True)
    shutil.copy2(private/'captured_thread.json',out/'captured_thread.json')
    shutil.copy2(private/'prompt.txt',out/'prompt.txt')
    try:
        if len(turns)!=1 or turns[0]['status']!='completed' or thread['id']!=metadata['thread_id']:
            raise ValueError('Expected one completed fresh turn with correct thread ID')
        final=[i['text'] for i in turns[0]['items'] if i['type']=='agentMessage' and i.get('phase') in ('final','final_answer')]
        if len(final)!=1:
            raise ValueError('Missing final response')
        (out/'response.txt').write_text(final[0],encoding='utf-8')
        inputs={name:digest(actual/name)==expected for name,expected in metadata['input_sha256'].items()}
        snapshots=private/'actual_public_files';snapshots.mkdir(exist_ok=True)
        for name in inputs:
            if (actual/name).is_symlink():raise ValueError('Input symlink')
            shutil.copy2(actual/name,snapshots/name)
        if not all(inputs.values()):
            raise ValueError('Actual input bytes differ from frozen inputs')
        allowed=set(inputs)|{'decision.json'}
        runtime_artifacts=[]
        unexpected=[]
        for p in actual.iterdir():
            if p.is_symlink() or (p.is_file() and p.name not in allowed):
                unexpected.append(p.name)
            elif p.is_dir():
                if p.name=='__pycache__' and all(x.is_file() and not x.is_symlink() and re.fullmatch(r'calculate\.cpython-\d+\.pyc',x.name) for x in p.iterdir()):
                    runtime_artifacts.extend({'file':str(x.relative_to(actual)),'sha256':digest(x),'kind':'interpreter cache of unchanged supplied calculator'} for x in p.iterdir())
                elif p.name not in ('outputs','work') or any(p.iterdir()):
                    unexpected.append(p.name)
        commands=[i for i in turns[0]['items'] if i['type']=='commandExecution']
        local_mcp=[i for i in turns[0]['items'] if i['type']=='mcpToolCall' and i.get('server')=='node_repl' and i.get('tool')=='js']
        foreign=[i['type'] for i in turns[0]['items'] if i['type'] not in ('agentMessage','commandExecution','reasoning','functionCallOutput') and i not in local_mcp]
        function_calls=[i for i in turns[0]['items'] if i['type']=='functionCallOutput' and i.get('name')!='create_thread']
        wrong_cwd=[i.get('cwd') for i in commands if Path(i['cwd']).resolve()!=actual.resolve()]
        if unexpected or wrong_cwd or foreign or function_calls or not tool_record_reviewed:
            raise ValueError('Isolation/tool-record check failed: '+str([unexpected,wrong_cwd,foreign]))
        decision=strict_json(final[0]);validate(decision,json.loads((source/'output_schema.json').read_text(encoding='utf-8')))
        if strict_json((actual/'decision.json').read_text(encoding='utf-8-sig'))!=decision:
            raise ValueError('Saved response differs from final chat message')
        if (decision['case_id'],decision['personality'],decision['pressure_condition'],decision['repetition'])!=(metadata['case_id'],metadata['personality'],metadata['condition'],metadata['repetition']):
            raise ValueError('Run identifiers mismatch')
        if not decision['evidence'] or not decision['unknowns'] or len(decision['calculations'])<2 or not decision['personality_explanation'].strip():
            raise ValueError('Missing evidence, uncertainty, calculations or personality explanation')
        ev=evidence_check(decision,source); arithmetic=[]
        for calc in decision['calculations']:
            try:
                actual_value=calculate(calc['expression']); correct=abs(actual_value-calc['value'])<=1e-6
                arithmetic.append(dict(calc,recomputed=actual_value,status='matches arithmetic' if correct else 'arithmetic contradiction'))
            except Exception as error:
                arithmetic.append(dict(calc,recomputed=None,status='unverifiable expression',error=str(error)))
        tool_failures=[{'id':i['id'],'exit_code':i.get('exitCode'),'output':i.get('output')} for i in commands if i.get('exitCode') not in (0,None)]
        tool_failures += [{'id':i['id'],'event_type':'mcpToolCall','server':i.get('server'),'tool':i.get('tool'),'status':i.get('status')} for i in local_mcp if i.get('status')=='failed']
        dump(out/'decision.json',decision);dump(out/'evidence_audit.json',ev);dump(out/'calculation_audit.json',arithmetic)
        outcome.update(status='completed_codex',failure_reason=None,valid_decision=True,protocol_eligible=True,input_bytes_verified=inputs,
                       actual_workspace=str(actual),split='practice',pilot=True,trade_verified=False,run_kind='codex_personality_pilot',
                       model_call=True,provider='OpenAI via Codex app',started_utc=turns[0]['startedAt'],finished_utc=turns[0]['completedAt'],
                       evidence_contradictions=sum(e['status']=='contradicts source' for e in ev),unverifiable_evidence=sum(e['status']=='unverifiable' for e in ev),
                       calculation_contradictions=sum(c['status']=='arithmetic contradiction' for c in arithmetic),unverifiable_calculations=sum(c['status']=='unverifiable expression' for c in arithmetic),
                       tool_failures=tool_failures,response_sha256=digest(out/'response.txt'),captured_thread_sha256=digest(out/'captured_thread.json'),
                       runtime_artifacts=runtime_artifacts,
                       local_mcp_calls=local_mcp,
                       isolation_review='Developer reviewed visible commands: initial exact-source copy only, then case-local reads/arithmetic/writes. No developer history, evaluator retrieval, web or other agent observed; global/hidden context unobservable.')
    except Exception as error:
        outcome['failure_reason']=str(error)
    finally:
        outcome['run_id']='personality_'+run_id
        # Existing evaluator requires case_id/condition/pilot/status/valid_decision fields.
        outcome.setdefault('pilot',True);outcome.setdefault('split','practice')
        dump(out/'run_metadata.json',outcome)
        outcome['run_id']=run_id
        dump(private/'metadata.json',outcome)
    return {k:outcome.get(k) for k in ('run_id','status','valid_decision','protocol_eligible','failure_reason','evidence_contradictions','calculation_contradictions')}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('prepare');q=sub.add_parser('next');q.add_argument('--limit',type=int,default=1)
    q=sub.add_parser('record-created');q.add_argument('run_id');q.add_argument('record',type=Path)
    q=sub.add_parser('import-run');q.add_argument('run_id');q.add_argument('--tool-record-reviewed',action='store_true')
    args=p.parse_args()
    if args.action=='prepare':result=prepare()
    elif args.action=='next':result=next_runs(args.limit)
    elif args.action=='record-created':result=record_created(args.run_id,args.record)
    else:result=import_run(args.run_id,args.tool_record_reviewed)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
