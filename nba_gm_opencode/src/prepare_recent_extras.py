"""RECENT-EXTRAS-V1 (user-approved 27 Nov 2026): 5-10 offseason two-team player-only trades, 2017-2024.

Separate supplement, labelled RECOGNITION-RISK (the GM model may remember recent trades).
Never pooled with the 50-trade main sample. Applies the SAME frozen rules as prepare_experiment.py
(pre-trade season present, same-position weaker substitute, three pre-cutoff seasons, two-season
WS outcome) to candidates from the official 2015-2026 feed. Offline; no model call.

  python nba_gm_opencode/src/prepare_recent_extras.py candidates   # eligibility before source checks
  python nba_gm_opencode/src/prepare_recent_extras.py build        # after register has VERIFIED rows
"""
import collections
import csv
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent
DER = ROOT / 'evaluator' / 'data' / 'derived'
OUTP = ROOT / 'evaluator' / 'recent_extras'
CASES = ROOT / 'cases_recent_extras'
MAIN_REG = ROOT / 'evaluator' / 'main_preparation' / 'trade_verification_register_PRIVATE.csv'
EXPORT = ['player_id', 'season_end', 'age', 'position', 'games', 'minutes', 'points_per_game', 'rebounds_per_game',
          'assists_per_game', 'true_shooting', 'win_shares', 'bpm', 'vorp', 'usage_pct']
COLS = ['age', 'pos', 'totals__g', 'totals__mp', 'per_game__pts_per_game', 'per_game__trb_per_game', 'per_game__ast_per_game',
        'advanced__ts_percent', 'advanced__ws', 'advanced__bpm', 'advanced__vorp', 'advanced__usg_percent']
MAX_TRADES = 10


def read(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(p, rows, fields=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0])); w.writeheader(); w.writerows(rows)


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv)\b\.?', '', s))


def num(r, c):
    v = r.get(c, '') if r else ''
    return float(v) if v not in ('', 'NA') else None


def pos(r):
    return r['pos'].split('-')[0]


def aid(s):
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def load_stats():
    stats, byyear, names = {}, collections.defaultdict(list), collections.defaultdict(set)
    for r in read(BASE / 'nba_gm_lab' / 'datasets' / 'prepared' / 'all_players_all_completed_seasons.csv'):
        if r['lg'] != 'NBA':
            continue
        k = (r['player_id'], int(r['season']))
        stats[k] = r
        byyear[k[1]].append(r)
        names[norm(r['player'])].add(r['player_id'])
    return stats, byyear, names


def resolve(slug, y, stats, names):
    ids = {p for p in names.get(norm(slug.replace('-', ' ')), set())}
    alive = [p for p in ids if (p, y) in stats or (p, y - 1) in stats]
    return alive[0] if len(alive) == 1 else None


def substitute(orig, exclude, y, byyear):
    reps = []
    for s in byyear[y]:
        if s['player_id'] in exclude:
            continue
        if any(num(s, k) is None or num(orig, k) is None for k in ('advanced__ws', 'advanced__bpm', 'age', 'totals__g')):
            continue
        if pos(s) != pos(orig) or not num(orig, 'age') <= num(s, 'age') <= num(orig, 'age') + 3:
            continue
        if num(s, 'totals__g') < 20 or num(s, 'totals__g') > num(orig, 'totals__g'):
            continue
        if num(s, 'advanced__ws') > num(orig, 'advanced__ws') - 1.0 or num(s, 'advanced__bpm') > num(orig, 'advanced__bpm') - 1.0:
            continue
        ts, ot = num(s, 'advanced__ts_percent'), num(orig, 'advanced__ts_percent')
        if ts is not None and ot is not None and ts > ot:
            continue
        reps.append(s)
    return max(reps, key=lambda s: (num(s, 'advanced__ws'), num(s, 'advanced__bpm'), s['player_id'])) if reps else None


def candidates():
    stats, byyear, names = load_stats()
    groups = {r['official_group']: r for r in read(DER / 'official_trade_groups_2015_2026.csv')}
    assets = collections.defaultdict(list)
    for r in read(DER / 'official_trade_asset_rows_2015_2026.csv'):
        assets[r['official_group']].append(r)
    main = {(r['canonical_date'], frozenset((r['team_a'].lower(), r['team_b'].lower()))) for r in read(MAIN_REG)}
    out = []
    for g, r in sorted(groups.items(), key=lambda x: x[1]['date']):
        d, y = r['date'], int(r['date'][:4])
        if not (2017 <= y <= 2024 and '07-01' <= d[5:] <= '09-30' and r['receiving_teams'] == '2'
                and r['unspecified_asset_rows'] == '0' and int(r['player_rows']) >= 2):
            continue
        teams = sorted({a['receiving_team_slug'] for a in assets[g]})
        side = {t: [a['player_slug'] for a in assets[g] if a['receiving_team_slug'] == t] for t in teams}
        row = {'official_group': g, 'date': d, 'team_a': teams[0], 'team_b': teams[1],
               'a_receives': ';'.join(side[teams[0]]), 'b_receives': ';'.join(side[teams[1]])}
        reason = None
        if (d, frozenset(teams)) in main or any(d == m[0] for m in main):
            reason = 'already in the 50-trade main sample'
        pa = [resolve(s, y, stats, names) for s in side[teams[0]]]
        pb = [resolve(s, y, stats, names) for s in side[teams[1]]]
        if not reason and None in pa + pb:
            reason = 'unresolved or ambiguous player identity'
        if not reason and not all((p, y) in stats for p in pa + pb):
            reason = 'a player lacks a just-completed pre-trade NBA season'
        rep = None
        if not reason:
            original = max(pa + pb, key=lambda p: num(stats[p, y], 'advanced__ws') or -999)
            rep = substitute(stats[original, y], set(pa + pb), y, byyear)
            if not rep:
                reason = 'no substitute meets the frozen weakening rule'
        row.update(a_ids=';'.join(p or '?' for p in pa), b_ids=';'.join(p or '?' for p in pb),
                   original_replaced_id=original if rep else '', replacement_id=rep['player_id'] if rep else '',
                   replacement_player=rep['player'] if rep else '', eligible_before_source_check=reason is None,
                   exclusion_reason=reason or '')
        out.append(row)
    write(OUTP / 'candidates_PRIVATE.csv', out)
    elig = [r for r in out if r['eligible_before_source_check']]
    print(json.dumps({'candidates': len(out), 'eligible_before_source_check': len(elig),
                      'exclusions': dict(collections.Counter(r['exclusion_reason'] for r in out if r['exclusion_reason']))}, indent=1))
    for r in elig:
        print(r['date'], r['official_group'], r['team_a'], '<-', r['a_receives'], '|', r['team_b'], '<-', r['b_receives'],
              '| altered:', r['replacement_player'])


