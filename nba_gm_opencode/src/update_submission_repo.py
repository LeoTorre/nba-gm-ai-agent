"""Add the 1-2 Dec 2026 work (HARD120, NOISE20, disagreements, evaluation agent) to an EXISTING submission repo.

Copy only; development sources untouched. Same exclusions as build_submission_repo.py (transcripts, CLI stream logs,
injected reminders, caches, PDFs, executables), plus the evaluator's own stream log (evaluator_stream.jsonl), which
is a CLI transcript. Overwrites only files that it copies; never deletes anything in the repo.
Usage: python update_submission_repo.py <repo_dir>
"""
import json
import sys
from pathlib import Path

from build_submission_repo import EXCLUDE_NAMES, OPC, PARENT, SRC_ROOT, copy_tree

EXCLUDE_NAMES.add('evaluator_stream.jsonl')
# Removed from the repo on purpose (copyrighted media-guide extracts, old drafts) or kept out at the student's request.
# The 2 Dec update put the first five back by mistake; never copy them.
EXCLUDE_NAMES.update({'evidence', 'REPORT_DRAFT.md', 'REFLECTION_NOTES.md', 'RESULTS_DRAFT.md', 'VERIFICATION_PACK_PRIVATE.md', 'adapters',
                      'Knowledge-for-Agents-20595 (1).txt', 'Individual-AI-Project-Brief 1.txt', 'brief-page-1.png', 'theory-page-30.png'})


def main():
    T = Path(sys.argv[1]).resolve()
    if not (T / 'README.md').exists() or not (T / 'nba_gm_opencode').exists():
        raise SystemExit(f'{T} does not look like the submission repo')
    c = {}
    for sub in ('src', 'evaluation_agent', 'cases_hard_tests', 'runs_claude_v1', 'evaluator'):
        c[f'nba_gm_opencode/{sub}'] = copy_tree(OPC / sub, T / 'nba_gm_opencode' / sub)
    for g in ('claude_gm_hard_cli', 'claude_gm_noise_cli', 'claude_gm_eval_sonnet_core', 'claude_gm_eval_haiku_core'):
        c[f'gm_workspaces/{g}'] = copy_tree(PARENT / g, T / 'gm_workspaces' / g)
    for s in ('sonnet_core', 'haiku_core'):
        c[f'evaluation_agent_workspace/{s}'] = copy_tree(PARENT / 'claude_eval_agent' / s, T / 'gm_workspaces' / 'claude_eval_agent' / s)
    c['results'] = copy_tree(SRC_ROOT / 'results', T / 'results')
    # docs/development_history/ in the repo is edited separately (wording); it is no longer overwritten from here.
    print(json.dumps(c, indent=1))


if __name__ == '__main__':
    main()
