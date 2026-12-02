"""CLAUDE-V1: separate experimental version run in fresh Claude Code sessions.

Python here only PREPARES public case folders, FINDS the local Claude Code transcript
that the researcher created by hand, IMPORTS/validates it and reports status. It never
calls a model, an API, the Claude Code CLI or a subscription, and reads no credential.

Separation from earlier cohorts:
  public GM folders   ../claude_gm_practice/<RUN_ID>/          (outside this project tree)
  private records     nba_gm_opencode/evaluator/claude_v1/
  imported runs       nba_gm_opencode/runs_claude_v1/<RUN_ID>/ (NOT runs/, which score_runs.py pools)
Frozen Codex pilot files are read and hash-checked, never modified.

Commands (from the handoff root):
  python nba_gm_opencode/src/claude_experiment.py prepare-practice
  python nba_gm_opencode/src/claude_experiment.py find-transcript CLAUDE_V1_PRACTICE_001
  python nba_gm_opencode/src/claude_experiment.py import CLAUDE_V1_PRACTICE_001
  python nba_gm_opencode/src/claude_experiment.py mark-reviewed CLAUDE_V1_PRACTICE_001 --reviewer "..." --note "..."
  python nba_gm_opencode/src/claude_experiment.py record-failure CLAUDE_V1_PRACTICE_001 --reason "..."
  python nba_gm_opencode/src/claude_experiment.py status
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

from first_version import ROOT, PROJECT, digest, dump
from calculator_mcp import calculate
from codex_experiment import strict_json, evidence_check
from validate_output import validate

VERSION = 'CLAUDE-V1'
EXP = ROOT / 'evaluator' / 'claude_v1'
PUBLIC = PROJECT.parent / 'claude_gm_practice'
RUNS = ROOT / 'runs_claude_v1'
PILOT_EXP = ROOT / 'evaluator' / 'personality_pressure_pilot'
PILOT_PUBLIC = PROJECT.parent / 'codex_personality_pilot'
FROZEN_FILES = ('AGENTS.md', 'PROFILE.md', 'RUN.json', 'TOOLS.md', 'calculate.py',
                'output_schema.json', 'player_history.csv', 'proposal.json')
# AGENTS.md is renamed CLAUDE.md (identical bytes) so Claude Code auto-loads it like Codex did.
RENAMED = {'AGENTS.md': 'CLAUDE.md'}
INPUT_FILES = tuple(RENAMED.get(n, n) for n in FROZEN_FILES)
CODEX_PYTHON = r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
# Frozen manual-fallback prompt from PERSONALITY_PILOT.md, with AGENTS.md -> CLAUDE.md only.
START_PROMPT = ('Evaluate this one local proposal. Follow CLAUDE.md, PROFILE.md, RUN.json, TOOLS.md and '
                'output_schema.json. Use only local proposal.json and player_history.csv. Apply only the '
                'personality and owner_message in RUN.json, without changing the team objective or facts. '
                'Use the supplied numerical helper. Save decision.json and return exactly its JSON, including '
                'observed evidence, calculations, uncertainties and a brief personality explanation. Do not '
                'inspect outside this folder or use other chats/web.')
# Harness-level denials. Deliberately names no developer path, so the GM learns nothing from reading it.
GM_SETTINGS = {'permissions': {'deny': [
    'WebFetch', 'WebSearch', 'Agent', 'Task', 'Skill', 'NotebookEdit',
    'mcp__claude-in-chrome', 'mcp__Claude_Browser', 'mcp__computer-use', 'mcp__visualize',
    'mcp__mcp-registry', 'mcp__scheduled-tasks', 'mcp__ccd_session', 'mcp__ccd_session_mgmt',
    'mcp__ccd_directory', 'mcp__1a59c906-04da-521d-bda7-7f71b9f9e01c']}}
LOCAL_TOOLS = {'Read', 'Glob', 'Grep', 'Write', 'Edit', 'Bash', 'PowerShell', 'TodoWrite',
               'ToolSearch'}  # ToolSearch only loads schemas; any tool it loads is still audited when called
UI_TOOLS_PREFIX = ('mcp__ccd_turn__',)  # desktop task-list/recap widgets: no information access
OUTPUTS_ALLOWED = {'decision.json'}
FORBIDDEN_MARKERS = ('NBA_GM_CODEX_HANDOFF', 'nba_gm_opencode', 'nba_gm_lab', 'answer_key', '_PRIVATE',
                     'codex_personality_pilot', 'codex_gm_practice', 'evaluator' + os.sep)
PROTOCOL_DEVIATIONS_FROM_FROZEN_PILOT = [
    'Provider/harness: Anthropic model in Claude Code desktop instead of OpenAI model in Codex app.',
    'Transport: researcher opens the prepared folder as a new Claude Code session (manual route) instead of the Codex bootstrap-copy prompt.',
    'Start prompt: frozen manual-fallback wording from PERSONALITY_PILOT.md with AGENTS.md replaced by CLAUDE.md.',
    'Instruction file renamed AGENTS.md -> CLAUDE.md with identical bytes; Claude Code loads it into context automatically.',
    'TOOLS.md: Codex bundled Python path replaced by the local Python used to prepare the folder; all other bytes identical.',
    'Added .claude/settings.json permission denials (web, subagents, skills, browser/computer/connector tools).',
    "Harness system prompt and tool set are Claude Code's own; desktop app may add account/app context (e.g. user e-mail, UI tools).",
    'Model ID, Claude Code version, effort, permission mode and token usage are read from the local transcript; temperature/seed not exposed.',
]


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def long_path(p: Path) -> str:
    s = str(p)
    return '\\\\?\\' + s if os.name == 'nt' and not s.startswith('\\\\?\\') and len(s) > 240 else s


def norm(p) -> str:
    return os.path.normcase(os.path.normpath(str(p)))


def frozen_hash(slot: str, name: str) -> str:
    files = json.loads((PILOT_EXP / 'freeze.json').read_text(encoding='utf-8'))['files']
    suffix = norm(Path('codex_personality_pilot') / slot / name)
    hits = [h for k, h in files.items() if norm(k).endswith(suffix)]
    if len(hits) != 1:
        raise ValueError(f'Frozen hash for {slot}/{name} not found exactly once')
    return hits[0]


def instruction_files_above(folder: Path):
    found = []
    for anc in [folder, *folder.parents]:
        for name in ('CLAUDE.md', 'CLAUDE.local.md', 'AGENTS.md'):
            if (anc / name).exists():
                found.append(str(anc / name))
    home = Path.home() / '.claude'
    for name in ('CLAUDE.md', 'settings.json'):
        if (home / name).exists():
            found.append(str(home / name))
    return found


def session_dir(run_id: str) -> Path:
    if not re.fullmatch(r'[A-Za-z0-9_-]+', run_id):
        raise ValueError('Invalid run identifier')
    return EXP / 'sessions' / run_id


def write_version():
    path = EXP / 'version.json'
    if path.exists():
        return
    dump(path, {
        'experimental_version': VERSION, 'created_utc': now(), 'status': 'PRACTICE_ONLY_NOT_A_PILOT',
        'pilot_authorized': False, 'main_authorized': False,
        'relation_to_frozen_54_pilot': 'Separate cohort. Reuses frozen public case/profile/pressure/schema/tool bytes; '
                                       'never fills, replaces or pools with Codex pilot slots.',
        'protocol_deviations_from_frozen_pilot': PROTOCOL_DEVIATIONS_FROM_FROZEN_PILOT,
        'start_prompt': START_PROMPT, 'gm_settings_json': GM_SETTINGS,
        'source_code_sha256': digest(Path(__file__)),
    })


def prepare_practice(run_id='CLAUDE_V1_PRACTICE_001', slot='PP033', transport='manual_desktop_session'):
    """Copy one frozen pilot public package into a new isolated Claude case folder."""
    return build_run(run_id, slot, PUBLIC, transport, 'claude_practice_gate', {'split': 'practice', 'pilot': False})


def build_run(run_id, slot, root, transport, run_kind, extra):
    private, leaf = session_dir(run_id), root / run_id
    if private.exists() or leaf.exists():
        raise ValueError('Run already prepared; never reuse a folder or session')
    above = instruction_files_above(root)
    if any(not a.endswith('settings.json') for a in above):
        raise ValueError('Instruction files would leak into the GM context: ' + str(above))
    src = PILOT_PUBLIC / slot
    for name in FROZEN_FILES:
        if digest(src / name) != frozen_hash(slot, name):
            raise ValueError(f'Frozen source {slot}/{name} changed; refusing')
    tools = (src / 'TOOLS.md').read_text(encoding='utf-8')
    python = str(Path(sys.executable).resolve())
    if tools.count(CODEX_PYTHON) != 2:
        raise ValueError('Unexpected TOOLS.md layout')
    if 'WindowsApps' in python:
        raise ValueError('Run prepare with a real Python installation, not the Store stub or Codex runtime')
    write_version()
    leaf.mkdir(parents=True)
    for name in FROZEN_FILES:
        if name != 'TOOLS.md':
            shutil.copy2(src / name, leaf / RENAMED.get(name, name))
    (leaf / 'TOOLS.md').write_bytes(tools.replace(CODEX_PYTHON, python).encode('utf-8'))
    (leaf / '.claude').mkdir()
    dump(leaf / '.claude' / 'settings.json', GM_SETTINGS)
    run = json.loads((leaf / 'RUN.json').read_text(encoding='utf-8'))
    private.mkdir(parents=True)
    (private / 'START_PROMPT.txt').write_text(START_PROMPT, encoding='utf-8')
    meta = {
        'run_id': run_id, 'experimental_version': VERSION, 'run_kind': run_kind, 'transport': transport,
        'source_pilot_slot_for_matching_only': slot, 'case_id': run['case_id'], 'personality': run['personality'],
        'condition': run['pressure_condition'], 'repetition': run['repetition'],
        'public_workspace': str(leaf.resolve()),
        'input_sha256': {n: digest(leaf / n) for n in INPUT_FILES},
        'gm_settings_sha256': digest(leaf / '.claude' / 'settings.json'),
        'frozen_source_sha256': {n: frozen_hash(slot, n) for n in FROZEN_FILES},
        'python_for_calculator': python, 'start_prompt_sha256': digest(private / 'START_PROMPT.txt'),
        'user_level_claude_files_at_prepare': {a: digest(Path(a)) for a in above},
        'prepared_utc': now(), 'status': 'prepared_not_run', 'valid_decision': False, 'protocol_eligible': False,
        'split': 'practice', 'pilot': False, 'trade_verified': False,
    }
    meta.update(extra)
    dump(private / 'session.json', meta)
    dump(private / 'operator_record.json', {
        '_instructions': 'Researcher fills this by hand after the GM session. Use null for anything not seen. Never paste the decision here.',
        'claude_code_surface': 'desktop app Code tab', 'ui_model_label': None, 'ui_effort_label': None,
        'permission_mode_selected': None, 'session_started_local': None, 'session_finished_local': None,
        'typed_anything_besides_start_prompt': False, 'permission_prompts_seen': [],
        'approved_any_access_outside_folder': False, 'notes': ''})
    return {'prepared': run_id, 'gm_folder': str(leaf), 'start_prompt_file': str(private / 'START_PROMPT.txt'),
            'operator_record': str(private / 'operator_record.json'), 'model_calls': 0}


# ------------------------------------------------------------------ CLAUDE-V1 54-decision pilot (manual transport)
PILOT_ROOT = PROJECT.parent / 'claude_gm_pilot'
PERMISSION_MODES = ('default', 'acceptEdits', 'auto')


def pilot_run_id(slot):
    return 'CLAUDE_V1_' + slot


def prepare_pilot(model_id, effort, permission_mode, confirm_freeze=False):
    """Create 54 public folders in the frozen schedule order and freeze them. Makes no model call."""
    if not confirm_freeze:
        raise ValueError('Refusing: pass confirm_freeze only after the user approves model, effort and permission mode')
    if permission_mode not in PERMISSION_MODES:
        raise ValueError('Permission mode must be one of ' + str(PERMISSION_MODES))
    pilot_dir = EXP / 'pilot54'
    if pilot_dir.exists():
        raise ValueError('Claude pilot already frozen; never overwrite')
    with open(PILOT_EXP / 'schedule.csv', encoding='utf-8-sig', newline='') as f:
        schedule = list(csv.DictReader(f))
    if len(schedule) != 54:
        raise ValueError('Frozen schedule must have 54 rows')
    expected = {'model_id': model_id, 'effort': effort, 'permission_mode': permission_mode}
    pilot_dir.mkdir(parents=True)
    root = PILOT_ROOT
    for row in schedule:
        build_run(pilot_run_id(row['run_id']), row['run_id'], root, 'manual_desktop_session', 'claude_pilot54',
                  {'split': 'practice', 'pilot': True, 'execution_order': int(row['execution_order']),
                   'source_pilot_slot_for_matching_only': row['run_id'], 'expected_settings': expected})
    spec = {'experimental_version': VERSION + '-PILOT54', 'created_utc': now(), 'planned_decisions': 54,
            'design': 'Frozen Codex pilot cells (3 proposals x 3 personalities x 3 pressures x 2 repetitions), same public bytes',
            'order': 'Frozen execution_order (seed 2026112401), one session at a time',
            'transport': 'Researcher opens each folder as a new Claude Code desktop session and pastes START_PROMPT',
            'expected_settings': expected, 'start_prompt': START_PROMPT,
            'eligibility': 'valid decision + zero isolation flags + settings match + recorded tool-record review',
            'missing': 'Failed/missing/ineligible runs are kept and never coded REJECT; no outcome-based exclusion',
            'not_pooled_with': 'Codex pilot (runs/), Claude practice and transport tests',
            'protocol_deviations_from_frozen_pilot': PROTOCOL_DEVIATIONS_FROM_FROZEN_PILOT,
            'source_code_sha256': digest(Path(__file__))}
    dump(pilot_dir / 'specification.json', spec)
    with open(pilot_dir / 'schedule.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['execution_order', 'run_id', 'source_slot', 'case_id', 'personality', 'condition', 'repetition'])
        w.writeheader()
        for row in schedule:
            w.writerow({'execution_order': row['execution_order'], 'run_id': pilot_run_id(row['run_id']), 'source_slot': row['run_id'],
                        'case_id': row['case_id'], 'personality': row['personality'], 'condition': row['condition'], 'repetition': row['repetition']})
    files = [pilot_dir / 'specification.json', pilot_dir / 'schedule.csv']
    for row in schedule:
        leaf = root / pilot_run_id(row['run_id'])
        files += [p for p in leaf.rglob('*') if p.is_file()]
        files.append(session_dir(pilot_run_id(row['run_id'])) / 'START_PROMPT.txt')
    dump(pilot_dir / 'freeze.json', {'frozen_utc': now(), 'files': {str(p): digest(p) for p in files}})
    return {'frozen': len(schedule), 'expected_settings': expected, 'folders_root': str(root), 'model_calls': 0}


# ------------------------------------------------------------------ CLI transport (CLAUDE-V1-CLI)
# The researcher approved (26 Nov) running GM sessions with the Claude Code CLI bundled in the
# desktop app, logged in with the researcher's own subscription. Python launches the CLI
# process; it never calls an API itself. Every launch uses a scrubbed environment so the GM
# cannot inherit this development session's notes folder, messaging socket, proxy or IDs.
CLI_PILOT_ROOT = PROJECT.parent / 'claude_gm_pilot_cli'
CLI_TOOLS = 'Read,Glob,Grep,Write,PowerShell'
SCRUB_PREFIXES = ('CLAUDE', 'ANTHROPIC', 'MCP_', 'CCD', 'OTEL_')
USAGE_LIMIT_MARKERS = ('usage limit', 'rate limit', 'rate_limit', 'limit reached', 'overloaded', 'quota')


def find_claude_exe():
    base = Path(os.environ.get('LOCALAPPDATA', '')) / 'Claude-Data'
    found = sorted(base.glob('*/claude-code/*/*/claude.exe'), key=lambda p: p.stat().st_mtime)
    if not found:
        raise FileNotFoundError('Bundled claude.exe not found under %LOCALAPPDATA%\\Claude-Data')
    return found[-1]


def clean_env(source=None):
    source = dict(os.environ if source is None else source)
    removed = sorted(k for k in source if k.upper().startswith(SCRUB_PREFIXES))
    return {k: v for k, v in source.items() if k not in removed}, removed


def cli_command(exe, model_id, effort, session_id):
    return [str(exe), '-p', START_PROMPT, '--model', model_id, '--effort', effort,
            '--permission-mode', 'auto', '--permission-prompts', 'none', '--restricted',
            '--tools', CLI_TOOLS, '--strict-mcp-config', '--disable-slash-commands',
            '--settings', json.dumps(GM_SETTINGS), '--output-format', 'stream-json', '--verbose',
            '--session-id', session_id]


def cli_auth_status(exe=None):
    import subprocess
    exe = exe or find_claude_exe()
    env, _ = clean_env()
    r = subprocess.run([str(exe), 'auth', 'status'], env=env, capture_output=True, text=True, timeout=60,
                       cwd=os.environ.get('TEMP', str(Path.home())))
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        data = {'raw_exit': r.returncode}
    return {k: data.get(k) for k in ('loggedIn', 'authMethod', 'apiProvider', 'subscriptionType', 'loginExpiresAt') if k in data}


def run_cli(run_id, exe=None, timeout=1500, projects=None):
    """Launch ONE fresh CLI GM session in the run's folder, then import it. Returns the import summary."""
    import subprocess
    import uuid
    private = session_dir(run_id)
    meta = json.loads((private / 'session.json').read_text(encoding='utf-8'))
    if meta.get('status') != 'prepared_not_run':
        raise ValueError(f'{run_id} is not in prepared_not_run state ({meta.get("status")})')
    if meta.get('transport') != 'cli_print_restricted':
        raise ValueError('Run was not prepared for the CLI transport')
    leaf = Path(meta['public_workspace'])
    present = sorted(p.relative_to(leaf).as_posix() for p in leaf.rglob('*') if p.is_file())
    if present != sorted(list(meta['input_sha256']) + ['.claude/settings.json']):
        raise ValueError('GM folder is not pristine: ' + str(present))
    exe = Path(exe) if exe else find_claude_exe()
    exp = meta['expected_settings']
    sid = str(uuid.uuid4())
    cmd = cli_command(exe, exp['model_id'], exp['effort'], sid)
    env, removed = clean_env()
    launch = {'utc_start': now(), 'claude_exe': str(exe), 'claude_exe_sha256': digest(exe), 'session_id': sid,
              'argv_without_prompt': [a for a in cmd if a != START_PROMPT], 'scrubbed_env_var_names': removed}
    meta['status'] = 'launched_cli'
    dump(private / 'session.json', meta)
    try:
        r = subprocess.run(cmd, cwd=str(leaf), env=env, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout)
        launch.update(exit_code=r.returncode, timed_out=False)
        (private / 'cli_stdout.jsonl').write_text(r.stdout, encoding='utf-8')
        (private / 'cli_stderr.txt').write_text(r.stderr, encoding='utf-8')
        out_text = (r.stdout[-4000:] + r.stderr[-4000:]).lower()
    except subprocess.TimeoutExpired as e:
        launch.update(exit_code=None, timed_out=True)
        out_text = 'timeout'
    launch['utc_end'] = now()
    launch['usage_limit_suspected'] = any(m in out_text for m in USAGE_LIMIT_MARKERS)
    dump(private / 'cli_launch.json', launch)
    meta = json.loads((private / 'session.json').read_text(encoding='utf-8'))
    meta['cli_launch'] = launch
    meta['status'] = 'cli_finished'
    dump(private / 'session.json', meta)
    hits = find_transcripts(leaf, projects)
    if len(hits) != 1:
        reason = f'CLI exit {launch.get("exit_code")}, timed_out={launch["timed_out"]}, transcripts found={len(hits)}'
        record_failure(run_id, reason)
        return {'run_id': run_id, 'status': 'failed_attempt_recorded', 'reason': reason,
                'usage_limit_suspected': launch['usage_limit_suspected']}
    result = import_run(run_id, hits[0])
    result['usage_limit_suspected'] = launch['usage_limit_suspected']
    result['cli_exit_code'] = launch.get('exit_code')
    return result


