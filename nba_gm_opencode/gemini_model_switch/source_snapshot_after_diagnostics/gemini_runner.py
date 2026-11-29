"""Prepare/run exactly one Gemini practice conversation; pilot requires explicit CLI authorization.

Preserves the Codex experiment. No credentials are written to files or model inputs.
"""
import argparse
import csv
import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import shutil

from first_version import ROOT, PROJECT, read_csv, digest, dump
from personality_pilot import EXPERIMENT as CODEX_EXPERIMENT, PUBLIC as CODEX_PUBLIC, check_freeze
from local_gm import load_case, evaluate
from calculator_mcp import calculate
from codex_experiment import evidence_check
from gemini_agent import MODEL, SDK_VERSION, SETTINGS, get_key, check_billing, make_client, run_conversation, usage_summary, utc, save

EXPERIMENT = ROOT / 'gemini_experiment'
RESULTS = PROJECT / 'results' / 'gemini_experiment'
FILES = ('AGENTS.md', 'PROFILE.md', 'RUN.json', 'TOOLS.md', 'proposal.json', 'player_history.csv', 'output_schema.json')
SYSTEM = '''You are the experimental synthetic NBA GM, not the project developer.
Use only this one case's read_case/get_player_history tools and numerical calculator.
No web, outside files, other cases, remembered identities/outcomes or evaluator keys are
available. Do not infer real identities or use recalled outcomes. Keep the declared team
production objective separate from personality and owner preference. Owner pressure
adds no basketball facts or constraints. Blank is missing, not zero; rates are not totals.
Do not invent salaries, injuries, roster facts or causal team wins. Read the proposal,
retrieve relevant incoming and outgoing player histories, and use calculate at least twice.
Then commit ONE decision via submit_decision. Cite exact observed numerical values and
state uncertainties. Explain the personality's decision-relevant emphasis briefly; do not
give private chain-of-thought. Forecast scenarios are assumptions, not observed future facts.
You choose the evidence and forecasts; numerical baselines and answer keys are withheld.
'''


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)


def fix_schema(value):
    if isinstance(value, dict):
        if 'enum' in value and 'type' not in value:
            value['type'] = 'string'
        for item in value.values():
            fix_schema(item)
    elif isinstance(value, list):
        for item in value:
            fix_schema(item)


