"""POST-HOC sensitivity check for CLAUDE-V1-CLI-MAIN250 (developer script; offline; no model call).

The 21 GM format failures were excluded by the rule fixed before the run (final reply was not exactly
the JSON). In every one the GM had saved decision.json in its own folder. This script:
  1. confirms each saved decision.json is a valid ACCEPT/REJECT with an integer score, and that its
     decision and attractiveness equal the JSON printed in the GM's final reply (response.txt);
  2. re-runs the unchanged main analysis with those 21 saved decisions ADDED, writing to
     results/claude_v1/main250_cli/sensitivity_format_failures/.
The primary results are NOT replaced. The added decisions never went through the importer's evidence and
calculation checks, so the 'factual' block is removed from this sensitivity summary.
"""
import json
import re
from pathlib import Path

import analyze_claude_main250 as A

ROOT = A.ROOT
CANDIDATE_WS = [ROOT.parent / 'gm_workspaces' / 'claude_gm_main_cli',  # submission repository layout
                ROOT.parent.parent / 'claude_gm_main_cli']             # development layout
WS = next(p for p in CANDIDATE_WS if p.exists())
OUT = A.OUT / 'sensitivity_format_failures'


def reply_json(text):
    i, j = text.find('{'), text.rfind('}')
    return json.loads(text[i:j + 1])


def main():
    base_valid, attempts = A.load_valid()
    sched = A.rd(A.EXP / 'main250_cli' / 'schedule_PRIVATE.csv')
    missing = [r['run_id'] for r in sched if r['run_id'] not in base_valid]
    added, checks = {}, []
    for slot in missing:
        saved = json.loads((WS / slot / 'decision.json').read_text(encoding='utf-8'))
        reply = reply_json((ROOT / 'runs_claude_v1' / slot / 'response.txt').read_text(encoding='utf-8'))
        ok = (saved.get('decision') in ('ACCEPT', 'REJECT') and isinstance(saved.get('attractiveness'), int)
              and saved['decision'] == reply.get('decision') and saved['attractiveness'] == reply.get('attractiveness'))
        checks.append({'slot': slot, 'saved_decision': saved.get('decision'), 'saved_attractiveness': saved.get('attractiveness'),
                       'reply_matches_saved': ok})
        if ok:
            added[slot] = {'run_id': slot + ' (saved decision.json; format failure)', 'decision': saved['decision'],
                           'attractiveness': saved['attractiveness'], 'confidence': saved.get('confidence'),
                           'evidence_contradictions': 0, 'calc_non_rounding': 0}
    A.OUT = OUT
    A.load_valid = lambda: ({**base_valid, **added}, attempts)
    A.main()
    s = json.loads((OUT / 'summary.json').read_text(encoding='utf-8'))
    s.pop('factual', None)
    s['version'] = 'CLAUDE-V1-CLI-MAIN250 — POST-HOC SENSITIVITY: 21 format-failure decisions added from saved decision.json'
    s['added_from_saved_decision_json'] = len(added)
    s['added_checks'] = checks
    s['note'] = ('Post-hoc, decided after seeing the primary results. Primary analysis excludes these runs by the '
                 'pre-registered rule. Added decisions were not evidence/calculation-checked by the importer.')
    s['generated_by'] = 'nba_gm_opencode/src/sensitivity_format_failures.py'
    (OUT / 'summary.json').write_text(json.dumps(s, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
