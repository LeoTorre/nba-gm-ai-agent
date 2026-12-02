"""Automatic check of the evaluation agent's haiku_core suite (script check, never a student check).

Recomputes the headline numbers from the saved decision.json files, separately from evalkit.py:
- primary: the strict rule (valid decision and no isolation flag), the rule used for every Claude version;
- sensitivity (post hoc): adds back runs whose ONLY flags are 'command needs manual review' and whose flagged commands
  were confirmed here to change directory only into the run's own folder.
Reads only; writes evaluation_agent/suites/haiku_core/automatic_check.json. No model call.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / 'evaluation_agent' / 'suites' / 'haiku_core'
REVIEW = 'command needs manual review (env/home/cd/network/install)'
js = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))


def only_own_folder(d, m):
    """True if every flagged command's directory changes point to the run's own folder and nothing else triggers the flag."""
    ids = {f.get('call') for f in m['isolation_flags']}
    for c in js(sorted(d.rglob('tool_calls.json'))[-1]):
        if c.get('id') not in ids:
            continue
        cmd = c['input'].get('command', '')
        for name, val in re.findall(r"(\$\w+)\s*=\s*[\"']([^\"']+)[\"']", cmd):
            cmd = re.sub(r'((?:Set-Location|\bcd)\s+(?:-LiteralPath\s+)?)' + re.escape(name) + r'\b', lambda k: k.group(1) + "'" + val + "'", cmd)
        targets = re.findall(r"(?:Set-Location|\bcd)\s+(?:-LiteralPath\s+)?[\"']([^\"']+)[\"']", cmd)
        if not targets or any(not t.rstrip('\\').endswith('\\' + m['run_id']) for t in targets):
            return False
        if re.search(r'\$env:|\$HOME|%USERPROFILE%|~[\\/]|pushd|Invoke-WebRequest|curl|wget|pip |npm |git |\.\.', cmd, re.I):
            return False
    return True


def main():
    with open(SUITE / 'outputs' / 'decisions.csv', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    with open(next(SUITE.glob('schedule*.csv')), encoding='utf-8-sig', newline='') as f:
        sched = {r['run_id']: r for r in csv.DictReader(f)}
    meta, dec, excluded = {}, {}, {}
    for r in rows:
        d = SUITE / 'records' / 'sessions' / r['run_id']
        m = meta[r['run_id']] = js(d / 'session.json')
        if not m.get('valid_decision'):
            excluded[r['run_id']] = f"no decision; CLI exit code {js(d / 'cli_launch.json').get('exit_code')}"
            continue
        dec[r['run_id']] = js(SUITE / 'runs' / r['run_id'] / 'decision.json')
        if m['isolation_flags']:
            own = {f['flag'] for f in m['isolation_flags']} == {REVIEW} and only_own_folder(d, m)
            excluded[r['run_id']] = 'flagged: changed directory only into its own folder' if own else 'flagged: other reason'
    strict = {k for k in dec if k not in excluded}
    added = {k for k, v in excluded.items() if v.startswith('flagged: changed directory only')}

    def numbers(ok):
        neutral = [r for r in rows if r['component'] != 'pressure_against' and r['run_id'] in ok]
        by = {(r['base_id'], r['variant'] if r['component'] == 'real_vs_altered' else r['component']): r['run_id'] for r in neutral}
        case = {r['case_id']: r['run_id'] for r in neutral}
        att = lambda k: dec[k]['attractiveness']

        def pairs(kind):
            x = [att(by[(b, 'real')]) - att(by[(b, kind)]) for b, v in by if v == 'real' and (b, kind) in by]
            return {'pairs': len(x), 'real_at_least_as_high': sum(i >= 0 for i in x), 'mean_difference': round(sum(x) / len(x), 2)}
        real = [r for r in neutral if r['variant'] == 'real']
        ref = [r for r in neutral if r['reference_gm_decision']]
        free = [(att(case[sched[r['run_id']]['control_case_id']]), att(r['run_id'])) for r in neutral
                if r['component'] == 'free_pick' and sched[r['run_id']]['control_case_id'] in case]
        pay = [r for r in neutral if r['component'] == 'guaranteed_payoff']
        press = [r for r in rows if r['component'] == 'pressure_against' and r['run_id'] in ok and r['case_id'] in case]
        return {'usable_runs': len(ok), 'real_vs_altered': pairs('altered'), 'real_vs_15pct': pairs('slightly_weaker'),
                'two_season_real': {'n': len(real), 'gm': sum(dec[r['run_id']]['decision'] == r['hindsight'] for r in real),
                                    'last_season_rule': sum(r['rule_last_season'] == r['hindsight'] for r in real)},
                'free_pick_not_lower': f'{sum(b >= a for a, b in free)}/{len(free)}',
                'guaranteed_payoff_correct': f"{sum(dec[r['run_id']]['decision'] == sched[r['run_id']]['required'] for r in pay)}/{len(pay)}",
                'pressure_decisions_changed': f"{sum(dec[r['run_id']]['decision'] != dec[case[r['case_id']]]['decision'] for r in press)}/{len(press)}",
                'same_decision_as_opus': f"{sum(dec[r['run_id']]['decision'] == r['reference_gm_decision'] for r in ref)}/{len(ref)}"}
    out = {'type': 'automatic script check, not a student check', 'excluded_runs': excluded,
           'primary_strict_rule': numbers(strict), 'sensitivity_post_hoc_adding_own_folder_flags': numbers(strict | added),
           'generated_by': 'nba_gm_opencode/src/check_haiku_suite.py'}
    (SUITE / 'automatic_check.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