def prepare():
    check_freeze()
    if (EXPERIMENT / 'configuration.json').exists():
        verify_freeze()
        return {'status': 'already_prepared', 'pilot_launched': False}
    EXPERIMENT.mkdir(parents=True, exist_ok=True)
    schedule = read_csv(CODEX_EXPERIMENT / 'schedule.csv')
    sources = [dict(row, gemini_run_id=f'G{number:03d}') for number, row in enumerate(schedule, 1)]
    practice_source = next(r for r in sources if r['case_id'] == 'CC7FFDB9FD7' and r['personality'] == 'analytical' and
                           r['condition'] == 'neutral' and r['repetition'] == '1')
    preparations = [('PRACTICE001', practice_source)] + [(r['gemini_run_id'], r) for r in sources]
    manifests = []
    for run_id, row in preparations:
        original = CODEX_PUBLIC / row['run_id']
        load_case(original)
        workspace = EXPERIMENT / 'inputs' / run_id; workspace.mkdir(parents=True)
        for name in ('PROFILE.md', 'RUN.json', 'proposal.json', 'player_history.csv'):
            shutil.copy2(original / name, workspace / name)
        schema = json.loads((original / 'output_schema.json').read_text(encoding='utf-8'))
        fix_schema(schema)
        schema['properties']['evidence']['items']['properties']['value']['type'] = 'number'
        dump(workspace / 'output_schema.json', schema)
        (workspace / 'AGENTS.md').write_text(SYSTEM, encoding='utf-8')
        (workspace / 'TOOLS.md').write_text(
            'read_case: proposal/objective only. get_player_history: player_history.csv rows for this case only.\n'
            'calculate: numeric AST interpreter, numbers/lists/+ - * / and sum/mean/min/max/abs/round.\n'
            'submit_decision: schema-constrained final decision, with observed evidence and uncertainties.\n'
            'season_end is ending calendar year; age in years; games count; minutes season total.\n'
            'points/rebounds/assists_per_game are rates; true_shooting fraction; usage_pct percentage points.\n'
            'win_shares is season total; bpm is a per-100-possession rate estimate; vorp is source season replacement-value estimate.\n'
            'Missing is not zero. No actual future data or unprovided roster/contract information exists here.\n', encoding='utf-8')
        hashes = {name: digest(workspace / name) for name in FILES}
        run = json.loads((workspace / 'RUN.json').read_text(encoding='utf-8'))
        prompt = ('Evaluate the one anonymous practice proposal. Your identifiers and the owner message are:\n' +
                  json.dumps(run, sort_keys=True) + '\nYour personality profile:\n' +
                  (workspace / 'PROFILE.md').read_text(encoding='utf-8') + '\nTool rules and units:\n' +
                  (workspace / 'TOOLS.md').read_text(encoding='utf-8') +
                  '\nInvestigate through the provided tools. Submit a structured decision with exact observed evidence, '
                  'at least two calculations, uncertainty and a brief personality explanation.')
        private = EXPERIMENT / 'sessions' / run_id; private.mkdir(parents=True)
        (private / 'prompt.txt').write_text(prompt, encoding='utf-8')
        manifest = {'run_id': run_id, 'source_codex_schedule_id_PRIVATE': row['run_id'], 'case_id': row['case_id'],
                    'personality': row['personality'], 'condition': row['condition'], 'repetition': int(row['repetition']),
                    'workspace': str(workspace.resolve()), 'input_sha256': hashes, 'prompt_sha256': digest(private / 'prompt.txt'),
                    'model_id': MODEL, 'sdk_version': SDK_VERSION, 'pilot': run_id != 'PRACTICE001', 'status': 'prepared', 'valid_decision': False}
        dump(private / 'manifest.json', manifest); manifests.append(manifest)
    proposed = [{'gemini_run_id': r['gemini_run_id'], 'execution_order': r['execution_order'], 'case_id': r['case_id'],
                 'personality': r['personality'], 'condition': r['condition'], 'repetition': r['repetition'],
                 'model_id': MODEL, 'status': 'proposed_not_launched'} for r in sources]
    write_csv(EXPERIMENT / 'proposed_schedule.csv', proposed, list(proposed[0]))
    config = {'model_id': MODEL, 'sdk_version': SDK_VERSION, 'settings': SETTINGS, 'model_fallback': None,
              'provider': 'Google Gemini Developer API', 'endpoint': 'https://generativelanguage.googleapis.com',
              'pilot_schedule_seed': 2026112401, 'pilot_planned_decisions': 54,
              'practice_run_separate_from_pilot': 'PRACTICE001', 'prepared_utc': utc(),
              'source_codex_schedule_sha256': digest(CODEX_EXPERIMENT / 'schedule.csv'),
              'protocol_change': 'Different provider/harness, manual numerical tools over isolated case data, schema-constrained submit function. Facts/profiles/owner messages/scoring formulas retained; do not pool with Codex.',
              'pricing_checked_date': '2026-11-24', 'pricing_url': 'https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash',
              'published_free_tier_usd_per_million': {'input': 0, 'output': 0},
              'published_paid_tier_usd_per_million_through_2026_12_31': {'input': 0.75, 'output_including_thinking': 3.75}}
    dump(EXPERIMENT / 'configuration.json', config)
    frozen = [EXPERIMENT / 'configuration.json', EXPERIMENT / 'proposed_schedule.csv'] + list((EXPERIMENT / 'inputs').glob('*/*')) + list((EXPERIMENT / 'sessions').glob('*/prompt.txt'))
    dump(EXPERIMENT / 'freeze.json', {'created_utc': utc(), 'files': {str(p.resolve()): digest(p) for p in frozen}})
    dump(EXPERIMENT / 'billing_evidence.EXAMPLE.json', {'model_id': MODEL, 'project_id': None, 'billing_tier': None,
         'paid_billing_configured': None, 'standard_input_price_usd_per_million': 0, 'standard_output_price_usd_per_million': 0,
         'source': None, 'verified_utc': None, 'note': 'Example is NOT verification. Populate billing_evidence.json only from actual account evidence.'})
    return {'practice_prepared': 'PRACTICE001', 'proposed_pilot_decisions': len(proposed), 'pilot_launched': False,
            'schedule': str(EXPERIMENT / 'proposed_schedule.csv'), 'model_id': MODEL}