def build():
    """Build anonymous case views for VERIFIED rows (player-only confirmed by a source), max 10 in date order."""
    stats, byyear, names = load_stats()
    reg = [r for r in read(OUTP / 'source_register_PRIVATE.csv') if r['status'] == 'VERIFIED_PLAYERS_ONLY']
    cands = {r['official_group']: r for r in read(OUTP / 'candidates_PRIVATE.csv')}
    chosen = sorted((cands[r['official_group']] for r in reg), key=lambda r: r['date'])[:MAX_TRADES]
    index, answer, idents = [], [], []
    for i, r in enumerate(chosen, 1):
        base, y = f'R{i:03d}', int(r['date'][:4])
        pa, pb = r['a_ids'].split(';'), r['b_ids'].split(';')
        orig, repl = r['original_replaced_id'], r['replacement_id']
        idmap = {p: 'P' + aid(base + '|' + p)[:5].upper() for p in set(pa + pb + [repl])}
        assert len(set(idmap.values())) == len(idmap)
        for p, a in idmap.items():
            idents.append({'base_id': base, 'anonymous_id': a, 'player_id': p, 'player': stats[p, y]['player']})
        for variant, ap, bp in (('real', pa, pb), ('altered', [repl if p == orig else p for p in pa], [repl if p == orig else p for p in pb])):
            sides = {'a': ap, 'b': bp}
            for side in ('a', 'b'):
                inc, out = sides[side], sides['b' if side == 'a' else 'a']
                cid = 'C' + aid('RECENT|' + base + '|' + variant + '|' + side)[:10].upper()
                folder = CASES / cid
                folder.mkdir(parents=True, exist_ok=True)
                rows = [dict(zip(EXPORT, [idmap[p], s] + [stats[p, s].get(c, '') for c in COLS]))
                        for p in sorted(set(inc + out)) for s in range(y - 2, y + 1) if (p, s) in stats]
                write(folder / 'player_history.csv', rows, EXPORT)
                proposal = {'case_id': cid, 'information_cutoff': f'end of NBA season ending {y}; offseason before next season',
                            'team': 'Team A', 'counterparty': 'Team B',
                            'team_objective': 'maximise expected combined regular-season player production over the next two full NBA seasons',
                            'incoming_assets': [{'asset_type': 'player', 'player_id': idmap[p]} for p in inc],
                            'outgoing_assets': [{'asset_type': 'player', 'player_id': idmap[p]} for p in out],
                            'known_limitations': ['Historical names and source URLs are withheld. Do not identify players from memory.',
                                                  'No verified at-date roster, salaries, contract terms, injury diagnoses or salary-cap model are supplied. Do not invent them.',
                                                  'This is a controlled asset evaluation; no causal counterfactual team-win forecast is supported.',
                                                  'Availability and performance statistics are observations, not certainty about future injuries or development.']}
                (folder / 'proposal.json').write_text(json.dumps(proposal, indent=2), encoding='utf-8')
                iv = sum(num(stats.get((p, s)), 'advanced__ws') or 0 for p in inc for s in (y + 1, y + 2))
                ov = sum(num(stats.get((p, s)), 'advanced__ws') or 0 for p in out for s in (y + 1, y + 2))
                gain = round(iv - ov, 1)
                index.append({'case_id': cid, 'base_id': base, 'official_group': r['official_group'], 'date': r['date'],
                              'variant': variant, 'side': side, 'weakened_side': 'a' if orig in pa else 'b'})
                answer.append({'case_id': cid, 'base_id': base, 'variant': variant, 'side': side, 'actual_incoming_ws': round(iv, 1),
                               'actual_outgoing_ws': round(ov, 1), 'actual_gain_ws': gain,
                               'hindsight_choice': 'ACCEPT' if gain > 0 else 'REJECT' if gain < 0 else 'EITHER',
                               'outcome_scope': 'player-only recorded WS, next two full seasons; absent NBA season counted 0; noisy, not causal'})
    write(OUTP / 'case_index_PRIVATE.csv', index)
    write(OUTP / 'answer_key_PRIVATE.csv', answer)
    write(OUTP / 'identity_map_PRIVATE.csv', idents)
    print(json.dumps({'trades': len(chosen), 'case_views': len(index)}))


if __name__ == '__main__':
    {'candidates': candidates, 'build': build}[sys.argv[1]]()
