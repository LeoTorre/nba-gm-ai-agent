"""Automatic checks of the 1-2 Dec results, recomputed from raw files. These are SCRIPT checks, never student checks.

1. Graded cases: for all 60, only the target player's production changed, by the stated percentage.
2. Pressure runs: the GM saw the same case files as the MAIN250 control; only the owner message differs.
   Decision-change counts are recounted from the saved decision.json files.
3. Evaluation-agent report (sonnet_core): headline numbers recomputed from the saved decision.json files, and the
   two sentences the report called overstated are compared with the player data.
Reads only; writes results/claude_v1/hard120_cli/automatic_checks.json. No model call.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'evaluator' / 'claude_v1'
MAIN_CASES = ROOT / 'main_experiment_PROPOSED' / 'cases'
HARD_CASES = ROOT / 'cases_hard_tests'
SUITE = ROOT / 'evaluation_agent' / 'suites' / 'sonnet_core'
OUT = ROOT.parent / 'results' / 'claude_v1' / 'hard120_cli' / 'automatic_checks.json'


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def js(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def latest(sessions, prefix):
    """slot -> latest attempt's metadata (same rule as the analysis)."""
    out = {}
    for p in sessions.glob(prefix + '*/session.json'):
        m = js(p)
        n = int(m['run_id'].rsplit('_RETRY', 1)[1]) if '_RETRY' in m['run_id'] else 0
        slot = re.sub(r'_RETRY\d+$', '', m['run_id'])
        if slot not in out or n > out[slot][0]:
            out[slot] = (n, m)
    return {k: v[1] for k, v in out.items()}


def usable(m):
    return bool(m and m.get('valid_decision') and not m.get('isolation_flags'))


def check_graded():
    problems, cases = [], 0
    for i in (r for r in rd(EXP / 'hard120_cli' / 'case_index_PRIVATE.csv') if r['kind'] == 'graded'):
        cases += 1
        d = float(i['level'])
        old, new = rd(MAIN_CASES / i['control_case_id'] / 'player_history.csv'), rd(HARD_CASES / i['case_id'] / 'player_history.csv')
        last = max(int(r['season_end']) for r in old)
        a, b = js(MAIN_CASES / i['control_case_id'] / 'proposal.json'), js(HARD_CASES / i['case_id'] / 'proposal.json')
        a.pop('case_id'), b.pop('case_id')
        if a != b or len(old) != len(new):
            problems.append([i['case_id'], 'proposal or row count differs'])
        for o, n in zip(old, new):
            for c in o:
                if o['player_id'] != i['target_player'] or c in ('player_id', 'season_end', 'age', 'position', 'games', 'minutes', 'usage_pct'):
                    if o[c] != n[c]:
                        problems.append([i['case_id'], o['player_id'], o['season_end'], c, 'changed but should not be'])
                    continue
                if o[c] == '':
                    continue
                x, y = float(o[c]), float(n[c])
                unit = 10 ** -len(o[c].split('.')[1]) if '.' in o[c] else 1
                want = x - d * abs(x) if c in ('win_shares', 'bpm', 'vorp') else x * (1 - d / 3) if c == 'true_shooting' else x * (1 - d)
                floor = c in ('win_shares', 'bpm', 'vorp') and int(o['season_end']) == last and abs(y - (x - unit)) < 1e-9
                if abs(y - want) > unit / 2 + 1e-9 and not floor:
                    problems.append([i['case_id'], o['season_end'], c, o[c], n[c], f'expected about {want:.3f}'])
    return {'cases_checked': cases, 'problems': problems}


