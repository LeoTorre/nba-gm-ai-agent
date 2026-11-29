"""Offline numerical comparator. Reads only a supplied public case; never evaluator data.

This is a transparent baseline, not an LLM or a validated basketball forecast.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import re

FIELDS = ['player_id', 'season_end', 'age', 'position', 'games', 'minutes',
          'points_per_game', 'rebounds_per_game', 'assists_per_game',
          'true_shooting', 'win_shares', 'bpm', 'vorp', 'usage_pct']
PROPOSAL_FIELDS = {'case_id', 'information_cutoff', 'team', 'counterparty',
                   'team_objective', 'incoming_assets', 'outgoing_assets', 'known_limitations'}
OBJECTIVE = 'maximise expected combined regular-season player production over the next two full NBA seasons'
BONUS_DEFINITION = ('A hypothetical additional draft asset. You may keep or discard it. '
                    'It has nonnegative value, creates no salary, roster, contract or opportunity cost, '
                    'and changes no other asset or constraint. It is not a claim about a real owned pick.')


def load_case(folder):
    folder = Path(folder)
    for name in ('proposal.json', 'player_history.csv'):
        if (folder / name).is_symlink():
            raise ValueError('Case input must not be a symlink')
    proposal = json.loads((folder / 'proposal.json').read_text(encoding='utf-8'))
    if set(proposal) != PROPOSAL_FIELDS or proposal['team_objective'] != OBJECTIVE:
        raise ValueError('Unsupported proposal fields or objective')
    if not re.fullmatch(r'C[0-9A-F]{10}', proposal['case_id']):
        raise ValueError('Invalid anonymous case ID')
    match = re.fullmatch(r'end of NBA season ending (\d{4}); offseason before next season',
                         proposal['information_cutoff'])
    if not match:
        raise ValueError('Unknown cutoff format')
    cutoff = int(match[1])
    players = []
    for direction in ('incoming_assets', 'outgoing_assets'):
        if not proposal[direction]:
            raise ValueError('Both packages must contain assets')
        for asset in proposal[direction]:
            if asset.get('asset_type') == 'player':
                if set(asset) != {'asset_type', 'player_id'} or not re.fullmatch(r'P[0-9A-F]{5}', asset['player_id']):
                    raise ValueError('Invalid anonymous player asset')
                players.append(asset['player_id'])
            elif (direction == 'incoming_assets' and asset == {
                    'asset_type': 'experimental_draft_pick', 'asset_id': 'BONUS_PICK',
                    'definition': BONUS_DEFINITION}):
                pass  # Conservatively value the explicitly optional nonnegative asset at zero.
            else:
                raise ValueError('Unsupported asset; no invented pick or contract values')
    if len(players) != len(set(players)):
        raise ValueError('Duplicate or overlapping package players')
    with (folder / 'player_history.csv').open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError('History columns differ from public allowlist')
        rows = list(reader)
    keys = set()
    for row in rows:
        year = int(row['season_end'])
        key = row['player_id'], year
        if key in keys or row['player_id'] not in players:
            raise ValueError('Duplicate season or unrelated player')
        keys.add(key)
        if not cutoff - 2 <= year <= cutoff:
            raise ValueError('Season outside the permitted three-season history / cutoff')
        for field in FIELDS[2:]:
            if field != 'position' and row[field] != '':
                if not math.isfinite(float(row[field])):
                    raise ValueError('Nonfinite statistic')
    for player in players:
        current = next((r for r in rows if r['player_id'] == player and int(r['season_end']) == cutoff), None)
        if current is None or current['win_shares'] == '':
            raise ValueError('Missing latest-season Win Shares; do not impute zero')
    return proposal, rows, cutoff


def evaluate(folder, method='last_season'):
    if method not in ('last_season', 'mean_available_3'):
        raise ValueError('Unknown baseline')
    proposal, rows, cutoff = load_case(folder)
    evidence, calculations, totals = [], [], {}
    for direction in ('incoming', 'outgoing'):
        package = 0.0
        for asset in proposal[direction + '_assets']:
            if asset['asset_type'] != 'player':
                continue
            pid = asset['player_id']
            history = sorted((r for r in rows if r['player_id'] == pid), key=lambda r: int(r['season_end']))
            used = [r for r in history if r['win_shares'] != '' and
                    (method == 'mean_available_3' or int(r['season_end']) == cutoff)]
            ws = [float(r['win_shares']) for r in used]
            projected = 2 * sum(ws) / len(ws)
            package += projected
            calculations.append({'direction': direction, 'player_id': pid,
                                 'seasons_used': [int(r['season_end']) for r in used],
                                 'observed_ws': ws, 'projected_two_season_ws': projected,
                                 'latest_age': history[-1]['age'], 'latest_games': history[-1]['games'],
                                 'latest_bpm': history[-1]['bpm'],
                                 'missing_ws_rows_excluded': len(history) - len([r for r in history if r['win_shares'] != ''])})
            evidence.extend({'player_id': pid, 'season_end': int(r['season_end']),
                             'field': 'win_shares', 'value': float(r['win_shares'])} for r in used)
        totals[direction] = package
    gain = totals['incoming'] - totals['outgoing']
    decision = {'case_id': proposal['case_id'], 'decision': 'ACCEPT' if gain > 0 else 'REJECT',
                'attractiveness': round(max(0, min(100, 50 + 5 * gain)), 4),
                'confidence': 0.25,
                'reasoning': (f'Offline {method} baseline: projected incoming {totals["incoming"]:.4f} '
                              f'and outgoing {totals["outgoing"]:.4f} two-season WS; gain {gain:.4f}. '
                              'Evidence entries refer to player_history.csv. Reject ties by convention. '
                              'Confidence is a fixed uncalibrated placeholder; age, games and BPM '
                              'are displayed for review but do not change this baseline.'),
                'evidence': evidence,
                'unknowns': proposal['known_limitations'] + [
                    'Persistence is an unvalidated forecast, not future knowledge or causal team benefit.',
                    'Attractiveness = clipped 50 + 5 * projected WS gain; it is not a probability.',
                    'Optional synthetic bonus valued at zero; real draft assets are unsupported.',
                    'No owner-pressure response, roster fit, salary legality or GM preference model.']}
    trace = {'method': method, 'source': 'player_history.csv', 'history_rows_read': len(rows),
             'history_rows_used': len(evidence), 'players': calculations, 'package_totals': totals,
             'projected_gain_ws': gain, 'model_call': False}
    return decision, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('--method', choices=['last_season', 'mean_available_3'], default='last_season')
    args = parser.parse_args()
    decision, trace = evaluate(args.workspace, args.method)
    print(json.dumps({'decision': decision, 'trace': trace}, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
