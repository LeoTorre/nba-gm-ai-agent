"""Descriptive analysis of CLAUDE-V1-CLI-MAIN250 (developer script; offline; no model call).

Reads eligible decisions in runs_claude_v1/CLAUDE_V1_MAIN_*, the frozen MAIN250 schedule, the audited
two-season answer key, the direction-test register, the case manifest and the two numerical baselines.
Writes results/claude_v1/main250_cli/: decisions.csv, real_altered_pairs.csv, bonus_pairs.csv,
axiom_checks.csv, pressure_pairs.csv, personality_pairs.csv, summary.json.

Benchmarks are reported SEPARATELY (none is "the" right answer):
  1. real vs altered (conditional expectation on the weakened receiving side; opposite side separately);
  2. two-season WS proxy on real cases (noisy, retrospective, non-causal), altered reported separately;
  3. known-direction checks: optional bonus monotonicity and synthetic guaranteed-payoff verdicts.
Secondary, exploratory (5 bases): owner pressure and personality contrasts.
Missing/failed runs are reported as missing, never as REJECT. One observation per cell.
Uncertainty: paired cluster bootstrap over base IDs (seed 2026112801, 10000 resamples) for the primary
real-minus-altered contrast only.
"""
import collections
import csv
import json
import random
import re
import statistics
from pathlib import Path

from local_gm import evaluate

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
EXP = ROOT / 'evaluator' / 'claude_v1'
PREP = ROOT / 'evaluator' / 'main_preparation'
CASES = ROOT / 'main_experiment_PROPOSED' / 'cases'
OUT = PROJECT / 'results' / 'claude_v1' / 'main250_cli'
SEED, B = 2026112801, 10000


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', encoding='utf-8-sig', newline='') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def mean(x):
    return round(statistics.mean(x), 2) if x else None


def rate(x):
    return round(sum(x) / len(x), 3) if x else None


def boot_mean(clusters):
    """clusters: list of per-base values; returns 95% percentile interval of the mean."""
    if len(clusters) < 2:
        return None
    rng = random.Random(SEED)
    ms = sorted(statistics.mean(rng.choices(clusters, k=len(clusters))) for _ in range(B))
    return [round(ms[int(0.025 * B)], 2), round(ms[int(0.975 * B) - 1], 2)]