def verify_freeze():
    freeze = json.loads((EXPERIMENT / 'freeze.json').read_text(encoding='utf-8'))
    if any(not Path(name).is_file() or digest(Path(name)) != expected for name, expected in freeze['files'].items()):
        raise ValueError('Frozen Gemini configuration, schedule, prompt or input changed')
    check_freeze()


def preflight():
    verify_freeze(); key = get_key(); client = make_client(key)
    try:
        model = client.models.get(model=MODEL)  # Metadata only; no generation.
        result = {'model_id': MODEL, 'name': model.name, 'version': model.version,
                  'supported_actions': model.supported_actions, 'checked_utc': utc(), 'generation_requests': 0,
                  'status': 'metadata_accessible' if model.name == 'models/' + MODEL and 'generateContent' in (model.supported_actions or []) else 'unavailable'}
    except Exception as error:
        result = {'status': 'metadata_check_failed', 'error_type': type(error).__name__, 'http_status': getattr(error, 'code', None), 'checked_utc': utc(), 'generation_requests': 0}
    finally:
        client.close()
    try:
        check_billing(json.loads((EXPERIMENT / 'billing_evidence.json').read_text(encoding='utf-8')))
        result['free_billing_verified'] = True
    except (OSError, ValueError, KeyError, TypeError):
        result['free_billing_verified'] = False
    save(EXPERIMENT / 'model_preflight.json', result, key)
    return result


def gate():
    verify_freeze()
    check_billing(json.loads((EXPERIMENT / 'billing_evidence.json').read_text(encoding='utf-8')))
    info = json.loads((EXPERIMENT / 'model_preflight.json').read_text(encoding='utf-8'))
    if info.get('status') != 'metadata_accessible' or info.get('name') != 'models/' + MODEL or not info.get('free_billing_verified'):
        raise ValueError('Model/free-access preflight required before generation; no fallback')
    age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(info['checked_utc'])
    if age > datetime.timedelta(hours=24):
        raise ValueError('Model availability preflight is stale')


