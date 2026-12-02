"""CLAUDE-V1-CLI-NOISE20: neutral repeat control for the HARD120 pressure test (user-approved 2 Dec 2026).

Why: HARD120 pressure runs were compared with ONE MAIN250 neutral run per case. Those 20 cases were chosen because
their neutral score was closest to 50, so some decisions may flip between runs with no pressure at all.
Design: the same 20 cases (identical case files, already frozen in cases_hard_tests/), the same GM, model, settings
and transport, analytical profile, NEUTRAL owner message (the frozen pilot wording), run once more each.
Measure: how often the decision differs from the MAIN250 control, and how the score moves in the direction the
owner pushed in HARD120. This is the no-pressure baseline for the HARD120 flip counts.
Written and frozen after HARD120 finished and after its pressure flip counts were seen (stated in the write-up).
Missing/failed runs are never REJECT. Usage: python noise_tests.py prepare --confirm-freeze | run | status
"""
import csv
import json
import random
import sys

import claude_experiment as ce
import hard_tests as ht

SEED = 2026120202
NOISE_ROOT = ce.PROJECT.parent / 'claude_gm_noise_cli'
NOISE_DIR = ce.EXP / 'noise20_cli'
VERSION_SUFFIX, KIND, PREFIX = '-CLI-NOISE20', 'claude_cli_noise20', 'CLAUDE_V1_NOISE_'
ce.EXTRA_KINDS[KIND] = {'root': NOISE_ROOT, 'cases': ht.HARD_CASES, 'case_hash': ht.hard_case_hash, 'version': VERSION_SUFFIX}


def prepare(confirm_freeze=False):
    if not confirm_freeze:
        raise SystemExit('Refusing without --confirm-freeze')
    if (NOISE_DIR / 'freeze.json').exists():
        raise SystemExit('NOISE20 already frozen; never overwrite')
    index = [i for i in ht.rd(ht.HARD_DIR / 'case_index_PRIVATE.csv') if i['kind'] == 'pressure' and i['pressure_level'] == 'subtle']
    if len(index) != 20:
        raise SystemExit('expected 20 pressure cases')
    sched = [{'component': 'noise_repeat', 'case_id': i['case_id'], 'base_id_PRIVATE': i['base_id'], 'personality': 'analytical',
              'condition': 'neutral', 'repetition': 2, 'variant_PRIVATE': 'real', 'control_case_id': i['control_case_id'],
              'hard_pushed_to': i['pressure_direction']} for i in index]
    random.Random(SEED).shuffle(sched)
    expected = {'model_id': 'claude-opus-5-5', 'effort': 'high', 'permission_mode': 'auto'}
    NOISE_DIR.mkdir(parents=True)
    for n, s in enumerate(sched, 1):
        s['execution_order'], s['run_id'] = n, f'{PREFIX}{n:03d}'
        ce.build_main_run(s['run_id'], s, expected, root=NOISE_ROOT, cases=ht.HARD_CASES, case_hash=ht.hard_case_hash,
                          version=VERSION_SUFFIX, kind=KIND)
    cols = ['execution_order', 'run_id', 'component', 'case_id', 'base_id_PRIVATE', 'variant_PRIVATE', 'personality',
            'condition', 'control_case_id', 'hard_pushed_to', 'repetition']
    with open(NOISE_DIR / 'schedule_PRIVATE.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(sched)
    ce.dump(NOISE_DIR / 'specification_PRIVATE.json', {
        'experimental_version': ce.VERSION + VERSION_SUFFIX, 'created_utc': ce.now(), 'planned_decisions': len(sched),
        'requested_by': 'user, 2 Dec 2026 ("Yes, add them"): no-pressure baseline for HARD120 pressure flips',
        'design': __doc__, 'seed': SEED, 'expected_settings': expected, 'start_prompt': ce.START_PROMPT,
        'timing_note': 'designed after HARD120 results were seen; it can only weaken, never strengthen, the HARD120 pressure claim',
        'missing': 'Failures never REJECT; usage-limit stops retried in fresh folders; GM format failures kept, not retried',
        'source_code_sha256': {'noise_tests.py': ce.digest(ce.Path(__file__)), 'hard_tests.py': ce.digest(ce.Path(ht.__file__)),
                               'claude_experiment.py': ce.digest(ce.Path(ce.__file__))}})
    files = [NOISE_DIR / 'specification_PRIVATE.json', NOISE_DIR / 'schedule_PRIVATE.csv'] + [p for p in NOISE_ROOT.rglob('*') if p.is_file()]
    ce.dump(NOISE_DIR / 'freeze.json', {'frozen_utc': ce.now(), 'files': {str(p): ce.digest(p) for p in files}})
    return {'frozen': len(sched), 'root': str(NOISE_ROOT), 'model_calls': 0}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if cmd == 'prepare':
        print(json.dumps(prepare('--confirm-freeze' in sys.argv), indent=1))
    elif cmd == 'run':
        print(json.dumps({'noise20': ce.run_main_batch(prefix=PREFIX)}), flush=True)
    else:
        import collections
        st = collections.Counter(json.loads(p.read_text(encoding='utf-8'))['status'] for p in (ce.EXP / 'sessions').glob(PREFIX + '*/session.json'))
        print(json.dumps(dict(st), indent=1))


if __name__ == '__main__':
    main()