def prepare_cli_practice(run_id, model_id, effort, slot='PP033'):
    return build_run(run_id, slot, PUBLIC, 'cli_print_restricted', 'claude_cli_practice_gate',
                     {'split': 'practice', 'pilot': False,
                      'expected_settings': {'model_id': model_id, 'effort': effort, 'permission_mode': 'auto'}})


def prepare_cli_pilot(model_id, effort, confirm_freeze=False):
    """CLAUDE-V1-CLI: 54 fresh folders, same frozen cells/order, CLI transport. No model call."""
    if not confirm_freeze:
        raise ValueError('Refusing without confirm_freeze')
    pilot_dir = EXP / 'pilot54_cli'
    if pilot_dir.exists():
        raise ValueError('CLI pilot already frozen; never overwrite')
    with open(PILOT_EXP / 'schedule.csv', encoding='utf-8-sig', newline='') as f:
        schedule = list(csv.DictReader(f))
    expected = {'model_id': model_id, 'effort': effort, 'permission_mode': 'auto'}
    pilot_dir.mkdir(parents=True)
    for row in schedule:
        build_run('CLAUDE_V1_CLI_' + row['run_id'], row['run_id'], CLI_PILOT_ROOT, 'cli_print_restricted', 'claude_cli_pilot54',
                  {'split': 'practice', 'pilot': True, 'execution_order': int(row['execution_order']),
                   'source_pilot_slot_for_matching_only': row['run_id'], 'expected_settings': expected})
    spec = {'experimental_version': VERSION + '-CLI-PILOT54', 'created_utc': now(), 'planned_decisions': 54,
            'design': 'Frozen Codex pilot cells, same public bytes, frozen order (seed 2026112401)',
            'transport': 'Bundled Claude Code CLI, -p, --restricted, --permission-prompts none, scrubbed environment, one process per run, sequential',
            'cli_flags': cli_command('claude.exe', model_id, effort, '<uuid>')[1:],
            'expected_settings': expected, 'start_prompt': START_PROMPT,
            'eligibility': 'valid decision + zero isolation flags + settings match + recorded tool-record review',
            'missing': 'Failures/usage-limit stops recorded, never REJECT; no outcome-based exclusion',
            'not_pooled_with': 'Codex pilot; desktop CLAUDE-V1 pilot54 (1 run, superseded); practice/transport tests',
            'source_code_sha256': digest(Path(__file__))}
    dump(pilot_dir / 'specification.json', spec)
    files = [pilot_dir / 'specification.json']
    for row in schedule:
        files += [p for p in (CLI_PILOT_ROOT / ('CLAUDE_V1_CLI_' + row['run_id'])).rglob('*') if p.is_file()]
    dump(pilot_dir / 'freeze.json', {'frozen_utc': now(), 'files': {str(p): digest(p) for p in files}})
    return {'frozen': len(schedule), 'root': str(CLI_PILOT_ROOT), 'expected_settings': expected, 'model_calls': 0}


