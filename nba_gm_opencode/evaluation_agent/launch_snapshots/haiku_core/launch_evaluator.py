"""Start the EVALUATION AGENT as a fresh, logged Claude Code CLI session in its own workspace.

The session gets only: EVALUATOR.md (as CLAUDE.md, with the tool path filled in), gm_agent.json and one prompt.
It has no knowledge of this development conversation. Everything else it learns through evalkit.py output.
Usage: python launch_evaluator.py --suite NAME --gm-agent gm_agents/X.json [--model claude-opus-5-5] [--effort high]
"""
import argparse
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'src'))
import claude_experiment as ce  # noqa: E402
from evalkit import WORKSPACES  # noqa: E402

PROMPT = ('Evaluate the GM agent described in gm_agent.json. Follow CLAUDE.md exactly, step by step, using only '
          'the evalkit commands it lists. Finish only when REPORT.md exists in this folder and every number '
          'that check-report still lists is explained in it.')
TOOLS = 'Read,Glob,Grep,Write,Edit,PowerShell'
DENY = {'permissions': {'deny': ['WebFetch', 'WebSearch', 'Agent', 'Task', 'Skill', 'NotebookEdit']}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--suite', required=True)
    ap.add_argument('--gm-agent', required=True)
    ap.add_argument('--model', default='claude-opus-5-5')
    ap.add_argument('--effort', default='high')
    ap.add_argument('--timeout-hours', type=float, default=8)
    a = ap.parse_args()
    ws = WORKSPACES / a.suite
    if ws.exists():
        raise SystemExit(f'{ws} exists; never reuse an evaluator workspace')
    ws.mkdir(parents=True)
    text = (HERE / 'EVALUATOR.md').read_text(encoding='utf-8')
    text = text.replace('{PYTHON}', sys.executable).replace('{EVALKIT}', str(HERE / 'evalkit.py')).replace('{SUITE}', a.suite)
    (ws / 'CLAUDE.md').write_text(text, encoding='utf-8')
    shutil.copy2(HERE / a.gm_agent, ws / 'gm_agent.json')
    (ws / '.claude').mkdir()
    ce.dump(ws / '.claude' / 'settings.json', DENY)
    # Keep the exact code and instructions of this launch (evalkit v1 was not saved before it was edited).
    # Stored outside the evaluator's workspace, so the evaluator is not given the toolkit source.
    snap = HERE / 'launch_snapshots' / a.suite
    snap.mkdir(parents=True)
    hashes = {}
    for f in (HERE / 'evalkit.py', HERE / 'EVALUATOR.md', HERE / 'launch_evaluator.py', HERE / a.gm_agent, Path(ce.__file__)):
        shutil.copy2(f, snap / f.name)
        hashes[f.name] = ce.digest(f)
    ce.dump(snap / 'sha256.json', hashes)
    sid = str(uuid.uuid4())
    cmd = [str(ce.find_claude_exe()), '-p', PROMPT, '--model', a.model, '--effort', a.effort, '--permission-mode', 'auto',
           '--permission-prompts', 'none', '--tools', TOOLS, '--strict-mcp-config', '--disable-slash-commands',
           '--settings', json.dumps(DENY), '--output-format', 'stream-json', '--verbose', '--session-id', sid]
    env, removed = ce.clean_env()
    log = {'utc_start': ce.now(), 'session_id': sid, 'argv_without_prompt': [c for c in cmd if c != PROMPT], 'prompt': PROMPT,
           'evaluator_model': a.model, 'effort': a.effort, 'workspace': str(ws), 'scrubbed_env_var_names': removed}
    ce.dump(ws / 'launch.json', log)
    with open(ws / 'evaluator_stream.jsonl', 'w', encoding='utf-8') as out, open(ws / 'evaluator_stderr.txt', 'w', encoding='utf-8') as err:
        try:
            r = subprocess.run(cmd, cwd=str(ws), env=env, stdout=out, stderr=err, text=True, encoding='utf-8',
                               errors='replace', timeout=a.timeout_hours * 3600)
            log['exit_code'] = r.returncode
        except subprocess.TimeoutExpired:
            log['exit_code'] = None
            log['timed_out'] = True
    log['utc_end'] = ce.now()
    log['report_written'] = (ws / 'REPORT.md').exists()
    ce.dump(ws / 'launch.json', log)
    print(json.dumps({k: log.get(k) for k in ('exit_code', 'timed_out', 'report_written', 'workspace')}, indent=1))


if __name__ == '__main__':
    main()
