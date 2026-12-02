"""Where the agent and the 'trust last season' rule disagree (MAIN250, primary cases; offline; no model call).

For every valid primary decision that differs from the last-season baseline, record who matched the
two-season WS outcome, the size of the last-season WS gap, whether the agent sided with the 3-season-average
baseline, and simple case features (age, games trend, minutes, package size). Also counts which factors the
agent's own reasoning text mentions. Writes results/claude_v1/main250_cli/disagreements/.
"""
import collections
import csv
import json
import re
import statistics
from pathlib import Path

from local_gm import load_case

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / 'results' / 'claude_v1' / 'main250_cli' / 'disagreements'
CASES = ROOT / 'main_experiment_PROPOSED' / 'cases'
FACTORS = {'age': r'\bage\b|\bolder\b|\byounger\b|aging',
           'availability (games/minutes)': r'availability|\bgames\b|minutes',
           'trend / decline / growth': r'trend|declin|rising|rose|improv|regress',
           'small sample': r'small sample|sample',
           'role / usage': r'\brole\b|usage',
           'scenarios / uncertainty': r'scenario'}


def f(x):
    return float(x) if x not in ('', None) else None


def side_stats(rows, ids, cutoff):
    by = collections.defaultdict(dict)
    for r in rows:
        by[r['player_id']][int(r['season_end'])] = r
    latest = [by[p][cutoff] for p in ids]
    prev = [by[p].get(cutoff - 1) for p in ids]
    return {'ws_latest': round(sum(f(r['win_shares']) for r in latest), 2),
            'max_age': max(int(float(r['age'])) for r in latest),
            'games_latest': sum(int(float(r['games'])) for r in latest),
            'games_prev': sum(int(float(r['games'])) for r in prev if r),
            'minutes_latest': sum(int(float(r['minutes'])) for r in latest),
            'n_players': len(ids)}


def main():
    rows = list(csv.DictReader(open(ROOT.parent / 'results/claude_v1/main250_cli/decisions.csv', encoding='utf-8-sig')))
    prim = [r for r in rows if r['component'] == 'primary' and r['status'] == 'valid']
    out, mention = [], collections.Counter()
    for r in prim:
        if r['decision'] == r['baseline_last_season']:
            continue
        prop, hist, cutoff = load_case(CASES / r['case_id'])
        ids_in = [a['player_id'] for a in prop['incoming_assets'] if a.get('asset_type') == 'player']
        ids_out = [a['player_id'] for a in prop['outgoing_assets'] if a.get('asset_type') == 'player']
        si, so = side_stats(hist, ids_in, cutoff), side_stats(hist, ids_out, cutoff)
        run = next((p for p in sorted((ROOT / 'runs_claude_v1').glob(r['slot'] + '*'))
                    if (p / 'decision.json').exists()), None)
        text = json.loads((run / 'decision.json').read_text(encoding='utf-8')).get('reasoning', '') if run else ''
        hits = [k for k, rx in FACTORS.items() if re.search(rx, text, re.I)]
        mention.update(hits)
        out.append({'slot': r['slot'], 'base_id': r['base_id'], 'variant': r['variant'], 'side': r['side'],
                    'agent': r['decision'], 'attractiveness': r['attractiveness'], 'rule_last_season': r['baseline_last_season'],
                    'rule_mean3': r['baseline_mean3'], 'agent_sides_with_mean3': r['decision'] == r['baseline_mean3'],
                    'hindsight': r['hindsight_choice'], 'ws_gain_two_seasons': r['ws_gain_two_seasons'],
                    'winner': 'agent' if r['decision'] == r['hindsight_choice'] else 'rule',
                    'ws_gap_latest_in_minus_out': round(si['ws_latest'] - so['ws_latest'], 2),
                    'max_age_in': si['max_age'], 'max_age_out': so['max_age'],
                    'games_in_latest': si['games_latest'], 'games_in_prev': si['games_prev'],
                    'games_out_latest': so['games_latest'], 'games_out_prev': so['games_prev'],
                    'players_in': si['n_players'], 'players_out': so['n_players'],
                    'reasoning_mentions': '; '.join(hits)})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'disagreement_cases.csv', 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    agree = [r for r in prim if r['decision'] == r['baseline_last_season']]

    def summ(xs):
        return {'n': len(xs), 'agent_right': sum(x['winner'] == 'agent' for x in xs),
                'rule_right': sum(x['winner'] == 'rule' for x in xs),
                'agent_sides_with_mean3': sum(x['agent_sides_with_mean3'] for x in xs),
                'agent_accepts_where_rule_rejects': sum(x['agent'] == 'ACCEPT' for x in xs),
                'agent_rejects_where_rule_accepts': sum(x['agent'] == 'REJECT' for x in xs),
                'median_abs_latest_ws_gap': statistics.median(abs(x['ws_gap_latest_in_minus_out']) for x in xs) if xs else None,
                'median_attractiveness': statistics.median(int(x['attractiveness']) for x in xs) if xs else None}
    summary = {'primary_valid': len(prim), 'agreements_with_rule': len(agree),
               'agreement_hindsight_matches': sum(r['matches_hindsight'] == 'True' for r in agree),
               'disagreements_all': summ(out),
               'disagreements_real': summ([x for x in out if x['variant'] == 'real']),
               'disagreements_altered': summ([x for x in out if x['variant'] == 'altered']),
               'reasoning_mentions_in_disagreements': dict(mention),
               'note': 'Descriptive only; small n. ws_gap is incoming minus outgoing latest-season WS (the rule decides on its sign).',
               'generated_by': 'nba_gm_opencode/src/analyze_disagreements.py'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
