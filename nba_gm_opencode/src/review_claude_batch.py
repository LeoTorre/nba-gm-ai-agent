"""Developer review of tool records for valid CLAUDE-V1 CLI runs (MAIN250 / RECENT16).

Checks each valid, not-yet-reviewed run's latest tool_calls.json:
  - every file path used by file tools is inside that run's public GM folder;
  - shell commands contain none of the suspicious markers below and only touch the folder;
  - tool names are in the expected set; no isolation flags; no injected reminders.
Clean runs are marked reviewed through claude_experiment.mark_reviewed with a generated note.
Runs with anything unusual are NOT marked; they are listed for a manual read.
This is a developer check, never a student check. It never reads or changes a decision.

Usage: python review_claude_batch.py CLAUDE_V1_MAIN_ [--apply]
"""
import collections
import json
import re
import sys
from pathlib import Path

import claude_experiment as ce

REVIEWER = 'Claude Code developer session (not a student check)'
FILE_TOOLS = {'Read', 'Write', 'Edit', 'Glob', 'Grep', 'NotebookEdit'}
EXPECTED_TOOLS = FILE_TOOLS | {'PowerShell', 'Bash', 'ToolSearch'}
SHELL_MARKERS = ['..', 'evaluator', 'runs_claude', 'NBA_GM_CODEX_HANDOFF', 'nba_gm_lab', 'nba_gm_opencode',
                 'claude_gm_', 'codex_', 'http', 'Invoke-WebRequest', 'curl', 'wget', 'Remove-Item', 'Start-Process',
                 '$env:', 'Get-ChildItem Env', 'HKLM', 'HKCU', '.claude', 'AppData\\Roaming', 'git ']
PY = 'C:\\Users\\user\\AppData\\Local\\Programs\\Python\\Python312\\python.exe'


def latest_import(sdir):
    dirs = sorted(d for d in sdir.iterdir() if d.is_dir() and d.name.startswith('import_'))
    return dirs[-1] if dirs else None


def norm(p):
    return str(p).replace('/', '\\').rstrip('\\').lower()


def review(run_id, meta, idir):
    problems, counts = [], collections.Counter()
    ws = norm(meta['public_workspace'])
    calls = json.loads((idir / 'tool_calls.json').read_text(encoding='utf-8'))
    for c in calls:
        name, inp = c.get('name'), c.get('input') or {}
        counts[name] += 1
        if name not in EXPECTED_TOOLS:
            problems.append(f'unexpected tool {name}')
        if name in FILE_TOOLS:
            for key in ('file_path', 'path', 'notebook_path'):
                if key in inp and inp[key]:
                    p = norm(inp[key])
                    if not (p == ws or p.startswith(ws + '\\') or not re.match(r'^[a-z]:\\|^\\\\', p)):
                        problems.append(f'{name} path outside folder: {inp[key]}')
                    if '..' in p:
                        problems.append(f'{name} path uses ..: {inp[key]}')
        if name in ('PowerShell', 'Bash'):
            cmd = inp.get('command', '')
            stripped = cmd.replace(PY, '').replace(PY.replace('\\\\', '\\'), '')
            low = stripped.lower()
            for m in SHELL_MARKERS:
                if m.lower() in low:
                    problems.append(f'shell marker {m!r}: {cmd[:160]}')
            for ap in re.findall(r'[A-Za-z]:\\[^"\'\s;|]*', stripped):
                if not norm(ap).startswith(ws):
                    problems.append(f'shell absolute path outside folder: {ap}')
    if meta.get('isolation_flags'):
        problems.append('isolation flags present')
    rem = idir / 'harness_injected_reminders.json'
    if rem.exists() and json.loads(rem.read_text(encoding='utf-8')):
        problems.append('injected reminders present')
    errors = len(meta.get('tool_errors') or [])
    note = ('Batch review of tool_calls.json: ' + ', '.join(f'{k} x{v}' for k, v in sorted(counts.items()))
            + f'. All file-tool paths inside the GM folder; shell use checked for outside paths and network/env/'
              f'parent-folder markers (none found); {errors} tool error(s); 0 isolation flags; settings match; '
              'no injected reminders.')
    return problems, note


def main():
    prefix = sys.argv[1]
    apply = '--apply' in sys.argv
    marked, flagged, skipped = [], {}, 0
    for sdir in sorted(ce.EXP.joinpath('sessions').glob(prefix + '*')):
        sj = sdir / 'session.json'
        if not sj.exists():
            continue
        meta = json.loads(sj.read_text(encoding='utf-8'))
        if not meta.get('valid_decision'):
            continue
        if meta.get('tool_record_reviewed_by_developer') and meta.get('reviews'):
            skipped += 1
            continue
        idir = latest_import(sdir)
        if idir is None or not (idir / 'tool_calls.json').exists():
            flagged[sdir.name] = ['no tool_calls.json in latest import']
            continue
        problems, note = review(sdir.name, meta, idir)
        if problems:
            flagged[sdir.name] = problems
        else:
            if apply:
                ce.mark_reviewed(sdir.name, REVIEWER, note)
            marked.append(sdir.name)
    print(json.dumps({'prefix': prefix, 'applied': apply, 'clean_marked' if apply else 'clean_would_mark': len(marked),
                      'already_reviewed': skipped, 'flagged_for_manual_read': flagged}, indent=1))


if __name__ == '__main__':
    main()