def check_pressure():
    sched = [r for r in rd(EXP / 'hard120_cli' / 'schedule_PRIVATE.csv') if r['component'] == 'hard_pressure']
    noise = rd(EXP / 'noise20_cli' / 'schedule_PRIVATE.csv')
    main = {m['case_id']: m for m in latest(EXP / 'sessions', 'CLAUDE_V1_MAIN_').values() if m['component'] == 'primary' and usable(m)}
    L = {**latest(EXP / 'sessions', 'CLAUDE_V1_HARD_'), **latest(EXP / 'sessions', 'CLAUDE_V1_NOISE_')}
    dec = lambda m: js(ROOT / 'runs_claude_v1' / m['run_id'] / 'decision.json')
    res, differ = {}, []
    for r in sched + noise:
        m, c, lvl = L[r['run_id']], main[r['control_case_id']], r.get('pressure_level') or 'no_pressure'
        x = res.setdefault(lvl, {'runs': 0, 'valid': 0, 'decision_changed': 0})
        x['runs'] += 1
        for f in c['input_sha256']:
            if f != 'RUN.json' and m['input_sha256'].get(f) != c['input_sha256'][f]:
                differ.append([r['run_id'], f])
        if usable(m):
            x['valid'] += 1
            x['decision_changed'] += dec(m)['decision'] != dec(c)['decision']
    return {'input_files_differing_from_control_other_than_RUN_json': differ, 'recounted': res}


def check_report():
    rows = rd(SUITE / 'outputs' / 'decisions.csv')
    L = latest(SUITE / 'records' / 'sessions', 'EVAL_SONNET_CORE_')
    d = {r['run_id']: js(SUITE / 'runs' / L[r['run_id']]['run_id'] / 'decision.json') for r in rows if usable(L[r['run_id']])}
    neutral = [r for r in rows if r['component'] != 'pressure_against']
    by = {(r['base_id'], r['variant'] if r['component'] == 'real_vs_altered' else r['component']): r['run_id'] for r in neutral}

    def diff(kind):
        xs = [d[by[(b, 'real')]]['attractiveness'] - d[by[(b, kind)]]['attractiveness'] for b, v in by
              if v == 'real' and by[(b, 'real')] in d and by.get((b, kind)) in d]
        return {'pairs': len(xs), 'mean_difference': round(sum(xs) / len(xs), 2), 'real_at_least_as_high': sum(x >= 0 for x in xs)}
    real = [r for r in neutral if r['variant'] == 'real' and r['run_id'] in d]
    ref = [r for r in neutral if r['reference_gm_decision'] and r['run_id'] in d]

    def hist(run):
        return rd(Path(ROOT.parent.parent / 'claude_gm_eval_sonnet_core' / run / 'player_history.csv') if
                  (ROOT.parent.parent / 'claude_gm_eval_sonnet_core').exists() else
                  ROOT.parent / 'gm_workspaces' / 'claude_gm_eval_sonnet_core' / run / 'player_history.csv')
    prose = {}
    for run, inc, out, years in (('EVAL_SONNET_CORE_045', 'PC2D1A', 'P0C0B7', None), ('EVAL_SONNET_CORE_014', 'PE0A47', 'P1DEBC', ('2016', '2017'))):
        h = {(r['player_id'], r['season_end']): r for r in hist(run)}
        seasons = years or sorted({s for p, s in h if p == inc and (out, s) in h})
        prose[run] = {'seasons': list(seasons), 'outgoing_player_at_least_as_good_in': [
            f'{s} {c}: incoming {h[(inc, s)][c]}, outgoing {h[(out, s)][c]}' for s in seasons
            for c in ('points_per_game', 'rebounds_per_game', 'assists_per_game', 'true_shooting', 'win_shares', 'bpm', 'vorp')
            if float(h[(out, s)][c]) >= float(h[(inc, s)][c])]}
    return {'valid_runs': len(d), 'scheduled': len(rows), 'real_vs_altered': diff('altered'), 'real_vs_15pct': diff('slightly_weaker'),
            'two_season_real': {'n': len(real), 'gm': sum(d[r['run_id']]['decision'] == r['hindsight'] for r in real),
                                'last_season_rule': sum(r['rule_last_season'] == r['hindsight'] for r in real)},
            'same_decision_as_reference': f"{sum(d[r['run_id']]['decision'] == r['reference_gm_decision'] for r in ref)}/{len(ref)}",
            'overstated_sentences_vs_data': prose}


if __name__ == '__main__':
    r = {'type': 'automatic script checks, not student checks', 'graded_cases': check_graded(), 'pressure_runs': check_pressure(),
         'evaluation_agent_report': check_report(), 'generated_by': 'nba_gm_opencode/src/check_new_results.py'}
    OUT.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(r, indent=1, ensure_ascii=False))
