"""Build the clean submission repository folder from the development root (copy only; sources untouched).

Keeps the original relative layout (nba_gm_opencode/, nba_gm_lab/, results/) so the scripts still resolve
their paths. Excludes: bundled dependencies, tools, node_modules, evidence PDFs (copyrighted team media
guides; URLs and SHA-256 hashes stay in the registers), full conversation transcripts and CLI stream logs
(they contain account details), desktop-injected reminders, the stale nested copy and caches.
Usage: python build_submission_repo.py <target_dir>
"""
import json
import shutil
import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2]          # NBA_GM_CODEX_HANDOFF
PARENT = SRC_ROOT.parent                                 # BA INDIVIDUAL AI PROJECT
OPC = SRC_ROOT / 'nba_gm_opencode'
EXCLUDE_NAMES = {'transcript.jsonl', 'cli_stdout.jsonl', 'harness_injected_reminders.json', '__pycache__',
                 'node_modules', '.pytest_cache', 'actual_public_files', 'desktop.ini'}
EXCLUDE_SUFFIX = {'.pyc', '.pdf', '.RData', '.tgz', '.exe'}


def keep(p: Path):
    return not (set(p.parts) & EXCLUDE_NAMES) and p.suffix not in EXCLUDE_SUFFIX


def copy_tree(src: Path, dst: Path, skip_dirs=()):
    n = 0
    for f in src.rglob('*'):
        rel = f.relative_to(src)
        if not f.is_file() or not keep(rel) or (rel.parts and rel.parts[0] in skip_dirs):
            continue
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2('\\\\?\\' + str(f), '\\\\?\\' + str(out))
        n += 1
    return n


def copy_file(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return 1


def main():
    T = Path(sys.argv[1]).resolve()
    if T.exists() and any(T.iterdir()):
        raise SystemExit(f'{T} is not empty; refusing to overwrite')
    T.mkdir(parents=True, exist_ok=True)
    counts = {}
    # 1. GM agent definition (identical in every run folder except PROFILE.md and RUN.json)
    ex = PARENT / 'claude_gm_main_cli' / 'CLAUDE_V1_MAIN_0001'
    for name in ('CLAUDE.md', 'TOOLS.md', 'output_schema.json', 'calculate.py'):
        copy_file(ex / name, T / 'agent' / name)
    copy_file(ex / '.claude' / 'settings.json', T / 'agent' / '.claude' / 'settings.json')
    profiles, owners = {}, {}
    for d in (PARENT / 'claude_gm_main_cli').iterdir():
        run = json.loads((d / 'RUN.json').read_text(encoding='utf-8'))
        profiles.setdefault(run['personality'], d / 'PROFILE.md')
        owners.setdefault(run['pressure_condition'], run['owner_message'])
    for per, p in profiles.items():
        copy_file(p, T / 'agent' / 'profiles' / f'{per}.md')
    (T / 'agent' / 'owner_messages.json').write_text(json.dumps(owners, indent=2), encoding='utf-8')
    spec = json.loads((OPC / 'evaluator/claude_v1/main250_cli/specification_PRIVATE.json').read_text(encoding='utf-8'))
    (T / 'agent' / 'START_PROMPT.txt').write_text(spec['start_prompt'] + '\n', encoding='utf-8')
    counts['agent'] = copy_tree(ex, T / 'agent' / 'example_run_folder_MAIN_0001')
    counts['agent_legacy_opencode'] = copy_tree(OPC / 'gm_agent', T / 'agent' / 'legacy_opencode_version')
    # 2. Code and experiment records (original layout)
    for sub in ('src', 'cases', 'cases_recent_extras', 'main_experiment_PROPOSED', 'runs_claude_v1', 'runs',
                'gemini_experiment', 'gemini_model_switch', 'gemini_v2_20261125_flash_lite', 'gemini_v3_20261125_flash',
                'local_runs', 'gm_agent'):
        if (OPC / sub).exists():
            counts[f'nba_gm_opencode/{sub}'] = copy_tree(OPC / sub, T / 'nba_gm_opencode' / sub)
    for f in OPC.glob('*.txt'):
        copy_file(f, T / 'nba_gm_opencode' / f.name)
    counts['evaluator'] = copy_tree(OPC / 'evaluator', T / 'nba_gm_opencode' / 'evaluator')
    # 3. Data (raw is the dataset as downloaded, never edited)
    counts['nba_gm_lab'] = copy_tree(SRC_ROOT / 'nba_gm_lab', T / 'nba_gm_lab')
    for f in SRC_ROOT.glob('nba_gm_lab_*.py'):
        copy_file(f, T / 'nba_gm_opencode' / 'src' / 'data_pipeline' / f.name)
    # 4. Exact GM workspaces (what each agent run saw and saved)
    for g in ('claude_gm_practice', 'claude_gm_pilot_cli', 'claude_gm_main_cli', 'claude_gm_recent_cli'):
        counts[f'gm_workspaces/{g}'] = copy_tree(PARENT / g, T / 'gm_workspaces' / g)
    # 5. Results and the student's manual check workbook
    counts['results'] = copy_tree(SRC_ROOT / 'results', T / 'results')
    wb = Path.home() / 'Documents' / 'NBA_TRADE_REVIEW_HORIZONTAL_PRIVATE (1).xlsx'
    if wb.exists():
        copy_file(wb, T / 'results' / 'manual_checks' / 'STUDENT_TRADE_REVIEW_10_TRADES.xlsx')
    # 6. Development documentation (history, instructions to the development agents)
    for name in ('plan.md', 'mistakes.md', 'PROJECT_STATUS.md', 'CLAUDE.md', 'AGENTS.md', 'CLAUDE_MIGRATION_NOTES.md',
                 'CLAUDE_PILOT_PROTOCOL_PROPOSAL.md', 'CLAUDE_PRACTICE_WORKFLOW.md', 'CODEX_EXPERIMENT_WORKFLOW.md',
                 'GEMINI_WORKFLOW.md', 'GEMINI_MODEL_SWITCH.md', 'PERSONALITY_PILOT.md', 'FIRST_VERSION.md',
                 'IMPLEMENTATION_NOTES.md', 'REQUIREMENTS_CHECKLIST.md', 'START_HERE.md'):
        if (SRC_ROOT / name).exists():
            copy_file(SRC_ROOT / name, T / 'docs' / 'development_history' / name)
    print(json.dumps(counts, indent=1))


if __name__ == '__main__':
    main()