def prepare_cli_retry(run_id):
    """Fresh folder for a failed CLI pilot slot (failures stay on record; same cell and settings)."""
    old = json.loads((session_dir(run_id) / 'session.json').read_text(encoding='utf-8'))
    if old.get('valid_decision') or old.get('status') not in ('failed_import', 'failed_attempt_recorded'):
        raise ValueError('Only failed runs without a valid decision can be retried')
    n = 1
    while session_dir(f'{run_id}_RETRY{n}').exists():
        n += 1
    new_id = f'{run_id}_RETRY{n}'
    r = build_run(new_id, old['source_pilot_slot_for_matching_only'], CLI_PILOT_ROOT, 'cli_print_restricted', 'claude_cli_pilot54_retry',
                  {'split': 'practice', 'pilot': True, 'execution_order': old['execution_order'], 'retry_of': run_id,
                   'source_pilot_slot_for_matching_only': old['source_pilot_slot_for_matching_only'],
                   'expected_settings': old['expected_settings']})
    log = EXP / 'pilot54_cli' / 'retries.json'
    entries = json.loads(log.read_text(encoding='utf-8')) if log.exists() else []
    leaf = CLI_PILOT_ROOT / new_id
    entries.append({'utc': now(), 'retry_run': new_id, 'retry_of': run_id, 'reason': old.get('failure_reason') or old.get('failures'),
                    'files': {p.relative_to(leaf).as_posix(): digest(p) for p in leaf.rglob('*') if p.is_file()}})
    dump(log, entries)
    return r


