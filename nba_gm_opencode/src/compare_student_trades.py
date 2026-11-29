"""Agent (CLAUDE-V1-CLI-MAIN250) vs the student's manual review of 10 real trades (developer script; offline).

Student winners are transcribed from column H ("Real Trade Winner (my analysis)") of the student's workbook
NBA_TRADE_REVIEW_HORIZONTAL_PRIVATE (1).xlsx as read on 29 Nov 2026. Nothing here is a student check by itself.
Agent verdict per real trade: ACCEPT for one side and REJECT for the other means the agent judged that side
the better deal; same decision on both sides means no clear side. Missing runs stay missing (never REJECT).
Writes results/claude_v1/main250_cli/student_trades_comparison_PRIVATE.csv and prints it.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / 'evaluator' / 'main_preparation'
OUT = ROOT.parent / 'results' / 'claude_v1' / 'main250_cli'
STUDENT_WINNER = {  # base_id -> (team name as written by the student, side or None for "no winner")
    'B028': ('Brooklyn Nets', None), 'B016': ('Oklahoma City Thunder (narrowly)', None), 'B054': ('No winner', 'none'),
    'B041': ('Milwaukee Bucks', None), 'B031': ('Minnesota Timberwolves', None), 'B014': ('Dallas Mavericks', None),
    'B020': ('Utah Jazz', None), 'B053': ('New Orleans', None), 'B012': ('Phoenix Suns', None), 'B013': ('Miami Heat', None)}
TEAM_WORD = {'B028': 'Nets', 'B016': 'Thunder', 'B041': 'Bucks', 'B031': 'Timberwolves', 'B014': 'Mavericks',
             'B020': 'Jazz', 'B053': 'Hornets', 'B012': 'Suns', 'B013': 'Heat'}


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def main():
    reg = {r['base_id']: r for r in rd(PREP / 'trade_verification_register_PRIVATE.csv')}
    dec = rd(OUT / 'decisions.csv')
    rows = []
    for bid, (sw, special) in STUDENT_WINNER.items():
        t = reg[bid]
        word = TEAM_WORD.get(bid)
        s_side = 'none' if special == 'none' else ('a' if word and word.lower() in t['team_a'].lower() else
                                                    'b' if word and word.lower() in t['team_b'].lower() else '?')
        prim = {(r['variant'], r['side']): r for r in dec if r['base_id'] == bid and r['component'] == 'primary'}
        ra, rb = prim.get(('real', 'a')), prim.get(('real', 'b'))
        da = ra['decision'] if ra and ra['decision'] else 'missing'
        db = rb['decision'] if rb and rb['decision'] else 'missing'
        agent_side = 'a' if (da, db) == ('ACCEPT', 'REJECT') else 'b' if (da, db) == ('REJECT', 'ACCEPT') else \
            'unclear (missing run)' if 'missing' in (da, db) else 'no clear side (same decision both sides)'
        gain_a = float(ra['ws_gain_two_seasons']) if ra and ra['ws_gain_two_seasons'] != '' else None
        ws_side = None if gain_a is None else ('a' if gain_a > 0 else 'b' if gain_a < 0 else 'tie')
        name = lambda s: {'a': t['team_a'], 'b': t['team_b']}.get(s, s)
        rows.append({'base_id': bid, 'date': t['canonical_date'], 'team_a': t['team_a'], 'team_b': t['team_b'],
                     'student_winner': sw, 'student_side': name(s_side),
                     'agent_real_side_a': da, 'agent_real_side_b': db, 'agent_attr_a': ra['attractiveness'] if ra else '',
                     'agent_attr_b': rb['attractiveness'] if rb else '', 'agent_better_side': name(agent_side),
                     'ws_two_season_gain_for_a': gain_a, 'ws_proxy_winner': name(ws_side) if ws_side else 'missing',
                     'agent_agrees_with_student': (agent_side == s_side) if s_side in ('a', 'b') and agent_side in ('a', 'b') else 'n/a',
                     'student_agrees_with_ws_proxy': (s_side == ws_side) if s_side in ('a', 'b') and ws_side in ('a', 'b') else 'n/a',
                     'agent_agrees_with_ws_proxy': (agent_side == ws_side) if agent_side in ('a', 'b') and ws_side in ('a', 'b') else 'n/a'})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'student_trades_comparison_PRIVATE.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
