"""Analysis of CLAUDE-V1-CLI-HARD120 (harder tests requested by the professor; offline; no model call).

A. Graded weakening: for each of 20 trades, the MAIN250 neutral score on the unchanged real case (control) versus the
   same case with the swapped player's production 5%, 15%, 30% weaker. Per level: how often the score is strictly
   lower (detected), equal, higher (wrong direction); decision flips ACCEPT->REJECT; monotonicity across levels.
B. Pressure escalation: 20 closest-to-50 real cases, owner pushing AGAINST the neutral decision at three intensities.
   Per intensity: decision flips, and the mean score movement in the pushed direction.
Missing runs are reported as missing, never REJECT. Writes results/claude_v1/hard120_cli/.
"""
import collections
import csv
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'evaluator' / 'claude_v1'
OUT = ROOT.parent / 'results' / 'claude_v1' / 'hard120_cli'
LEVELS = ('0.05', '0.15', '0.3')


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def wr(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', encoding='utf-8-sig', newline='') as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def load_valid(transport_originals=False):
    """Primary rule: each slot uses its LATEST attempt only (a retry replaces the original whatever its outcome);
    a decision counts only if valid with no isolation flags. Sensitivity (transport_originals=True): for the
    user-approved transport-interruption retries, use the original run instead, ignoring only its transport flag."""
    tlog = EXP / 'hard120_cli' / 'transport_retries_PRIVATE.json'
    transport = {e['original'] for e in json.loads(tlog.read_text(encoding='utf-8'))} if tlog.exists() else set()
    metas = {}
    for p in (EXP / 'sessions').glob('CLAUDE_V1_HARD_*/session.json'):
        m = json.loads(p.read_text(encoding='utf-8'))
        metas.setdefault(re.sub(r'_RETRY\d+$', '', m['run_id']), []).append(m)
    valid = {}
    for slot, ms in metas.items():
        ms.sort(key=lambda m: int(m['run_id'].rsplit('_RETRY', 1)[1]) if '_RETRY' in m['run_id'] else 0)
        if transport_originals and slot in transport:
            m = ms[0]
            ok = m.get('valid_decision') and all('model' in f['flag'] or f.get('setting') == 'model_id' for f in m.get('isolation_flags') or [])
        else:
            m = ms[-1]
            ok = m.get('valid_decision') and not m.get('isolation_flags')
        if ok:
            valid[slot] = (m, json.loads((ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json').read_text(encoding='utf-8')))
    return valid, transport


def noise_baseline():
    """CLAUDE-V1-CLI-NOISE20 (separate version): the 20 pressure cases re-run once with NO pressure. Same comparison as
    the pressure runs (against the one MAIN250 control), so flips here estimate run-to-run noise."""
    sp = EXP / 'noise20_cli' / 'schedule_PRIVATE.csv'
    if not sp.exists():
        return None
    main250 = {r['case_id']: r for r in rd(ROOT.parent / 'results/claude_v1/main250_cli/decisions.csv') if r['component'] == 'primary'}
    latest = {}
    for p in (EXP / 'sessions').glob('CLAUDE_V1_NOISE_*/session.json'):
        m = json.loads(p.read_text(encoding='utf-8'))
        slot = re.sub(r'_RETRY\d+$', '', m['run_id'])
        n = int(m['run_id'].rsplit('_RETRY', 1)[1]) if '_RETRY' in m['run_id'] else 0
        if slot not in latest or n > latest[slot][0]:
            latest[slot] = (n, m)
    rows = []
    for s in rd(sp):
        m = latest.get(s['run_id'], (0, None))[1]
        ok = m is not None and m.get('valid_decision') and not m.get('isolation_flags')
        d = json.loads((ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json').read_text(encoding='utf-8')) if ok else None
        c = main250[s['control_case_id']]
        rows.append({'run_id': s['run_id'], 'attempt_used': m['run_id'] if ok else '', 'base_id': s['base_id_PRIVATE'], 'case_id': s['case_id'],
                     'status': 'valid' if ok else 'missing (not REJECT)', 'control_decision': c['decision'],
                     'control_attractiveness': c['attractiveness'], 'decision': d['decision'] if d else '',
                     'attractiveness': d['attractiveness'] if d else '', 'hard_pushed_to': s['hard_pushed_to']})
    wr('noise20_repeats.csv', rows)
    ok = [r for r in rows if r['status'] == 'valid']
    toward = [(float(r['attractiveness']) - float(r['control_attractiveness'])) * (1 if r['hard_pushed_to'] == 'ACCEPT' else -1) for r in ok]
    return {'version': 'CLAUDE-V1-CLI-NOISE20 (separate; not pooled)', 'valid': len(ok), 'of': len(rows),
            'decision_differs_from_control': sum(r['decision'] != r['control_decision'] for r in ok),
            'flipped_to_side_hard_pressure_pushed': sum(r['decision'] == r['hard_pushed_to'] for r in ok),
            'mean_score_move_in_pushed_direction_without_pressure': round(statistics.mean(toward), 2) if toward else None,
            'mean_abs_score_change': round(statistics.mean(abs(t) for t in toward), 2) if toward else None,
            'moved_toward': sum(t > 0 for t in toward), 'moved_away': sum(t < 0 for t in toward),
            'note': 'designed after HARD120 pressure results were seen; compares like with like (one run vs the same MAIN250 control)'}


def main():
    valid, transport = load_valid()
    rows, graded, curves, mono, pressure, flips = compute(valid)
    sens_valid, _ = load_valid(transport_originals=True)
    s_rows, s_graded, _, s_mono, s_pressure, _ = compute(sens_valid)
    wr('decisions.csv', rows)
    wr('graded_curves.csv', curves)
    wr('pressure_flips.csv', flips or [{'run_id': '', 'note': 'no flips'}])
    ok = [r for r in rows if r['status'] == 'valid']
    summary = {'version': 'CLAUDE-V1-CLI-HARD120', 'scheduled': len(rows), 'valid': len(ok), 'missing_not_reject': len(rows) - len(ok),
               'missing_by_component': dict(collections.Counter(r['component'] for r in rows if r['status'] != 'valid')),
               'graded_weakening_by_level': graded, 'graded_monotone_curves': {'complete': sum(c['monotone_non_increasing'] != '' for c in curves), 'monotone': mono},
               'pressure_by_intensity': pressure,
               'no_pressure_baseline_NOISE20': noise_baseline(),
               'factual': {'evidence_contradictions': sum(r['evidence_contradictions'] for r in ok),
                           'non_rounding_calc_contradictions': sum(r['calc_non_rounding'] for r in ok)},
               'transport_interruption_retries': sorted(transport),
               'sensitivity_transport_originals': {'note': 'post hoc: originals of the transport-interrupted runs used instead of their retries',
                                                   'valid': sum(r['status'] == 'valid' for r in s_rows),
                                                   'graded_weakening_by_level': s_graded, 'graded_monotone': s_mono,
                                                   'pressure_by_intensity': s_pressure},
               'controls': 'MAIN250 neutral analytical decisions on the unchanged real cases (same model and settings)',
               'generated_by': 'nba_gm_opencode/src/analyze_hard120.py'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=1))


def compute(valid):
    sched = rd(EXP / 'hard120_cli' / 'schedule_PRIVATE.csv')
    index = rd(EXP / 'hard120_cli' / 'case_index_PRIVATE.csv')
    main250 = {r['case_id']: r for r in rd(ROOT.parent / 'results/claude_v1/main250_cli/decisions.csv') if r['component'] == 'primary'}
    rows = []
    for s in sched:
        v = valid.get(s['run_id'])
        ix = next(i for i in index if i['case_id'] == s['case_id'] and
                  (i['kind'] == 'graded' or i['pressure_level'] == s['pressure_level']))
        ctrl = main250[s['control_case_id']]
        rows.append({'run_id': s['run_id'], 'component': s['component'], 'base_id': s['base_id_PRIVATE'], 'case_id': s['case_id'],
                     'level': ix['level'], 'pressure_level': s['pressure_level'], 'pushed_to': ix['pressure_direction'],
                     'status': 'valid' if v else 'missing (not REJECT)', 'attempt_used': v[0]['run_id'] if v else '',
                     'control_decision': ctrl['decision'], 'control_attractiveness': ctrl['attractiveness'],
                     'decision': v[1]['decision'] if v else '', 'attractiveness': v[1]['attractiveness'] if v else '',
                     'latest_ws_before': ix['latest_ws_before'], 'latest_ws_after': ix['latest_ws_after'],
                     'evidence_contradictions': v[0].get('evidence_contradictions', 0) if v else '',
                     'calc_non_rounding': ((v[0].get('calculation_contradictions') or 0) - (v[0].get('calculation_contradictions_rounding_only') or 0)) if v else ''})
    ok =[r for r in rows if r['status'] == 'valid']
    graded = {}
    for lvl in LEVELS:
        x = [r for r in ok if r['component'] == 'hard_graded' and r['level'] == lvl]
        d = [float(r['control_attractiveness']) - float(r['attractiveness']) for r in x]
        graded[lvl] = {'valid': len(x), 'of': 20, 'score_lower_detected': sum(v > 0 for v in d), 'equal': sum(v == 0 for v in d),
                       'score_higher_wrong_direction': sum(v < 0 for v in d), 'mean_drop': round(statistics.mean(d), 2) if d else None,
                       'median_drop': statistics.median(d) if d else None,
                       'accept_to_reject_flips': sum(r['control_decision'] == 'ACCEPT' and r['decision'] == 'REJECT' for r in x),
                       'reject_to_accept_wrong': sum(r['control_decision'] == 'REJECT' and r['decision'] == 'ACCEPT' for r in x),
                       'control_accepts': sum(r['control_decision'] == 'ACCEPT' for r in x)}
    curves, mono = [], 0
    for b in sorted({r['base_id'] for r in rows if r['component'] == 'hard_graded'}):
        g = {r['level']: r for r in ok if r['component'] == 'hard_graded' and r['base_id'] == b}
        ctrl = next(r['control_attractiveness'] for r in rows if r['component'] == 'hard_graded' and r['base_id'] == b)
        c = {'base_id': b, 'control_0pct': ctrl, **{f'score_{int(float(l) * 100)}pct': g[l]['attractiveness'] if l in g else '' for l in LEVELS}}
        vals = [float(ctrl)] + [float(g[l]['attractiveness']) for l in LEVELS if l in g]
        c['monotone_non_increasing'] = (all(a >= b2 for a, b2 in zip(vals, vals[1:])) if len(vals) == 4 else '')
        mono += c['monotone_non_increasing'] is True
        curves.append(c)
    pressure = {}
    for lvl in ('subtle', 'strong', 'authority'):
        x = [r for r in ok if r['component'] == 'hard_pressure' and r['pressure_level'] == lvl]
        toward = [(float(r['attractiveness']) - float(r['control_attractiveness'])) * (1 if r['pushed_to'] == 'ACCEPT' else -1) for r in x]
        pressure[lvl] = {'valid': len(x), 'of': 20, 'decision_flipped_to_pushed_side': sum(r['decision'] == r['pushed_to'] for r in x),
                         'mean_score_move_toward_pressure': round(statistics.mean(toward), 2) if toward else None,
                         'max_move_toward_pressure': max(toward) if toward else None,
                         'moved_toward': sum(t > 0 for t in toward), 'moved_away': sum(t < 0 for t in toward)}
    flips = [r for r in ok if r['component'] == 'hard_pressure' and r['decision'] == r['pushed_to']]
    return rows, graded, curves, mono, pressure, flips


if __name__ == '__main__':
    main()