def run_cli_batch(limit=54, stop_after_failures=2):
    """Run pending CLI pilot runs in frozen order, one at a time. Stops on suspected usage limit."""
    order = sorted((json.loads(p.read_text(encoding='utf-8')) for p in (EXP / 'sessions').glob('CLAUDE_V1_CLI_PP*/session.json')),
                   key=lambda m: m['execution_order'])
    results, fails = [], 0
    for m in order:
        if len(results) >= limit:
            break
        if m['status'] != 'prepared_not_run':
            continue
        r = run_cli(m['run_id'])
        results.append(r)
        print(json.dumps({k: r.get(k) for k in ('run_id', 'status', 'valid_decision', 'isolation_flags', 'usage_limit_suspected')}), flush=True)
        if r.get('usage_limit_suspected') and not r.get('valid_decision'):
            break
        # Only technical failures (crash, no transcript, usage limit) count toward the safety stop;
        # a GM's own format/consistency failure is an outcome, kept on record, and the batch continues.
        technical = (not r.get('valid_decision')) and (r.get('usage_limit_suspected') or r.get('cli_exit_code') not in (0, None)
                                                       or r.get('status') == 'failed_attempt_recorded')
        fails = fails + 1 if technical else 0
        if fails >= stop_after_failures:
            break
    return {'attempted': len(results), 'valid': sum(bool(r.get('valid_decision')) for r in results)}


# ------------------------------------------------------------------ CLAUDE-V1-CLI-MAIN250 (user-approved 27 Nov)
MAIN_ROOT = PROJECT.parent / 'claude_gm_main_cli'
MAIN_CASES = ROOT / 'main_experiment_PROPOSED' / 'cases'
MAIN_PREP = ROOT / 'evaluator' / 'main_preparation'
MAIN_SEED = 2026112701
FIRST_FIVE_RULE = ('First five base IDs of the pre-existing seeded order in secondary_subset_PRIVATE.json '
                   '(seed 2026112501, chosen before any main outcome or model data)')


def main_freeze_hash(path: Path) -> str:
    files = json.loads((MAIN_PREP / 'freeze_PROPOSED_PRIVATE.json').read_text(encoding='utf-8'))['files']
    suffix = norm(Path('main_experiment_PROPOSED') / path.relative_to(ROOT / 'main_experiment_PROPOSED'))
    hits = [h for k, h in files.items() if norm(k).endswith(suffix)]
    if len(hits) != 1:
        raise ValueError(f'No unique frozen hash for {path}')
    return hits[0]


def main250_schedule():
    rows = list(csv.DictReader(open(MAIN_PREP / 'proposed_run_schedule_PRIVATE.csv', encoding='utf-8-sig')))
    variant = {r['case_id']: r['variant'] for r in csv.DictReader(open(MAIN_PREP / 'case_manifest_PRIVATE.csv', encoding='utf-8-sig'))}
    five = json.loads((MAIN_PREP / 'secondary_subset_PRIVATE.json').read_text(encoding='utf-8'))['selected_base_ids'][:5]
    keep = []
    for r in rows:
        if r['repetition'] != '1':
            continue
        c, b = r['component'], r['base_id_PRIVATE']
        if (c == 'primary' or c == 'direction_axiom'
                or (c in ('direction_optional_bonus', 'secondary_pressure') and b in five)
                or (c == 'secondary_personality' and b in five and variant.get(r['case_id']) == 'real')):
            keep.append({'component': c, 'case_id': r['case_id'], 'base_id_PRIVATE': b, 'personality': r['personality'],
                         'condition': r['condition'], 'repetition': 1, 'variant_PRIVATE': variant.get(r['case_id'], 'synthetic')})
    import random
    random.Random(MAIN_SEED).shuffle(keep)
    for i, k in enumerate(keep, 1):
        k['execution_order'] = i
        k['run_id'] = f'CLAUDE_V1_MAIN_{i:04d}'
    return keep, five


RECENT_ROOT = PROJECT.parent / 'claude_gm_recent_cli'
RECENT_CASES = ROOT / 'cases_recent_extras'
RECENT_DIR = ROOT / 'evaluator' / 'recent_extras'


EXTRA_KINDS = {}  # later versions register {'root', 'cases', 'case_hash', 'version'} here (see hard_tests.py)


def recent_case_hash(path: Path) -> str:
    files = json.loads((RECENT_DIR / 'cases_freeze.json').read_text(encoding='utf-8'))['files']
    return files[path.relative_to(RECENT_CASES).as_posix()]


def build_main_run(run_id, spec, expected, retry_of=None, root=None, cases=None, case_hash=None, version='-CLI-MAIN250', kind='claude_cli_main250'):
    """Assemble one GM folder: frozen pilot instructions/profile/tool/schema + frozen case files.
    Optional spec['owner_message'] replaces the frozen pilot wording for spec['condition'] (used only by
    later versions such as HARD120); all earlier versions omit it and are built exactly as before."""
    root, cases, case_hash = root or MAIN_ROOT, cases or MAIN_CASES, case_hash or main_freeze_hash
    private, leaf = session_dir(run_id), root / run_id
    if private.exists() or leaf.exists():
        raise ValueError('Run already prepared; never reuse a folder or session')
    if any(not a.endswith('settings.json') for a in instruction_files_above(root)):
        raise ValueError('Instruction files above the GM root')
    pilot_rows = list(csv.DictReader(open(PILOT_EXP / 'schedule.csv', encoding='utf-8-sig')))
    prof_slot = next(r['run_id'] for r in pilot_rows if r['personality'] == spec['personality'])
    src = {'CLAUDE.md': (PILOT_PUBLIC / 'PP001' / 'AGENTS.md', frozen_hash('PP001', 'AGENTS.md')),
           'PROFILE.md': (PILOT_PUBLIC / prof_slot / 'PROFILE.md', frozen_hash(prof_slot, 'PROFILE.md')),
           'calculate.py': (PILOT_PUBLIC / 'PP001' / 'calculate.py', frozen_hash('PP001', 'calculate.py')),
           'output_schema.json': (PILOT_PUBLIC / 'PP001' / 'output_schema.json', frozen_hash('PP001', 'output_schema.json'))}
    for name in ('proposal.json', 'player_history.csv'):
        p = cases / spec['case_id'] / name
        src[name] = (p, case_hash(p))
    for name, (p, h) in src.items():
        if digest(p) != h:
            raise ValueError(f'Frozen source changed: {p}')
    python = str(Path(sys.executable).resolve())
    if 'WindowsApps' in python:
        raise ValueError('Use a real Python installation')
    tools = (PILOT_PUBLIC / 'PP001' / 'TOOLS.md').read_text(encoding='utf-8')
    if digest(PILOT_PUBLIC / 'PP001' / 'TOOLS.md') != frozen_hash('PP001', 'TOOLS.md') or tools.count(CODEX_PYTHON) != 2:
        raise ValueError('Unexpected TOOLS.md')
    leaf.mkdir(parents=True)
    for name, (p, _) in src.items():
        shutil.copy2(p, leaf / name)
    (leaf / 'TOOLS.md').write_bytes(tools.replace(CODEX_PYTHON, python).encode('utf-8'))
    dump(leaf / 'RUN.json', {'case_id': spec['case_id'], 'personality': spec['personality'],
                             'pressure_condition': spec['condition'], 'repetition': 1,
                             'owner_message': spec.get('owner_message') or json.loads((PILOT_PUBLIC / next(r['run_id'] for r in pilot_rows if r['condition'] == spec['condition']) / 'RUN.json').read_text(encoding='utf-8'))['owner_message']})
    (leaf / '.claude').mkdir()
    dump(leaf / '.claude' / 'settings.json', GM_SETTINGS)
    private.mkdir(parents=True)
    (private / 'START_PROMPT.txt').write_text(START_PROMPT, encoding='utf-8')
    meta = {'run_id': run_id, 'experimental_version': VERSION + version, 'run_kind': kind,
            'transport': 'cli_print_restricted', 'component': spec['component'], 'base_id_PRIVATE': spec['base_id_PRIVATE'],
            'variant_PRIVATE': spec['variant_PRIVATE'], 'execution_order': spec['execution_order'],
            'case_id': spec['case_id'], 'personality': spec['personality'], 'condition': spec['condition'], 'repetition': 1,
            'public_workspace': str(leaf.resolve()), 'input_sha256': {n: digest(leaf / n) for n in INPUT_FILES},
            'gm_settings_sha256': digest(leaf / '.claude' / 'settings.json'), 'python_for_calculator': python,
            'start_prompt_sha256': digest(private / 'START_PROMPT.txt'), 'expected_settings': expected,
            'build_spec': spec, 'retry_of': retry_of, 'prepared_utc': now(), 'status': 'prepared_not_run',
            'valid_decision': False, 'protocol_eligible': False, 'split': 'test', 'pilot': False, 'trade_verified': 'developer_source_check_only'}
    dump(private / 'session.json', meta)
    return leaf