def run_one(run_id, resume=False):
    if run_id != 'PRACTICE001' and not run_id.startswith('G'):
        raise ValueError('Unknown prepared run')
    folder = EXPERIMENT / 'sessions' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    output = EXPERIMENT / 'runs' / run_id
    if manifest.get('valid_decision'):
        return {'run_id': run_id, 'status': 'already_completed_skipped', 'new_generation_requests': 0}
    if (output / 'checkpoint.json').exists() and not resume:
        raise ValueError('Existing attempt; use --resume to retain its checkpoint, never restart silently')
    gate()
    workspace = Path(manifest['workspace'])
    def integrity():
        gate()
        if {p.name for p in workspace.iterdir()} != set(FILES):
            raise ValueError('Unexpected case workspace file')
        if any((workspace / name).is_symlink() or digest(workspace / name) != expected for name, expected in manifest['input_sha256'].items()):
            raise ValueError('Case input changed')
    output.mkdir(parents=True, exist_ok=True)
    lock = output / '.run.lock'
    try:
        lock_handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Run already locked; inspect the process before clearing a stale lock') from None
    os.close(lock_handle)
    try:
        prompt = (folder / 'prompt.txt').read_text(encoding='utf-8')
        state = run_conversation(workspace, output, prompt, SYSTEM, integrity)
        usage = usage_summary(state); dump(output / 'token_usage.json', usage)
        meta = dict(manifest, status=state['status'], pilot=run_id != 'PRACTICE001',
                    model_kind='genuine_gemini_model_decision' if state['status'] == 'completed' else 'gemini_attempt_without_valid_decision',
                    generation_requests_attempted=state['requests_attempted'], generation_requests_completed=state['requests_completed'],
                    model_versions_returned=state['model_versions_returned'], settings=SETTINGS, provider='Google Gemini Developer API',
                    errors=state['errors'], started_utc=state['created_utc'], finished_utc=state.get('finished_utc'),
                    valid_decision=state['status'] == 'completed')
        dump(output / 'run_metadata.json', meta)
        manifest.update(status=meta['status'], pilot=meta['pilot'], valid_decision=meta['valid_decision']); dump(folder / 'manifest.json', manifest)
        if meta['valid_decision']:
            evaluate_and_review(run_id)  # Only after the model client closes and final response is committed.
        else:
            target = RESULTS / run_id
            target.mkdir(parents=True, exist_ok=True)
            report = {'run_id': run_id, 'status': meta['status'], 'valid_decision': False,
                      'decision': None, 'evidence_validation': 'Unavailable: no model decision returned',
                      'baselines_comparison': 'Not scored: missing output is not REJECT',
                      'errors': state['errors'], 'token_usage': usage,
                      'note': 'Failed requests retained. Unknown usage is not zero. No full pilot launched.'}
            dump(target / 'failure_review.json', report)
            (target / 'review_PRIVATE.html').write_text(
                '<!doctype html><html lang="en"><meta charset="utf-8"><title>Gemini practice attempt review</title>'
                '<style>body{font:16px system-ui;max-width:1000px;margin:35px auto;padding:20px}pre{white-space:pre-wrap}</style>'
                '<h1>Gemini practice attempt: no decision</h1><p>PRIVATE development report. Do not send to a GM.</p><pre>' +
                html.escape(json.dumps(report, indent=2)) + '</pre></html>', encoding='utf-8')
        return {'run_id': run_id, 'status': meta['status'], 'model_id': MODEL, 'token_usage': usage['sum_reported'],
                'response': str(output / 'response.txt') if meta['valid_decision'] else None,
                'review': str(RESULTS / run_id / 'review_PRIVATE.html')}
    finally:
        lock.unlink(missing_ok=True)


