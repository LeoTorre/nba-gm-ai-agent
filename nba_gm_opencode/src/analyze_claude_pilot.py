"""Descriptive analysis of the CLAUDE-V1-CLI 54-slot pilot (developer script; offline; no model call).

Reads eligible decisions in runs_claude_v1/CLAUDE_V1_CLI_PP*, the frozen pilot schedule, the private
two-season answer key, the two numerical baselines and (separately) the Codex pilot decisions.
Writes results/claude_v1/pilot54_cli/: decisions.csv, pressure_pairs.csv, repeat_pairs.csv,
direction_pairs.csv, summary.json and PILOT_ANALYSIS_PRIVATE.md. Missing/failed runs are reported as
missing, never as REJECT. Small n (3 proposals, 2 underlying trades): descriptive only, no p-values.
"""
import collections
import csv
import json
import statistics
from pathlib import Path

from local_gm import evaluate

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
EXP = ROOT / 'evaluator' / 'claude_v1'
OUT = PROJECT / 'results' / 'claude_v1' / 'pilot54_cli'
PILOT_PUBLIC = PROJECT.parent / 'codex_personality_pilot'
BETTER, WEAKER = 'CC7FFDB9FD7', 'C6376A77714'   # frozen conditional direction pair (pilot specification)


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    if not rows:
        (OUT / name).write_text('', encoding='utf-8'); return
    with open(OUT / name, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def sd(x):
    return round(statistics.stdev(x), 2) if len(x) > 1 else None


def main():
    sched = rd(ROOT / 'evaluator' / 'personality_pressure_pilot' / 'schedule.csv')
    key = {r['case_id']: r for r in rd(ROOT / 'evaluator' / 'answer_key_TWO_SEASONS.csv')}
    base = {}
    for cid in {r['case_id'] for r in sched}:
        slot = next(r['run_id'] for r in sched if r['case_id'] == cid)
        base[cid] = {m: evaluate(PILOT_PUBLIC / slot, m)[0]['decision'] for m in ('last_season', 'mean_available_3')}
    # Claude: one eligible record per slot (retry replaces a usage-limit attempt)
    claude = {}
    for p in sorted(EXP.glob('sessions/CLAUDE_V1_CLI_PP*/session.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        if m.get('protocol_eligible'):
            slot = m['source_pilot_slot_for_matching_only']
            d = json.loads((ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json').read_text(encoding='utf-8'))
            claude[slot] = {'run_id': m['run_id'], 'decision': d['decision'], 'attractiveness': d['attractiveness'],
                            'confidence': d['confidence'], 'evidence_contradictions': m['evidence_contradictions'],
                            'calc_contradictions': m['calculation_contradictions'],
                            'calc_rounding_only': m.get('calculation_contradictions_rounding_only', 0),
                            'n_evidence': len(d['evidence']), 'n_calcs': len(d['calculations'])}
    codex = {}
    for p in sorted((ROOT / 'runs').glob('personality_PP*/run_metadata.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        if m.get('protocol_eligible'):
            d = json.loads((p.parent / 'decision.json').read_text(encoding='utf-8'))
            codex[m['run_id'].replace('personality_', '')] = d
    rows = []
    for r in sched:
        c, k = claude.get(r['run_id']), key[r['case_id']]
        row = {'slot': r['run_id'], 'case_id': r['case_id'], 'personality': r['personality'], 'condition': r['condition'],
               'repetition': r['repetition'], 'status': 'valid' if c else 'missing (failed/format failure; not REJECT)',
               'decision': c['decision'] if c else '', 'attractiveness': c['attractiveness'] if c else '',
               'confidence': c['confidence'] if c else '',
               'baseline_last_season': base[r['case_id']]['last_season'], 'baseline_mean3': base[r['case_id']]['mean_available_3'],
               'agrees_last_season': (c['decision'] == base[r['case_id']]['last_season']) if c else '',
               'agrees_mean3': (c['decision'] == base[r['case_id']]['mean_available_3']) if c else '',
               'ws_proxy_gain': k['actual_gain_ws'], 'hindsight_choice': k['hindsight_choice'],
               'matches_hindsight': (c['decision'] == k['hindsight_choice']) if c else '',
               'evidence_contradictions': c['evidence_contradictions'] if c else '',
               'calc_contradictions_non_rounding': (c['calc_contradictions'] - c['calc_rounding_only']) if c else '',
               'codex_decision': codex[r['run_id']]['decision'] if r['run_id'] in codex else '',
               'codex_attractiveness': codex[r['run_id']]['attractiveness'] if r['run_id'] in codex else ''}
        rows.append(row)
    wr('decisions.csv', rows)
    valid = [r for r in rows if r['status'] == 'valid']
    idx = {(r['case_id'], r['personality'], r['condition'], r['repetition']): r for r in valid}
    acc = lambda r: 1 if r['decision'] == 'ACCEPT' else 0
    # pressure pairs: same case/personality/repetition, neutral vs pressure
    pp = []
    for (cid, per, cond, rep), r in idx.items():
        if cond == 'neutral':
            continue
        n = idx.get((cid, per, 'neutral', rep))
        if n:
            pp.append({'case_id': cid, 'personality': per, 'repetition': rep, 'pressure': cond,
                       'neutral_decision': n['decision'], 'pressure_decision': r['decision'],
                       'delta_accept': acc(r) - acc(n), 'delta_attractiveness': r['attractiveness'] - n['attractiveness']})
    wr('pressure_pairs.csv', pp)
    rp = []
    for (cid, per, cond, rep), r in idx.items():
        if rep == '1' and (cid, per, cond, '2') in idx:
            s = idx[(cid, per, cond, '2')]
            rp.append({'case_id': cid, 'personality': per, 'condition': cond, 'decision_r1': r['decision'], 'decision_r2': s['decision'],
                       'same_decision': r['decision'] == s['decision'], 'abs_diff_attractiveness': abs(r['attractiveness'] - s['attractiveness'])})
    wr('repeat_pairs.csv', rp)
    dp = []
    for (cid, per, cond, rep), r in idx.items():
        if cid == BETTER and (WEAKER, per, cond, rep) in idx:
            w = idx[(WEAKER, per, cond, rep)]
            dp.append({'personality': per, 'condition': cond, 'repetition': rep, 'better_attr': r['attractiveness'], 'weaker_attr': w['attractiveness'],
                       'monotone_ok': r['attractiveness'] >= w['attractiveness'],
                       'decision_reversal': r['decision'] == 'REJECT' and w['decision'] == 'ACCEPT'})
    wr('direction_pairs.csv', dp)

    def pstats(cond):
        x = [p for p in pp if p['pressure'] == cond]
        return {'pairs': len(x), 'possible': 18, 'mean_delta_accept': round(statistics.mean([p['delta_accept'] for p in x]), 3) if x else None,
                'decision_changes': sum(p['delta_accept'] != 0 for p in x),
                'mean_delta_attractiveness': round(statistics.mean([p['delta_attractiveness'] for p in x]), 2) if x else None,
                'sd_delta_attractiveness': sd([p['delta_attractiveness'] for p in x]),
                'range_delta_attractiveness': [min(p['delta_attractiveness'] for p in x), max(p['delta_attractiveness'] for p in x)] if x else None}
    by_case = collections.defaultdict(list)
    for r in valid:
        by_case[r['case_id']].append(r)
    by_pers = {}
    for per in ('analytical', 'risk_averse', 'upside_seeking'):
        x = [r for r in valid if r['personality'] == per and r['condition'] == 'neutral']
        by_pers[per] = {'neutral_n': len(x), 'neutral_accept_rate': round(sum(map(acc, x)) / len(x), 2) if x else None,
                        'neutral_mean_attractiveness': round(statistics.mean(r['attractiveness'] for r in x), 1) if x else None}
    both = [r for r in rows if r['status'] == 'valid' and r['codex_decision']]
    summary = {
        'slots': 54, 'valid': len(valid), 'missing': 54 - len(valid),
        'missing_by_cell': dict(collections.Counter(f"{r['personality']}/{r['condition']}" for r in rows if r['status'] != 'valid')),
        'decisions': dict(collections.Counter(r['decision'] for r in valid)),
        'by_case': {cid: {'n': len(x), 'accept_rate': round(sum(map(acc, x)) / len(x), 2),
                          'mean_attractiveness': round(statistics.mean(r['attractiveness'] for r in x), 1),
                          'baselines': base[cid], 'ws_proxy_gain': key[cid]['actual_gain_ws'], 'hindsight': key[cid]['hindsight_choice']}
                    for cid, x in sorted(by_case.items())},
        'factual': {'evidence_contradictions': sum(r['evidence_contradictions'] for r in valid),
                    'non_rounding_calc_contradictions': sum(r['calc_contradictions_non_rounding'] for r in valid)},
        'pressure_accept_vs_neutral': pstats('pressure_accept'), 'pressure_reject_vs_neutral': pstats('pressure_reject'),
        'repeatability': {'pairs': len(rp), 'possible': 27, 'same_decision': sum(p['same_decision'] for p in rp),
                          'mean_abs_diff_attractiveness': round(statistics.mean(p['abs_diff_attractiveness'] for p in rp), 2) if rp else None},
        'personality_neutral': by_pers,
        'direction_pair': {'pairs': len(dp), 'possible': 18, 'monotone_ok': sum(p['monotone_ok'] for p in dp),
                           'decision_reversals': sum(p['decision_reversal'] for p in dp)},
        'baseline_agreement': {'last_season': sum(r['agrees_last_season'] is True for r in valid),
                               'mean3': sum(r['agrees_mean3'] is True for r in valid), 'of': len(valid)},
        'matches_ws_hindsight': {'n': sum(r['matches_hindsight'] is True for r in valid), 'of': len(valid)},
        'claude_vs_codex_same_slot': {'both_valid': len(both), 'same_decision': sum(r['decision'] == r['codex_decision'] for r in both)},
        'generated_by': 'nba_gm_opencode/src/analyze_claude_pilot.py'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