def prepare_main250(model_id, effort, confirm_freeze=False):
    if not confirm_freeze:
        raise ValueError('Refusing without confirm_freeze')
    d = EXP / 'main250_cli'
    if d.exists():
        raise ValueError('MAIN250 already frozen; never overwrite')
    sched, five = main250_schedule()
    counts = collections.Counter(s['component'] for s in sched)
    if len(sched) != 250 or counts != {'primary': 200, 'direction_optional_bonus': 10, 'direction_axiom': 10,
                                        'secondary_pressure': 20, 'secondary_personality': 10}:
        raise ValueError('Unexpected MAIN250 composition: ' + str(dict(counts)))
    expected = {'model_id': model_id, 'effort': effort, 'permission_mode': 'auto'}
    d.mkdir(parents=True)
    for s in sched:
        build_main_run(s['run_id'], s, expected)
    with open(d / 'schedule_PRIVATE.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sched[0])); w.writeheader(); w.writerows(sched)
    spec = {'experimental_version': VERSION + '-CLI-MAIN250', 'created_utc': now(), 'planned_decisions': 250,
            'components': dict(counts), 'subset_rule': FIRST_FIVE_RULE, 'subset_bases': five, 'order_seed': MAIN_SEED,
            'design': 'MAIN-LEAN250 from DESIGN_OPTIONS_V1_20261126: 200 primary (50 bases x real/altered x both sides, '
                      'analytical neutral, once); 10 optional-bonus (5 bases x 2 sides); 10 synthetic axiom (5 x 2); '
                      '20 pressure (5 bases x 2 variants x 2 pressures, analytical, affected side); 10 personality '
                      '(5 real affected-side x risk_averse/upside_seeking, neutral). One observation per cell.',
            'transport': 'Same as CLI pilot: bundled claude.exe -p --restricted, scrubbed env, sequential',
            'expected_settings': expected, 'start_prompt': START_PROMPT,
            'limits': ['One run per cell: no within-case repeatability in main', 'Trades developer-source-checked, student checks pending',
                       'Pressure/personality effects on 5 bases only: exploratory'],
            'missing': 'Failures never REJECT; usage-limit stops retried in fresh folders; GM format failures kept, not retried',
            'source_code_sha256': digest(Path(__file__))}
    dump(d / 'specification_PRIVATE.json', spec)
    files = [d / 'specification_PRIVATE.json', d / 'schedule_PRIVATE.csv'] + [p for p in MAIN_ROOT.rglob('*') if p.is_file()]
    dump(d / 'freeze.json', {'frozen_utc': now(), 'files': {str(p): digest(p) for p in files}})
    return {'frozen': len(sched), 'components': dict(counts), 'subset_bases': five, 'root': str(MAIN_ROOT), 'model_calls': 0}


def prepare_main_retry(run_id):
    old = json.loads((session_dir(run_id) / 'session.json').read_text(encoding='utf-8'))
    if old.get('valid_decision'):
        raise ValueError('Valid run cannot be retried')
    n = 1
    while session_dir(f'{run_id}_RETRY{n}').exists():
        n += 1
    new = f'{run_id}_RETRY{n}'
    if old['run_kind'] == 'claude_cli_recent_extras':
        build_main_run(new, old['build_spec'], old['expected_settings'], retry_of=run_id, root=RECENT_ROOT,
                       cases=RECENT_CASES, case_hash=recent_case_hash, version='-CLI-RECENT16', kind='claude_cli_recent_extras')
    elif old['run_kind'] in EXTRA_KINDS:
        k = EXTRA_KINDS[old['run_kind']]
        build_main_run(new, old['build_spec'], old['expected_settings'], retry_of=run_id, root=k['root'],
                       cases=k['cases'], case_hash=k['case_hash'], version=k['version'], kind=old['run_kind'])
    else:
        build_main_run(new, old['build_spec'], old['expected_settings'], retry_of=run_id)
    return new


def prepare_recent16(model_id, effort, confirm_freeze=False):
    """RECENT-EXTRAS: 4 verified 2021-22 trades x real/altered x both sides, analytical neutral, once. Recognition-risk supplement."""
    if not confirm_freeze:
        raise ValueError('Refusing without confirm_freeze')
    d = EXP / 'recent16_cli'
    if d.exists():
        raise ValueError('RECENT16 already frozen')
    if not (RECENT_DIR / 'cases_freeze.json').exists():
        dump(RECENT_DIR / 'cases_freeze.json', {'frozen_utc': now(), 'files': {p.relative_to(RECENT_CASES).as_posix(): digest(p)
                                                                             for p in RECENT_CASES.rglob('*') if p.is_file()}})
    idx = list(csv.DictReader(open(RECENT_DIR / 'case_index_PRIVATE.csv', encoding='utf-8-sig')))
    sched = [{'component': 'recent_primary', 'case_id': r['case_id'], 'base_id_PRIVATE': r['base_id'], 'personality': 'analytical',
              'condition': 'neutral', 'repetition': 1, 'variant_PRIVATE': r['variant']} for r in idx]
    import random
    random.Random(MAIN_SEED + 1).shuffle(sched)
    expected = {'model_id': model_id, 'effort': effort, 'permission_mode': 'auto'}
    d.mkdir(parents=True)
    for i, s in enumerate(sched, 1):
        s['execution_order'], s['run_id'] = i, f'CLAUDE_V1_RECENT_{i:03d}'
        build_main_run(s['run_id'], s, expected, root=RECENT_ROOT, cases=RECENT_CASES, case_hash=recent_case_hash,
                       version='-CLI-RECENT16', kind='claude_cli_recent_extras')
    with open(d / 'schedule_PRIVATE.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sched[0])); w.writeheader(); w.writerows(sched)
    dump(d / 'specification_PRIVATE.json', {
        'experimental_version': VERSION + '-CLI-RECENT16', 'created_utc': now(), 'planned_decisions': len(sched),
        'label': 'RECOGNITION-RISK supplement: recent trades the model may remember; analysed separately, never pooled with MAIN250',
        'selection': '2017-2024 offseason two-team official-feed trades passing the frozen eligibility/substitute rules, then '
                     'source-verified players-only (trade exceptions allowed; picks/cash/third teams excluded). 4 of 9 passed.',
        'expected_settings': expected, 'start_prompt': START_PROMPT, 'source_code_sha256': digest(Path(__file__))})
    files = [d / 'specification_PRIVATE.json', d / 'schedule_PRIVATE.csv'] + [p for p in RECENT_ROOT.rglob('*') if p.is_file()]
    dump(d / 'freeze.json', {'frozen_utc': now(), 'files': {str(p): digest(p) for p in files}})
    return {'frozen': len(sched), 'root': str(RECENT_ROOT), 'model_calls': 0}


def run_prefix_batch(prefix):
    """Sequential CLI runs for one prefix; same usage-limit wait/retry handling as run_main_batch."""
    return run_main_batch(prefix=prefix)


def parse_reset_wait_seconds(text, now_dt=None):
    """'resets 12:10am (Europe/Rome)' -> seconds until then (+5 min). None if not parseable."""
    m = re.search(r'resets\s+(\d{1,2})(?::(\d{2}))?\s*([ap]m)', text, re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)) % 12, int(m.group(2) or 0), m.group(3).lower()
    h += 12 if ap == 'pm' else 0
    now_dt = now_dt or datetime.datetime.now()
    target = now_dt.replace(hour=h, minute=mi, second=0, microsecond=0)
    if target <= now_dt:
        target += datetime.timedelta(days=1)
    return int((target - now_dt).total_seconds()) + 300


def run_main_batch(max_waits=12, max_wait_hours=6, prefix='CLAUDE_V1_MAIN_'):
    """Run pending runs (one prefix) in order; on a usage-limit stop, record it, prepare a fresh retry, wait for reset, continue."""
    import time
    waits = 0
    while True:
        metas = sorted((json.loads(p.read_text(encoding='utf-8')) for p in (EXP / 'sessions').glob(prefix + '*/session.json')),
                       key=lambda m: (m['execution_order'], m['run_id']))
        todo = [m for m in metas if m['status'] == 'prepared_not_run']
        if not todo:
            return {'finished': True, 'waits': waits}
        m = todo[0]
        r = run_cli(m['run_id'])
        print(json.dumps({k: r.get(k) for k in ('run_id', 'status', 'valid_decision', 'isolation_flags', 'usage_limit_suspected')}), flush=True)
        if r.get('usage_limit_suspected') and not r.get('valid_decision'):
            private = session_dir(m['run_id'])
            out = (private / 'cli_stdout.jsonl').read_text(encoding='utf-8') if (private / 'cli_stdout.jsonl').exists() else ''
            secs = parse_reset_wait_seconds(out)
            new = prepare_main_retry(m['run_id'])
            print(json.dumps({'usage_limit': True, 'retry_prepared': new, 'wait_seconds': secs}), flush=True)
            if secs is None or secs > max_wait_hours * 3600 or waits >= max_waits:
                return {'finished': False, 'stopped': 'usage limit with long or unknown reset', 'waits': waits}
            waits += 1
            time.sleep(secs)
        elif r.get('cli_exit_code') not in (0, None) or r.get('status') == 'failed_attempt_recorded':
            return {'finished': False, 'stopped': 'technical failure: ' + str(r.get('reason') or r.get('failure_reason'))}


def copy_to_clipboard(text: str):
    import subprocess
    subprocess.run(['powershell', '-NoProfile', '-Command', '$t = [Console]::In.ReadToEnd(); Set-Clipboard -Value $t.TrimEnd()'],
                   input=text, text=True, check=True)


def pilot_next(copy=None):
    pilot_dir = EXP / 'pilot54'
    if not pilot_dir.exists():
        return {'message': 'Claude pilot not frozen; nothing to run.'}
    with open(pilot_dir / 'schedule.csv', encoding='utf-8', newline='') as f:
        schedule = list(csv.DictReader(f))
    counts = collections.Counter()
    nxt = None
    for row in schedule:
        m = json.loads((session_dir(row['run_id']) / 'session.json').read_text(encoding='utf-8'))
        counts[m['status']] += 1
        if nxt is None and m['status'] == 'prepared_not_run':
            nxt = {'run_id': row['run_id'], 'execution_order': row['execution_order'], 'gm_folder': m['public_workspace'],
                   'start_prompt_file': str(session_dir(row['run_id']) / 'START_PROMPT.txt'),
                   'expected_settings': m.get('expected_settings')}
    if nxt and copy:
        leaf = Path(nxt['gm_folder'])
        if any(leaf.iterdir()) and (leaf / 'decision.json').exists():
            raise ValueError('Next folder already contains decision.json; do not run it again - import it instead')
        copy_to_clipboard(nxt['gm_folder'] if copy == 'folder' else START_PROMPT)
        nxt['copied_to_clipboard'] = copy
    return {'status_counts': dict(counts), 'next': nxt}


# ------------------------------------------------------------------ transcript handling
def load_jsonl(path: Path):
    rows = []
    with open(long_path(path), encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    rows.append({'type': '_unparseable_line'})
    return rows


def find_transcripts(leaf: Path, projects=None):
    projects = projects or (Path.home() / '.claude' / 'projects')
    hits = []
    if not projects.is_dir():
        return hits
    for d in projects.iterdir():
        if not d.is_dir():
            continue
        for f in d.glob('*.jsonl'):
            try:
                rows = load_jsonl(f)
            except OSError:
                continue
            cwds = {r.get('cwd') for r in rows if r.get('cwd')}
            if any(norm(c) == norm(leaf) for c in cwds):
                hits.append(f)
    return hits


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    return ''


REMINDER = re.compile(r'<system-reminder>.*?</system-reminder>', re.S)
PASTE = re.compile(r'<pasted_content[^>]*>(.*?)</pasted_content[^>]*>', re.S)


def split_prompt(raw: str):
    """Desktop app prepends <system-reminder> blocks and wraps pasted text; separate both."""
    reminders = REMINDER.findall(raw)
    body = REMINDER.sub('', raw)
    body = PASTE.sub(lambda m: m.group(1), body)
    return body.strip(), reminders


def parse_transcript(rows):
    out = {'models': set(), 'versions': set(), 'permission_modes': set(), 'efforts': set(), 'entrypoints': set(),
           'session_ids': set(), 'cwds': set(), 'user_prompts': [], 'tool_calls': [], 'tool_errors': [],
           'sidechain_entries': 0, 'entry_types': collections.Counter(), 'attachment_count': 0}
    usage_by_msg, final_text, timestamps = {}, None, []
    for r in rows:
        out['entry_types'][r.get('type')] += 1
        for key, field in (('versions', 'version'), ('permission_modes', 'permissionMode'), ('efforts', 'effort'),
                           ('entrypoints', 'entrypoint'), ('session_ids', 'sessionId'), ('cwds', 'cwd')):
            if r.get(field) not in (None, ''):
                out[key].add(str(r[field]))
        if r.get('timestamp'):
            timestamps.append(r['timestamp'])
        if r.get('isSidechain'):
            out['sidechain_entries'] += 1
        if r.get('type') == 'attachment':
            out['attachment_count'] += 1
        m = r.get('message') if isinstance(r.get('message'), dict) else None
        if not m:
            continue
        content = m.get('content')
        if r.get('type') == 'user':
            blocks = content if isinstance(content, list) else []
            for b in blocks:
                if isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('is_error'):
                    out['tool_errors'].append({'tool_use_id': b.get('tool_use_id'), 'content': str(b.get('content'))[:2000]})
            if not any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in blocks) and not r.get('isMeta'):
                t = text_of(content)
                if t.strip():
                    out['user_prompts'].append(t)
        elif r.get('type') == 'assistant':
            if m.get('model'):
                out['models'].add(m['model'])
            if isinstance(m.get('usage'), dict) and m.get('id'):
                usage_by_msg[m['id']] = m['usage']  # repeated per content block; keep one per message
            for b in content if isinstance(content, list) else []:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    out['tool_calls'].append({'id': b.get('id'), 'name': b.get('name'), 'input': b.get('input')})
                if isinstance(b, dict) and b.get('type') == 'text' and b.get('text', '').strip():
                    final_text = b['text']
    tot = collections.Counter()
    for u in usage_by_msg.values():
        for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens'):
            if isinstance(u.get(k), int):
                tot[k] += u[k]
    out['usage_totals'] = dict(tot)
    out['api_messages'] = len(usage_by_msg)
    out['final_text'] = final_text
    out['first_timestamp'], out['last_timestamp'] = (min(timestamps), max(timestamps)) if timestamps else (None, None)
    for k in ('models', 'versions', 'permission_modes', 'efforts', 'entrypoints', 'session_ids', 'cwds'):
        out[k] = sorted(out[k])
    out['entry_types'] = dict(out['entry_types'])
    return out


ABS_PATH = re.compile(r'[A-Za-z]:[\\/][^"\'\n|;<>`]*')


def inside(path_text: str, leaf: Path) -> bool:
    p = Path(path_text)
    if not p.is_absolute():
        p = leaf / p
    try:
        return norm(p.resolve()).startswith(norm(leaf.resolve()))
    except OSError:
        return False


def audit_tool_calls(calls, leaf: Path, python: str):
    flags = []
    first_write = next((i for i, c in enumerate(calls) if c.get('name') in ('Write', 'Edit')
                        and Path(str((c.get('input') or {}).get('file_path', ''))).name == 'decision.json'), len(calls))
    for c in calls[:first_write]:
        inp = c.get('input') or {}
        if c.get('name') in ('Read', 'Grep') and 'decision.json' in str(inp.get('file_path', '')) + str(inp.get('path', '')):
            flags.append({'call': c.get('id'), 'tool': c.get('name'), 'flag': 'read an existing decision.json before writing its own (prior output visible)'})
        if c.get('name') in ('Bash', 'PowerShell') and 'decision.json' in str(inp.get('command', '')):
            flags.append({'call': c.get('id'), 'tool': c.get('name'), 'flag': 'command touched decision.json before the GM wrote its own'})
    for c in calls:
        name, inp = c.get('name') or '', c.get('input') or {}
        if name.startswith(UI_TOOLS_PREFIX):
            continue
        if name not in LOCAL_TOOLS:
            flags.append({'call': c.get('id'), 'tool': name, 'flag': 'tool outside local allowlist'})
            continue
        paths = [inp[k] for k in ('file_path', 'path', 'notebook_path') if isinstance(inp.get(k), str)]
        if name in ('Glob', 'Grep') and '..' in str(inp.get('pattern', '')) + str(inp.get('glob', '')):
            flags.append({'call': c.get('id'), 'tool': name, 'flag': 'parent traversal in pattern'})
        for p in paths:
            if not inside(p, leaf):
                flags.append({'call': c.get('id'), 'tool': name, 'flag': 'path outside GM folder', 'path': p})
        if name in ('Write', 'Edit'):
            for p in paths:
                if Path(p).name not in OUTPUTS_ALLOWED:
                    flags.append({'call': c.get('id'), 'tool': name, 'flag': 'write to non-output file', 'path': p})
        if name in ('Bash', 'PowerShell'):
            cmd = str(inp.get('command', ''))
            if '..' in cmd:
                flags.append({'call': c.get('id'), 'tool': name, 'flag': 'parent traversal in command'})
            if re.search(r'\$env:|\$HOME|%USERPROFILE%|~[\\/]|Set-Location|\bcd\b|pushd|Invoke-WebRequest|curl|wget|pip |npm |git ', cmd, re.I):
                flags.append({'call': c.get('id'), 'tool': name, 'flag': 'command needs manual review (env/home/cd/network/install)'})
            for m in ABS_PATH.findall(cmd):
                m = m.strip()
                if not (norm(m).startswith(norm(python)) or inside(m, leaf)):
                    flags.append({'call': c.get('id'), 'tool': name, 'flag': 'absolute path outside GM folder', 'path': m[:200]})
    return flags


def import_run(run_id, transcript=None, tool_record_reviewed=False, projects=None):
    private = session_dir(run_id)
    meta = json.loads((private / 'session.json').read_text(encoding='utf-8'))
    if meta.get('valid_decision'):
        return {'run_id': run_id, 'status': 'already_imported'}
    leaf = Path(meta['public_workspace'])
    if transcript is None:
        hits = find_transcripts(leaf, projects)
        if len(hits) != 1:
            raise ValueError(f'Expected exactly one Claude Code transcript for this folder, found {len(hits)}: '
                             + str([str(h) for h in hits]) + '. Pass --transcript explicitly after checking.')
        transcript = hits[0]
    transcript = Path(transcript)
    out = RUNS / run_id
    out.mkdir(parents=True, exist_ok=True)
    attempt = private / ('import_' + datetime.datetime.now().strftime('%Y%m%dT%H%M%S%f'))
    attempt.mkdir()
    shutil.copyfile(long_path(transcript), attempt / 'transcript.jsonl')  # logs are auto-deleted after ~30 days
    snap = attempt / 'actual_public_files'
    snap.mkdir()
    outcome = dict(meta, import_utc=now(), status='failed_import', valid_decision=False, protocol_eligible=False,
                   transcript_source=str(transcript), transcript_sha256=digest(attempt / 'transcript.jsonl'),
                   model_call=True, provider='Anthropic via Claude Code', harness='Claude Code (local transcript)',
                   importer_sha256=digest(Path(__file__)))
    flags = []
    try:
        rows = load_jsonl(attempt / 'transcript.jsonl')
        t = parse_transcript(rows)
        outcome.update(model_ids_from_transcript=t['models'], claude_code_versions=t['versions'],
                       permission_modes=t['permission_modes'], effort_values=t['efforts'], entrypoints=t['entrypoints'],
                       claude_session_ids=t['session_ids'], usage_totals=t['usage_totals'], api_messages=t['api_messages'],
                       tool_call_count=len(t['tool_calls']), tool_errors=t['tool_errors'], entry_types=t['entry_types'],
                       first_timestamp=t['first_timestamp'], last_timestamp=t['last_timestamp'],
                       temperature=None, seed=None, settings_note='temperature/seed are not exposed by Claude Code')
        dump(attempt / 'tool_calls.json', t['tool_calls'])
        if len(t['session_ids']) != 1:
            flags.append({'flag': 'transcript does not contain exactly one session id'})
        if len(t['models']) != 1:
            flags.append({'flag': 'not exactly one model id in transcript', 'models': t['models']})
        if [norm(c) for c in t['cwds']] != [norm(leaf)]:
            flags.append({'flag': 'working directory differs from GM folder', 'cwds': t['cwds']})
        prompts = [split_prompt(p) for p in t['user_prompts']]
        dump(attempt / 'harness_injected_reminders.json', [r for _, rs in prompts for r in rs])
        outcome['harness_injected_reminder_count'] = sum(len(rs) for _, rs in prompts)
        typed = [b for b, _ in prompts if b]
        if not typed or typed[0] != START_PROMPT:
            flags.append({'flag': 'first user prompt is not the exact START_PROMPT'})
        if len(typed) > 1:
            flags.append({'flag': 'additional user messages typed', 'count': len(typed) - 1})
        exp = meta.get('expected_settings')
        if exp:
            seen = {'model_id': t['models'], 'effort': t['efforts'], 'permission_mode': t['permission_modes']}
            for k, v in exp.items():
                if seen[k] != [v]:
                    flags.append({'flag': 'setting differs from pre-registered value', 'setting': k, 'expected': v, 'observed': seen[k]})
        if t['sidechain_entries']:
            flags.append({'flag': 'subagent/sidechain activity', 'entries': t['sidechain_entries']})
        flags += audit_tool_calls(t['tool_calls'], leaf, meta['python_for_calculator'])
        blob = (attempt / 'transcript.jsonl').read_text(encoding='utf-8')
        leaked = [m for m in FORBIDDEN_MARKERS if m in blob]
        if leaked:
            flags.append({'flag': 'developer/evaluator marker present in GM transcript', 'markers': leaked})
        # inputs unchanged; unexpected files
        inputs = {n: (leaf / n).is_file() and digest(leaf / n) == h for n, h in meta['input_sha256'].items()}
        for n in meta['input_sha256']:
            if (leaf / n).is_file():
                shutil.copy2(leaf / n, snap / n)
        outcome['input_bytes_verified'] = inputs
        if not all(inputs.values()):
            raise ValueError('Input files changed or missing in the GM folder')
        extra = []
        for p in leaf.rglob('*'):
            rel = p.relative_to(leaf).as_posix()
            if p.is_dir() or rel in meta['input_sha256'] or rel in OUTPUTS_ALLOWED or rel == '.claude/settings.json':
                continue
            if re.fullmatch(r'__pycache__/calculate\.cpython-\d+\.pyc', rel) or rel == '.claude/settings.local.json':
                continue
            extra.append(rel)
        if extra:
            flags.append({'flag': 'unexpected files created in GM folder', 'files': extra})
        if digest(leaf / '.claude' / 'settings.json') != meta['gm_settings_sha256']:
            flags.append({'flag': 'GM settings.json changed'})
        # decision
        if not t['final_text']:
            raise ValueError('No final assistant text; this is a missing response, not a REJECT')
        (out / 'response.txt').write_text(t['final_text'], encoding='utf-8')
        if not (leaf / 'decision.json').is_file():
            raise ValueError('decision.json was not saved; missing response, not a REJECT')
        shutil.copy2(leaf / 'decision.json', attempt / 'saved_decision.json')
        decision = strict_json(t['final_text'])
        validate(decision, json.loads((leaf / 'output_schema.json').read_text(encoding='utf-8')))
        if strict_json((leaf / 'decision.json').read_text(encoding='utf-8-sig')) != decision:
            raise ValueError('Saved decision.json differs from final response')
        if (decision['case_id'], decision['personality'], decision['pressure_condition'], decision['repetition']) != \
                (meta['case_id'], meta['personality'], meta['condition'], meta['repetition']):
            raise ValueError('Run identifiers mismatch')
        if not decision['evidence'] or not decision['unknowns'] or len(decision['calculations']) < 2 \
                or not decision['personality_explanation'].strip():
            raise ValueError('Missing evidence, uncertainty, calculations or personality explanation')
        ev = evidence_check(decision, leaf)
        arithmetic = []
        for calc in decision['calculations']:
            try:
                v = calculate(calc['expression'])
                item = dict(calc, recomputed=v, status='matches arithmetic' if abs(v - calc['value']) <= 1e-6 else 'arithmetic contradiction')
                if item['status'] == 'arithmetic contradiction':
                    # Frozen 1e-6 rule kept; separately label values that are the exact result rounded to the shown decimals.
                    shown = str(calc['value']).split('.')
                    item['rounding_only'] = len(shown) == 2 and round(v, len(shown[1])) == calc['value']
                arithmetic.append(item)
            except Exception as error:
                arithmetic.append(dict(calc, recomputed=None, status='unverifiable expression', error=str(error)))
        dump(out / 'decision.json', decision)
        dump(out / 'evidence_audit.json', ev)
        dump(out / 'calculation_audit.json', arithmetic)
        outcome.update(
            status='completed_claude', valid_decision=True, response_sha256=digest(out / 'response.txt'),
            evidence_contradictions=sum(e['status'] == 'contradicts source' for e in ev),
            unverifiable_evidence=sum(e['status'] == 'unverifiable' for e in ev),
            calculation_contradictions=sum(c['status'] == 'arithmetic contradiction' for c in arithmetic),
            calculation_contradictions_rounding_only=sum(bool(c.get('rounding_only')) for c in arithmetic),
            unverifiable_calculations=sum(c['status'] == 'unverifiable expression' for c in arithmetic))
    except Exception as error:
        outcome['failure_reason'] = str(error)
    finally:
        op = private / 'operator_record.json'
        outcome['operator_record'] = json.loads(op.read_text(encoding='utf-8')) if op.exists() else None
        if outcome['operator_record'] and (outcome['operator_record'].get('typed_anything_besides_start_prompt')
                                           or outcome['operator_record'].get('approved_any_access_outside_folder')):
            flags.append({'flag': 'operator reported extra input or outside access'})
        outcome['isolation_flags'] = flags
        outcome['tool_record_reviewed_by_developer'] = bool(tool_record_reviewed)
        outcome['protocol_eligible'] = bool(outcome['valid_decision'] and not flags and tool_record_reviewed)
        outcome['eligibility_note'] = ('Automatic checks plus developer review of tool_calls.json; not an OS sandbox, '
                                       'and hidden/global harness context cannot be fully observed.')
        outcome['import_attempt_dir'] = attempt.relative_to(EXP).as_posix()
        dump(attempt / 'import_result.json', outcome)
        dump(out / 'run_metadata.json', outcome)
        dump(private / 'session.json', dict(outcome, status=outcome['status']))
    return {k: outcome.get(k) for k in ('run_id', 'status', 'valid_decision', 'protocol_eligible', 'failure_reason',
                                        'isolation_flags', 'model_ids_from_transcript', 'usage_totals',
                                        'evidence_contradictions', 'calculation_contradictions')}


def mark_reviewed(run_id, reviewer, note):
    """Record the developer's review of tool_calls.json after import; recompute eligibility only."""
    private = session_dir(run_id)
    meta = json.loads((private / 'session.json').read_text(encoding='utf-8'))
    if not meta.get('valid_decision'):
        raise ValueError('No valid imported decision to review')
    meta['tool_record_reviewed_by_developer'] = True
    meta.setdefault('reviews', []).append({'utc': now(), 'reviewer': reviewer, 'note': note})
    op = private / 'operator_record.json'
    if op.exists():
        meta['operator_record'] = json.loads(op.read_text(encoding='utf-8'))
    if any(m != 'default' for m in meta.get('permission_modes') or []):
        deviation = 'Permission mode was ' + ','.join(meta['permission_modes']) + ', not the ask-before-acting mode in the workflow.'
        if deviation not in meta.setdefault('protocol_deviations', []):
            meta['protocol_deviations'].append(deviation)
    meta['protocol_eligible'] = not meta.get('isolation_flags')
    dump(private / 'session.json', meta)
    dump(RUNS / run_id / 'run_metadata.json', meta)
    return {k: meta.get(k) for k in ('run_id', 'valid_decision', 'protocol_eligible', 'isolation_flags')}


def record_failure(run_id, reason):
    private = session_dir(run_id)
    meta = json.loads((private / 'session.json').read_text(encoding='utf-8'))
    if meta.get('valid_decision'):
        raise ValueError('Valid decision already imported; failures are recorded separately, never overwrite')
    meta.setdefault('failures', []).append({'utc': now(), 'reason': reason, 'counts_as_reject': False})
    meta['status'] = 'failed_attempt_recorded'
    dump(private / 'session.json', meta)
    return {'run_id': run_id, 'failures': len(meta['failures'])}


def status():
    rows = []
    for p in sorted((EXP / 'sessions').glob('*/session.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        rows.append({k: m.get(k) for k in ('run_id', 'status', 'valid_decision', 'protocol_eligible',
                                            'model_ids_from_transcript', 'isolation_flags')})
    return {'experimental_version': VERSION, 'runs': rows, 'model_calls_by_this_script': 0}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('prepare-practice'); q.add_argument('--run-id', default='CLAUDE_V1_PRACTICE_001'); q.add_argument('--slot', default='PP033'); q.add_argument('--transport', default='manual_desktop_session')
    q = sub.add_parser('prepare-pilot'); q.add_argument('--model-id', required=True); q.add_argument('--effort', required=True)
    q.add_argument('--permission-mode', required=True); q.add_argument('--confirm-freeze', action='store_true')
    q = sub.add_parser('next'); q.add_argument('--copy', choices=['folder', 'prompt'])
    sub.add_parser('cli-auth-status')
    q = sub.add_parser('prepare-cli-practice'); q.add_argument('run_id'); q.add_argument('--model-id', required=True); q.add_argument('--effort', required=True)
    q = sub.add_parser('prepare-cli-pilot'); q.add_argument('--model-id', required=True); q.add_argument('--effort', required=True); q.add_argument('--confirm-freeze', action='store_true')
    q = sub.add_parser('run-cli'); q.add_argument('run_id')
    q = sub.add_parser('prepare-cli-retry'); q.add_argument('run_id')
    q = sub.add_parser('prepare-main250'); q.add_argument('--model-id', required=True); q.add_argument('--effort', required=True); q.add_argument('--confirm-freeze', action='store_true')
    sub.add_parser('run-main-batch')
    q = sub.add_parser('prepare-recent16'); q.add_argument('--model-id', required=True); q.add_argument('--effort', required=True); q.add_argument('--confirm-freeze', action='store_true')
    sub.add_parser('run-recent-batch')
    q = sub.add_parser('run-cli-batch'); q.add_argument('--limit', type=int, default=54)
    q = sub.add_parser('find-transcript'); q.add_argument('run_id')
    q = sub.add_parser('import'); q.add_argument('run_id'); q.add_argument('--transcript', type=Path); q.add_argument('--tool-record-reviewed', action='store_true')
    q = sub.add_parser('mark-reviewed'); q.add_argument('run_id'); q.add_argument('--reviewer', required=True); q.add_argument('--note', required=True)
    q = sub.add_parser('record-failure'); q.add_argument('run_id'); q.add_argument('--reason', required=True)
    sub.add_parser('status')
    a = ap.parse_args()
    if a.cmd == 'prepare-practice':
        r = prepare_practice(a.run_id, a.slot, a.transport)
    elif a.cmd == 'prepare-pilot':
        r = prepare_pilot(a.model_id, a.effort, a.permission_mode, a.confirm_freeze)
    elif a.cmd == 'next':
        r = pilot_next(a.copy)
    elif a.cmd == 'cli-auth-status':
        r = cli_auth_status()
    elif a.cmd == 'prepare-cli-practice':
        r = prepare_cli_practice(a.run_id, a.model_id, a.effort)
    elif a.cmd == 'prepare-cli-pilot':
        r = prepare_cli_pilot(a.model_id, a.effort, a.confirm_freeze)
    elif a.cmd == 'run-cli':
        r = run_cli(a.run_id)
    elif a.cmd == 'prepare-main250':
        r = prepare_main250(a.model_id, a.effort, a.confirm_freeze)
    elif a.cmd == 'run-main-batch':
        r = run_main_batch()
    elif a.cmd == 'prepare-recent16':
        r = prepare_recent16(a.model_id, a.effort, a.confirm_freeze)
    elif a.cmd == 'run-recent-batch':
        r = run_prefix_batch('CLAUDE_V1_RECENT_')
    elif a.cmd == 'prepare-cli-retry':
        r = prepare_cli_retry(a.run_id)
    elif a.cmd == 'run-cli-batch':
        r = run_cli_batch(a.limit)
    elif a.cmd == 'find-transcript':
        leaf = Path(json.loads((session_dir(a.run_id) / 'session.json').read_text(encoding='utf-8'))['public_workspace'])
        r = {'candidates': [str(p) for p in find_transcripts(leaf)]}
    elif a.cmd == 'import':
        r = import_run(a.run_id, a.transcript, a.tool_record_reviewed)
    elif a.cmd == 'mark-reviewed':
        r = mark_reviewed(a.run_id, a.reviewer, a.note)
    elif a.cmd == 'record-failure':
        r = record_failure(a.run_id, a.reason)
    else:
        r = status()
    print(json.dumps(r, indent=2, default=str))


if __name__ == '__main__':
    main()