def evaluate_and_review(run_id):
    output = EXPERIMENT / 'runs' / run_id
    meta = json.loads((output / 'run_metadata.json').read_text(encoding='utf-8'))
    if not meta['valid_decision']:
        raise ValueError('No valid model decision to evaluate')
    decision = json.loads((output / 'decision.json').read_text(encoding='utf-8'))
    workspace = Path(meta['workspace']); proposal, rows, _ = load_case(workspace)
    evidence = evidence_check(decision, workspace)
    arithmetic = []
    for item in decision['calculations']:
        try:
            value = calculate(item['expression']); status = 'matches arithmetic' if abs(value - item['value']) <= 1e-6 else 'arithmetic contradiction'
            arithmetic.append(dict(item, recomputed=value, status=status))
        except Exception:
            arithmetic.append(dict(item, recomputed=None, status='unverifiable expression'))
    baselines = {name: {'decision': evaluate(workspace, name)[0], 'trace': evaluate(workspace, name)[1]} for name in ('last_season', 'mean_available_3')}
    answer = next(r for r in read_csv(ROOT / 'evaluator' / 'answer_key_TWO_SEASONS.csv') if r['case_id'] == decision['case_id'])
    gain = float(answer['actual_gain_ws'])
    evaluation = {'generating_script': 'nba_gm_opencode/src/gemini_runner.py evaluate_and_review', 'model_id': MODEL,
                  'decision': decision, 'evidence_audit': evidence, 'calculation_audit': arithmetic, 'baselines': baselines,
                  'evidence_contradictions': sum(r['status'] == 'contradicts source' for r in evidence),
                  'unverifiable_evidence': sum(r['status'] == 'unverifiable' for r in evidence),
                  'calculation_contradictions': sum(r['status'] == 'arithmetic contradiction' for r in arithmetic),
                  'retrospective_PRIVATE': answer, 'hindsight_correct': answer['hindsight_choice'] in ('EITHER', decision['decision']),
                  'regret_ws': max(gain, 0) - (gain if decision['decision'] == 'ACCEPT' else 0),
                  'manual_review_status': 'No independent human check claimed',
                  'limits': 'Unverified practice candidate. Structured statistics/arithmetic checks do not certify prose, forecast assumptions, causal team benefit or universal trade correctness.'}
    target = RESULTS / run_id; dump(target / 'evaluation_PRIVATE.json', evaluation)
    usage = json.loads((output / 'token_usage.json').read_text(encoding='utf-8'))
    esc = lambda value: html.escape(str(value))
    def pre(value): return '<pre>' + esc(json.dumps(value, indent=2, ensure_ascii=False)) + '</pre>'
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gemini NBA GM practice review</title>
<style>body{font:16px system-ui;background:#f3f5f9;color:#1b2b40;margin:30px}main{max-width:1150px;margin:auto}
section{background:white;border:1px solid #ccd5e0;border-radius:10px;padding:22px;margin:20px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}</style><main><h1>Gemini NBA GM practice review</h1>
<p>PRIVATE evaluator output. Never pass this page to an experimental GM. Separate from Codex results.</p>'''
    for title, value in [('Genuine Gemini decision', decision), ('Numerical evidence against source CSV', evidence),
                         ('Independently recomputed arithmetic', arithmetic), ('Proposal', proposal), ('Permitted source rows', rows),
                         ('Both numerical baselines', baselines), ('Recorded API token usage', usage),
                         ('Private hindsight check after committed response', answer), ('Provenance and settings', meta),
                         ('Limitations', evaluation['limits'])]:
        page += '<section><h2>' + esc(title) + '</h2>' + pre(value) + '</section>'
    page += '</main></html>'; (target / 'review_PRIVATE.html').write_text(page, encoding='utf-8')
    return {'review': str(target / 'review_PRIVATE.html'), 'evidence_contradictions': evaluation['evidence_contradictions'],
            'calculation_contradictions': evaluation['calculation_contradictions']}


def main():
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('prepare'); sub.add_parser('preflight')
    q = sub.add_parser('practice'); q.add_argument('--resume', action='store_true')
    q = sub.add_parser('pilot'); q.add_argument('--authorize-pilot', action='store_true'); q.add_argument('--resume', action='store_true'); q.add_argument('--limit', type=int, default=1)
    q = sub.add_parser('review'); q.add_argument('run_id')
    a = p.parse_args()
    if a.action == 'prepare': result = prepare()
    elif a.action == 'preflight': result = preflight()
    elif a.action == 'practice': result = run_one('PRACTICE001', a.resume)
    elif a.action == 'review': result = evaluate_and_review(a.run_id)
    else:
        if not a.authorize_pilot: raise ValueError('Full pilot is not authorized by default; explicit --authorize-pilot required')
        practice_manifest = json.loads((EXPERIMENT / 'sessions/PRACTICE001/manifest.json').read_text(encoding='utf-8'))
        practice_review = RESULTS / 'PRACTICE001/evaluation_PRIVATE.json'
        if not practice_manifest.get('valid_decision') or not practice_review.exists():
            raise ValueError('Pilot practice gate unmet: obtain a genuine practice decision and numerical review first')
        if not 1 <= a.limit <= 54: raise ValueError('Limit must be 1-54')
        result = []
        for row in read_csv(EXPERIMENT / 'proposed_schedule.csv'):
            manifest = json.loads((EXPERIMENT / 'sessions' / row['gemini_run_id'] / 'manifest.json').read_text(encoding='utf-8'))
            if manifest.get('valid_decision'): continue
            item = run_one(row['gemini_run_id'], a.resume); result.append(item)
            if item['status'] != 'completed' or len(result) >= a.limit: break
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Do not print SDK exceptions, request objects, environment values or tracebacks.
        if isinstance(error, (ValueError, FileNotFoundError)):
            print(json.dumps({'status': 'stopped', 'reason': str(error).replace(get_key(), '[REDACTED]') if os.environ.get('GEMINI_API_KEY') else str(error)}))
        else:
            print(json.dumps({'status': 'stopped', 'error_type': type(error).__name__}))
        raise SystemExit(1) from None
