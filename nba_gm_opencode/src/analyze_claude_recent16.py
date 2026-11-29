"""Descriptive analysis of CLAUDE-V1-CLI-RECENT16 (4 recent players-only trades 2021-2022 x real/altered x 2 sides).

Separate from MAIN250 (different case source and recognition risk); never pooled. Offline; no model call.
Writes results/claude_v1/recent16_cli/: decisions.csv, real_altered_pairs.csv, recognition_scan.csv, summary.json.
Recognition scan: searches each saved decision for real player names (private identity map) and for
recognition phrases. Hits are disclosed, never used to delete runs.
"""
import csv
import json
import re
from pathlib import Path

from local_gm import evaluate

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'evaluator' / 'claude_v1'
REC = ROOT / 'evaluator' / 'recent_extras'
CASES = ROOT / 'cases_recent_extras'
OUT = ROOT.parent / 'results' / 'claude_v1' / 'recent16_cli'
PHRASES = re.compile(r'recogni|real[- ]world|actual player|I know this|this (?:is|appears to be|looks like) (?:the )?(?:trade|player)|historical identity', re.I)
TEAMS = {}  # base_id -> (team_a, team_b), filled from the source-checked candidate register in main()


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', encoding='utf-8-sig', newline='') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    sched = rd(EXP / 'recent16_cli' / 'schedule_PRIVATE.csv')
    idx = {r['case_id']: r for r in rd(REC / 'case_index_PRIVATE.csv')}
    key = {r['case_id']: r for r in rd(REC / 'answer_key_PRIVATE.csv')}
    names = [r['player'] for r in rd(REC / 'identity_map_PRIVATE.csv')]
    cand = {r['official_group']: r for r in rd(REC / 'candidates_PRIVATE.csv')}
    for r in idx.values():
        c = cand[r['official_group']]
        TEAMS[r['base_id']] = (c['team_a'].title(), c['team_b'].title())
    valid = {}
    for p in sorted(EXP.glob('sessions/CLAUDE_V1_RECENT_*/session.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        if m.get('protocol_eligible') and m.get('valid_decision'):
            raw = (ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json').read_text(encoding='utf-8')
            valid[re.sub(r'_RETRY\d+$', '', m['run_id'])] = (m, json.loads(raw), raw)
    rows, scan = [], []
    for s in sched:
        cid, slot = s['case_id'], s['run_id']
        i, k = idx[cid], key[cid]
        v = valid.get(slot)
        bl = {mth: evaluate(CASES / cid, mth)[0]['decision'] for mth in ('last_season', 'mean_available_3')}
        d = v[1] if v else None
        rows.append({'slot': slot, 'run_id': v[0]['run_id'] if v else '', 'base_id': i['base_id'], 'date': i['date'],
                     'variant': i['variant'], 'side': i['side'], 'role': 'weakened_side' if i['side'] == i['weakened_side'] else 'opposite_side',
                     'team_PRIVATE': TEAMS[i['base_id']][0 if i['side'] == 'a' else 1],
                     'status': 'valid' if v else 'missing (not REJECT)', 'decision': d['decision'] if d else '',
                     'attractiveness': d['attractiveness'] if d else '', 'confidence': d.get('confidence') if d else '',
                     'baseline_last_season': bl['last_season'], 'baseline_mean3': bl['mean_available_3'],
                     'ws_gain_two_seasons': k['actual_gain_ws'], 'hindsight_choice': k['hindsight_choice'],
                     'matches_hindsight': (d['decision'] == k['hindsight_choice']) if d else '',
                     'evidence_contradictions': v[0].get('evidence_contradictions', 0) if v else '',
                     'calc_contradictions_non_rounding': ((v[0].get('calculation_contradictions') or 0) - (v[0].get('calculation_contradictions_rounding_only') or 0)) if v else ''})
        if v:
            hits = [n for n in names if n.lower() in v[2].lower() or n.split()[-1].lower() in re.findall(r'[a-z]+', v[2].lower())]
            ph = sorted(set(m.group(0) for m in PHRASES.finditer(v[2])))
            scan.append({'slot': slot, 'name_hits': '; '.join(hits), 'phrase_hits': '; '.join(ph)})
    wr('decisions.csv', rows)
    wr('recognition_scan.csv', scan)
    ok = {(r['base_id'], r['variant'], r['side']): r for r in rows if r['status'] == 'valid'}
    pairs = []
    for b in TEAMS:
        for side in ('a', 'b'):
            r, a = ok.get((b, 'real', side)), ok.get((b, 'altered', side))
            role = next(x['role'] for x in rows if x['base_id'] == b and x['side'] == side)
            pairs.append({'base_id': b, 'side': side, 'role': role, 'real_decision': r['decision'] if r else 'missing',
                          'altered_decision': a['decision'] if a else 'missing',
                          'real_attr': r['attractiveness'] if r else '', 'altered_attr': a['attractiveness'] if a else '',
                          'real_minus_altered': (r['attractiveness'] - a['attractiveness']) if (r and a) else ''})
    wr('real_altered_pairs.csv', pairs)
    v_rows = [r for r in rows if r['status'] == 'valid']
    wk = [p for p in pairs if p['role'] == 'weakened_side' and p['real_minus_altered'] != '']
    op = [p for p in pairs if p['role'] == 'opposite_side' and p['real_minus_altered'] != '']
    real = [r for r in v_rows if r['variant'] == 'real']
    summary = {'version': 'CLAUDE-V1-CLI-RECENT16', 'slots': len(rows), 'valid': len(v_rows),
               'real_vs_altered_weakened_side': {'pairs': len(wk), 'real_ge_altered': sum(p['real_minus_altered'] >= 0 for p in wk),
                                                 'diffs': [p['real_minus_altered'] for p in wk]},
               'real_vs_altered_opposite_side': {'pairs': len(op), 'real_le_altered': sum(p['real_minus_altered'] <= 0 for p in op),
                                                 'diffs': [p['real_minus_altered'] for p in op]},
               'ws_proxy_real': {'n': len(real), 'matches_hindsight': sum(r['matches_hindsight'] is True for r in real),
                                 'baseline_last_season_matches': sum(r['baseline_last_season'] == r['hindsight_choice'] for r in rows if r['variant'] == 'real'),
                                 'baseline_mean3_matches': sum(r['baseline_mean3'] == r['hindsight_choice'] for r in rows if r['variant'] == 'real')},
               'ws_proxy_altered_separate': {'n': len(v_rows) - len(real), 'matches_hindsight': sum(r['matches_hindsight'] is True for r in v_rows if r['variant'] == 'altered')},
               'agrees_baseline_last_season': sum(r['decision'] == r['baseline_last_season'] for r in v_rows),
               'factual': {'evidence_contradictions': sum(r['evidence_contradictions'] for r in v_rows),
                           'non_rounding_calc_contradictions': sum(r['calc_contradictions_non_rounding'] for r in v_rows)},
               'recognition_scan': {'runs_with_name_hits': sum(1 for s in scan if s['name_hits']),
                                    'runs_with_phrase_hits': sum(1 for s in scan if s['phrase_hits'])},
               'limits': ['4 trades only: descriptive', 'Separate version; not pooled with MAIN250',
                          'Recent seasons may be inside model training data (recognition risk)'],
               'generated_by': 'nba_gm_opencode/src/analyze_claude_recent16.py'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