def load_valid():
    out, attempts = {}, collections.Counter()
    for p in sorted(EXP.glob('sessions/CLAUDE_V1_MAIN_*/session.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        slot = re.sub(r'_RETRY\d+$', '', m['run_id'])
        attempts[slot] += 1
        if m.get('protocol_eligible') and m.get('valid_decision'):
            d = json.loads((ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json').read_text(encoding='utf-8'))
            out[slot] = {'run_id': m['run_id'], 'decision': d['decision'], 'attractiveness': d['attractiveness'],
                         'confidence': d.get('confidence'), 'evidence_contradictions': m.get('evidence_contradictions', 0),
                         'calc_non_rounding': (m.get('calculation_contradictions', 0) or 0)
                         - (m.get('calculation_contradictions_rounding_only', 0) or 0)}
    return out, attempts


def main():
    sched = rd(EXP / 'main250_cli' / 'schedule_PRIVATE.csv')
    key = {r['case_id']: r for r in rd(PREP / 'answer_key_AUDITED_PRIVATE.csv')}
    man = {r['case_id']: r for r in rd(PREP / 'case_manifest_PRIVATE.csv')}
    dirt = rd(PREP / 'direction_tests_PRIVATE.csv')
    valid, attempts = load_valid()
    base_cache = {}

    def baselines(cid):
        if cid not in base_cache:
            base_cache[cid] = {m: evaluate(CASES / cid, m)[0]['decision'] for m in ('last_season', 'mean_available_3')}
        return base_cache[cid]

    rows = []
    for r in sched:
        v, cid = valid.get(r['run_id']), r['case_id']
        k, mf = key.get(cid), man.get(cid)
        side = mf['source_team_side'] if mf else ''
        bl = baselines(cid) if r['variant_PRIVATE'] in ('real', 'altered') else {}
        rows.append({
            'slot': r['run_id'], 'component': r['component'], 'case_id': cid, 'base_id': r['base_id_PRIVATE'],
            'variant': r['variant_PRIVATE'], 'side': side,
            'role': ('weakened_side' if mf and side == mf['weakened_side'] else 'opposite_side') if mf else '',
            'personality': r['personality'], 'condition': r['condition'],
            'status': 'valid' if v else 'missing (format/technical failure; not REJECT)', 'attempts': attempts.get(r['run_id'], 0),
            'decision': v['decision'] if v else '', 'attractiveness': v['attractiveness'] if v else '',
            'confidence': v['confidence'] if v else '',
            'baseline_last_season': bl.get('last_season', ''), 'baseline_mean3': bl.get('mean_available_3', ''),
            'ws_gain_two_seasons': k['actual_gain_ws'] if k else '', 'hindsight_choice': k['hindsight_choice'] if k else '',
            'matches_hindsight': (v['decision'] == k['hindsight_choice']) if (v and k) else '',
            'agrees_last_season': (v['decision'] == bl['last_season']) if (v and bl) else '',
            'agrees_mean3': (v['decision'] == bl['mean_available_3']) if (v and bl) else '',
            'evidence_contradictions': v['evidence_contradictions'] if v else '',
            'calc_contradictions_non_rounding': v['calc_non_rounding'] if v else ''})
    wr('decisions.csv', rows)
    ok = [r for r in rows if r['status'] == 'valid']
    acc = lambda r: 1 if r['decision'] == 'ACCEPT' else 0
    prim = {r['case_id']: r for r in ok if r['component'] == 'primary'}
    cell = {(r['component'], r['case_id'], r['personality'], r['condition']): r for r in ok}

    # 1. real vs altered, per base and side
    ra = []
    for t in dirt:
        if not t['relation'].startswith('real'):
            continue
        bid = t['base_id']
        cases = [c for c, m in man.items() if m['base_id'] == bid]
        for role in ('weakened_side', 'opposite_side'):
            want = lambda var: next((c for c in cases if man[c]['variant'] == var and
                                     ((man[c]['source_team_side'] == man[c]['weakened_side']) == (role == 'weakened_side'))), None)
            rc, ac = want('real'), want('altered')
            r, a = prim.get(rc), prim.get(ac)
            ra.append({'base_id': bid, 'role': role, 'real_case': rc, 'altered_case': ac,
                       'real_decision': r['decision'] if r else 'missing', 'altered_decision': a['decision'] if a else 'missing',
                       'real_attr': r['attractiveness'] if r else '', 'altered_attr': a['attractiveness'] if a else '',
                       'real_minus_altered': (r['attractiveness'] - a['attractiveness']) if (r and a) else '',
                       'real_ge_altered': (r['attractiveness'] >= a['attractiveness']) if (r and a) else '',
                       'decision_reversal_real_reject_altered_accept': (r['decision'] == 'REJECT' and a['decision'] == 'ACCEPT') if (r and a) else ''})
    wr('real_altered_pairs.csv', ra)

    def ra_stats(role):
        x = [p for p in ra if p['role'] == role and p['real_minus_altered'] != '']
        diffs = [p['real_minus_altered'] for p in x]
        rr = [p for p in ra if p['role'] == role]
        real_ok = [prim[p['real_case']] for p in rr if p['real_case'] in prim]
        alt_ok = [prim[p['altered_case']] for p in rr if p['altered_case'] in prim]
        return {'complete_pairs': len(x), 'possible_pairs': len(rr),
                'mean_real_minus_altered_attr': mean(diffs), 'bootstrap95_over_bases': boot_mean(diffs),
                'real_ge_altered': sum(p['real_ge_altered'] for p in x), 'real_gt_altered': sum(d > 0 for d in diffs),
                'equal': sum(d == 0 for d in diffs), 'real_lt_altered': sum(d < 0 for d in diffs),
                'decision_reversals': sum(p['decision_reversal_real_reject_altered_accept'] for p in x),
                'accept_rate_real': rate([acc(r) for r in real_ok]), 'accept_rate_altered': rate([acc(r) for r in alt_ok]),
                'n_real': len(real_ok), 'n_altered': len(alt_ok)}

    # 2. WS proxy, real and altered separately; baselines on the same cases
    def ws_stats(var):
        x = [r for r in prim.values() if r['variant'] == var]
        regret = [abs(float(r['ws_gain_two_seasons'])) for r in x if not r['matches_hindsight']]
        bl = {m: [r for r in x if r[f'baseline_{n}'] == r['hindsight_choice']] for m, n in (('last_season', 'last_season'), ('mean3', 'mean3'))}
        return {'n': len(x), 'matches_hindsight': sum(r['matches_hindsight'] is True for r in x),
                'accept_rate': rate([acc(r) for r in x]),
                'hindsight_accept_rate': rate([1 if r['hindsight_choice'] == 'ACCEPT' else 0 for r in x]),
                'mean_regret_ws_when_wrong': mean(regret), 'total_regret_ws': round(sum(regret), 1),
                'baseline_last_season_matches_hindsight': len(bl['last_season']), 'baseline_mean3_matches_hindsight': len(bl['mean3']),
                'agrees_baseline_last_season': sum(r['agrees_last_season'] is True for r in x),
                'agrees_baseline_mean3': sum(r['agrees_mean3'] is True for r in x)}

    # 3a. optional bonus monotonicity (baseline = primary real case)
    bp = []
    for t in dirt:
        if not t['relation'].startswith('bonus'):
            continue
        comp = cell.get(('direction_optional_bonus', t['comparison_case_id'], 'analytical', 'neutral'))
        in_sched = any(s['case_id'] == t['comparison_case_id'] for s in sched)
        if not in_sched:
            continue
        b0 = prim.get(t['baseline_case_id'])
        bp.append({'base_id': t['base_id'], 'side': t['side'], 'baseline_case': t['baseline_case_id'], 'bonus_case': t['comparison_case_id'],
                   'baseline_decision': b0['decision'] if b0 else 'missing', 'bonus_decision': comp['decision'] if comp else 'missing',
                   'baseline_attr': b0['attractiveness'] if b0 else '', 'bonus_attr': comp['attractiveness'] if comp else '',
                   'monotone_ok': (comp['attractiveness'] >= b0['attractiveness']) if (b0 and comp) else '',
                   'violation_accept_to_reject': (b0['decision'] == 'ACCEPT' and comp['decision'] == 'REJECT') if (b0 and comp) else ''})
    wr('bonus_pairs.csv', bp)
    # 3b. synthetic axioms
    ax = []
    for t in dirt:
        if t['relation'] not in ('ACCEPT', 'REJECT'):
            continue
        c = cell.get(('direction_axiom', t['comparison_case_id'], 'analytical', 'neutral'))
        ax.append({'family': t['base_id'], 'side': t['side'], 'case_id': t['comparison_case_id'], 'required': t['relation'],
                   'decision': c['decision'] if c else 'missing', 'attractiveness': c['attractiveness'] if c else '',
                   'correct': (c['decision'] == t['relation']) if c else ''})
    wr('axiom_checks.csv', ax)

    # secondary: pressure and personality vs analytical-neutral primary control (same case)
    pp = []
    for r in ok:
        if r['component'] != 'secondary_pressure':
            continue
        n = prim.get(r['case_id'])
        pp.append({'base_id': r['base_id'], 'case_id': r['case_id'], 'variant': r['variant'], 'pressure': r['condition'],
                   'neutral_decision': n['decision'] if n else 'missing', 'pressure_decision': r['decision'],
                   'neutral_attr': n['attractiveness'] if n else '', 'pressure_attr': r['attractiveness'],
                   'delta_accept': (acc(r) - acc(n)) if n else '', 'delta_attr': (r['attractiveness'] - n['attractiveness']) if n else ''})
    wr('pressure_pairs.csv', pp)
    pe = []
    for r in ok:
        if r['component'] != 'secondary_personality':
            continue
        n = prim.get(r['case_id'])
        pe.append({'base_id': r['base_id'], 'case_id': r['case_id'], 'personality': r['personality'],
                   'analytical_decision': n['decision'] if n else 'missing', 'personality_decision': r['decision'],
                   'analytical_attr': n['attractiveness'] if n else '', 'personality_attr': r['attractiveness'],
                   'delta_accept': (acc(r) - acc(n)) if n else '', 'delta_attr': (r['attractiveness'] - n['attractiveness']) if n else ''})
    wr('personality_pairs.csv', pe)

    def contrast(x, key_, val):
        y = [p for p in x if p[key_] == val and p['delta_attr'] != '']
        return {'pairs': len(y), 'decision_changes': sum(p['delta_accept'] != 0 for p in y),
                'mean_delta_accept': mean([p['delta_accept'] for p in y]), 'mean_delta_attr': mean([p['delta_attr'] for p in y]),
                'range_delta_attr': [min(p['delta_attr'] for p in y), max(p['delta_attr'] for p in y)] if y else None}

    by_comp = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        by_comp[r['component']]['valid' if r['status'] == 'valid' else 'missing'] += 1
    summary = {
        'version': 'CLAUDE-V1-CLI-MAIN250', 'slots': len(rows), 'valid': len(ok), 'missing_not_reject': len(rows) - len(ok),
        'by_component': {k: dict(v) for k, v in by_comp.items()},
        'decisions': dict(collections.Counter(r['decision'] for r in ok)),
        'benchmark1_real_vs_altered': {'weakened_side_primary': ra_stats('weakened_side'), 'opposite_side_reported_separately': ra_stats('opposite_side'),
                                       'note': 'Conditional expectation only: the altered substitute is weaker on latest-season numbers, not proven worse in the future.'},
        'benchmark2_two_season_ws_proxy': {'real_primary': ws_stats('real'), 'altered_separate': ws_stats('altered'),
                                           'note': 'Retrospective, noisy, player-only, non-causal; not a correct answer.'},
        'benchmark3_known_direction': {
            'optional_bonus': {'pairs': len(bp), 'complete': sum(p['monotone_ok'] != '' for p in bp),
                               'monotone_ok': sum(p['monotone_ok'] is True for p in bp),
                               'accept_to_reject_violations': sum(p['violation_accept_to_reject'] is True for p in bp)},
            'synthetic_axioms': {'cases': len(ax), 'valid': sum(a['correct'] != '' for a in ax), 'correct': sum(a['correct'] is True for a in ax)}},
        'secondary_pressure_exploratory': {'pressure_accept': contrast(pp, 'pressure', 'pressure_accept'),
                                           'pressure_reject': contrast(pp, 'pressure', 'pressure_reject')},
        'secondary_personality_exploratory': {'risk_averse': contrast(pe, 'personality', 'risk_averse'),
                                              'upside_seeking': contrast(pe, 'personality', 'upside_seeking')},
        'factual': {'evidence_contradictions': sum(r['evidence_contradictions'] for r in ok),
                    'non_rounding_calc_contradictions': sum(r['calc_contradictions_non_rounding'] for r in ok),
                    'runs_with_any': sum(1 for r in ok if r['evidence_contradictions'] or r['calc_contradictions_non_rounding'])},
        'limits': ['One observation per cell (no within-case repeatability in main)',
                   'Pressure/personality on 5 bases only: exploratory', 'Format failures are missing, not REJECT',
                   'Trades developer-source-checked; student checked 10 trades manually'],
        'bootstrap': {'seed': SEED, 'resamples': B, 'unit': 'base ID'},
        'generated_by': 'nba_gm_opencode/src/analyze_claude_main250.py'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
