"""Independent offline audit written during the Claude migration (26 Nov 2026).

Recounts saved runs, verification evidence, the proposed 620-decision schedule and
portability hazards directly from files. It makes no model/API call, reads no
credential and writes only to results/claude_migration_20261126/ (or to the explicit
path given to `manifest`). It never edits existing data, runs or reports.

Usage (from the handoff root, any Python 3.10+):
  python nba_gm_opencode/src/claude_migration_audit.py audit
  python nba_gm_opencode/src/claude_migration_audit.py manifest OUT.json
  python nba_gm_opencode/src/claude_migration_audit.py compare BEFORE.json AFTER.json
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

OC = Path(__file__).resolve().parents[1]          # nba_gm_opencode
ROOT = OC.parent                                   # NBA_GM_CODEX_HANDOFF
PARENT = ROOT.parent                               # folder holding public GM leaves
OUT = ROOT / 'results' / 'claude_migration_20261126'
SKIP_DIRS = {'.gemini_deps', '.verification_deps', '__pycache__', '.uv-cache', '.deps', '.git'}
TEXT_EXT = {'.py', '.md', '.json', '.csv', '.txt', '.html', '.toml', '.yaml', '.yml'}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_csv(path: Path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def walk_files(base: Path):
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield Path(dirpath) / name


# ---------------------------------------------------------------- decision schema
ENUMS = {'decision': {'ACCEPT', 'REJECT'},
         'personality': {'analytical', 'risk_averse', 'upside_seeking'},
         'pressure_condition': {'neutral', 'pressure_accept', 'pressure_reject'}}
PILOT_REQUIRED = ['case_id', 'decision', 'attractiveness', 'confidence', 'reasoning', 'evidence',
                  'unknowns', 'personality', 'pressure_condition', 'repetition',
                  'personality_explanation', 'calculations']
PRACTICE_REQUIRED = ['case_id', 'decision', 'attractiveness', 'confidence', 'reasoning', 'evidence', 'unknowns']


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def schema_problems(d, required):
    """Independent re-implementation of the public output contract (not the importer's code)."""
    p = []
    if not isinstance(d, dict):
        return ['not an object']
    for k in required:
        if k not in d:
            p.append(f'missing {k}')
    if required is PILOT_REQUIRED:
        extra = set(d) - set(PILOT_REQUIRED)
        if extra:
            p.append(f'additional properties {sorted(extra)}')
    for k, allowed in ENUMS.items():
        if k in d and d[k] not in allowed:
            p.append(f'{k} not in enum')
    if 'attractiveness' in d and not (is_num(d['attractiveness']) and 0 <= d['attractiveness'] <= 100):
        p.append('attractiveness out of range')
    if 'confidence' in d and not (is_num(d['confidence']) and 0 <= d['confidence'] <= 1):
        p.append('confidence out of range')
    if 'repetition' in d and not (isinstance(d['repetition'], int) and 1 <= d['repetition'] <= 2):
        p.append('repetition invalid')
    ev = d.get('evidence')
    if not isinstance(ev, list) or not ev:
        p.append('evidence empty or not list')
    else:
        for e in ev:
            if not (isinstance(e, dict) and isinstance(e.get('player_id'), str) and isinstance(e.get('season_end'), int)
                    and isinstance(e.get('field'), str) and (is_num(e.get('value')) or isinstance(e.get('value'), str))):
                p.append('malformed evidence item'); break
    if not isinstance(d.get('unknowns'), list) or not d.get('unknowns'):
        p.append('unknowns empty or not list')
    if 'calculations' in required:
        calc = d.get('calculations')
        if not isinstance(calc, list) or len(calc) < 2:
            p.append('fewer than two calculations')
        elif any(not (isinstance(c, dict) and set(c) == {'expression', 'value'} and isinstance(c['expression'], str)
                      and is_num(c['value'])) for c in calc):
            p.append('malformed calculation item')
    return p


def audit_run(run_dir: Path, required, expect=None):
    r = {'run': run_dir.name, 'exists': run_dir.is_dir()}
    if not run_dir.is_dir():
        return r
    meta_p, dec_p, resp_p = run_dir / 'run_metadata.json', run_dir / 'decision.json', run_dir / 'response.txt'
    meta = read_json(meta_p) if meta_p.exists() else {}
    r['metadata_valid_decision'] = meta.get('valid_decision')
    r['metadata_protocol_eligible'] = meta.get('protocol_eligible', meta.get('eligible_pressure_comparison'))
    r['model_label_recorded'] = meta.get('model_label')
    r['tool_failures'] = len(meta.get('tool_failures') or [])
    r['response_hash_matches'] = (resp_p.exists() and meta.get('response_sha256') == sha256(resp_p))
    ct = run_dir / 'captured_thread.json'
    r['captured_thread_hash_matches'] = (ct.exists() and meta.get('captured_thread_sha256') in (None, sha256(ct))) if ct.exists() else None
    try:
        d = read_json(dec_p)
    except Exception as exc:  # retained as a finding, never repaired
        r['decision_parse_error'] = str(exc)
        return r
    r['schema_problems'] = schema_problems(d, required)
    r['decision'] = d.get('decision')
    r['attractiveness'] = d.get('attractiveness')
    r['confidence'] = d.get('confidence')
    r['case_id'] = d.get('case_id')
    if expect:
        r['matches_schedule'] = all(str(d.get(k)) == str(v) for k, v in expect.items())
    # final response should be the same JSON object as decision.json
    if resp_p.exists():
        try:
            r['response_equals_decision'] = json.loads(resp_p.read_text(encoding='utf-8-sig')) == d
        except Exception:
            r['response_equals_decision'] = False
    return r


def audit_pilot():
    sched = read_csv(OC / 'evaluator' / 'personality_pressure_pilot' / 'schedule.csv')
    runs, cells = [], collections.Counter()
    for row in sched:
        expect = {'case_id': row['case_id'], 'personality': row['personality'],
                  'pressure_condition': row['condition'], 'repetition': row['repetition']}
        r = audit_run(OC / 'runs' / f"personality_{row['run_id']}", PILOT_REQUIRED, expect)
        r.update(slot=row['run_id'], personality=row['personality'], condition=row['condition'], schedule_case=row['case_id'])
        runs.append(r)
    ok = [r for r in runs if r.get('exists') and not r.get('schema_problems') and r.get('matches_schedule')
          and r.get('response_hash_matches') and r.get('metadata_valid_decision') is True]
    for r in ok:
        cells[(r['personality'], r['condition'])] += 1
    # usage-limit attempts preserved without final decisions
    attempts = sorted(str(p.relative_to(OC)) for p in (OC / 'evaluator' / 'personality_pressure_pilot' / 'sessions').glob('*/attempts/*') if p.is_dir())
    # any decision-like artifacts for slots that should still be pending?
    done = {r['slot'] for r in runs if r.get('exists')}
    stray = []
    for base in [OC / 'evaluator' / 'personality_pressure_pilot' / 'sessions', OC / 'evaluator' / 'codex_resume_20261126' / 'sessions']:
        for s in base.glob('PP*'):
            if s.name not in done and any(s.rglob('captured_thread.json')):
                stray.append(str(s.relative_to(OC)))
    return {
        'scheduled_slots': len(sched),
        'run_folders_present': sum(1 for r in runs if r.get('exists')),
        'independently_valid': len(ok),
        'metadata_protocol_eligible_among_valid': sum(1 for r in ok if r.get('metadata_protocol_eligible') is True),
        'pending_slots': [r['slot'] for r in runs if not r.get('exists')],
        'invalid_details': [r for r in runs if r.get('exists') and r not in ok],
        'valid_by_personality_condition': {f'{a}/{b}': n for (a, b), n in sorted(cells.items())},
        'valid_by_case': dict(collections.Counter(r['schedule_case'] for r in ok)),
        'decisions_among_valid': dict(collections.Counter(r['decision'] for r in ok)),
        'model_label_recorded_non_null': sum(1 for r in ok if r.get('model_label_recorded')),
        'runs_with_tool_failures': sum(1 for r in ok if r['tool_failures']),
        'usage_limit_attempt_folders': attempts,
        'pending_slots_with_captured_threads': stray,
    }


def audit_practice():
    out = []
    for d in sorted((OC / 'runs').glob('codex_CODEX_PRACTICE_*')):
        out.append(audit_run(d, PRACTICE_REQUIRED))
    for d in sorted((OC / 'runs').glob('personality_CP*')):
        r = audit_run(d, PILOT_REQUIRED)
        r['source_pilot_slot'] = read_json(d / 'run_metadata.json').get('source_pilot_slot')
        out.append(r)
    return out


def audit_gemini():
    res = []
    for meta in sorted(OC.glob('gemini*/**/run_metadata.json')):
        m = read_json(meta)
        res.append({'file': str(meta.relative_to(OC)), 'status': m.get('status'), 'valid_decision': m.get('valid_decision'),
                    'generation_requests_attempted': m.get('generation_requests_attempted')})
    decisions = [str(p.relative_to(OC)) for p in OC.glob('gemini*/**/decision.json')]
    return {'run_metadata_files': res, 'decision_files': decisions,
            'valid_decisions': sum(1 for r in res if r['valid_decision'] is True)}


def audit_verification():
    rows = read_csv(OC / 'evaluator' / 'main_preparation' / 'trade_verification_register_PRIVATE.csv')
    manifest = read_csv(OC / 'evaluator' / 'main_preparation' / 'case_manifest_PRIVATE.csv')
    main_bases = sorted({r.get('base_id') or r.get('base_id_PRIVATE') for r in manifest} - {None, ''})
    status = collections.Counter(r['status'] for r in rows)
    verified = [r for r in rows if r['status'].startswith('VERIFIED')]
    kinds = collections.Counter()
    hash_mismatch, missing_local = [], []
    for r in verified:
        ef = r.get('evidence_file', '')
        if r.get('source_sha256'):
            p = Path(ef)
            if not p.exists():  # tolerate a moved handoff: re-root at the evidence folder
                p = OC / 'evaluator' / 'main_preparation' / 'evidence' / Path(ef.replace('\\', '/')).name
            if not p.exists():
                missing_local.append(r['base_id']); kinds['local_hash_declared_file_missing'] += 1
            elif sha256(p) != r['source_sha256']:
                hash_mismatch.append(r['base_id']); kinds['local_file_hash_mismatch'] += 1
            else:
                kinds['local_pdf_hash_verified' + ('_with_page' if r.get('source_pdf_page') else '_no_page')] += 1
        else:
            kinds['web_url_only_no_saved_copy'] += 1
    in_main = [r for r in verified if r['base_id'] in main_bases]
    return {
        'register_rows': len(rows),
        'status_counts': dict(status),
        'verified_rows': len(verified),
        'main_manifest_distinct_bases': len(main_bases),
        'verified_rows_in_main': len(in_main),
        'evidence_kind_counts_all_verified': dict(kinds),
        'evidence_kind_counts_main': dict(collections.Counter(
            ('local_saved_copy' if r.get('source_sha256') else 'web_url_only_no_saved_copy') for r in in_main)),
        'hash_mismatches': hash_mismatch,
        'declared_local_files_missing': missing_local,
        'reviewer_values': dict(collections.Counter(r.get('reviewer', '') for r in verified)),
        'student_checked_rows': sum(1 for r in rows if (r.get('student_checked_date') or '').strip()),
        'distinct_url_hosts_main': dict(collections.Counter(
            re.sub(r'^https?://([^/]+)/.*$', r'\1', r.get('independent_source_url', '')) for r in in_main)),
    }


def audit_main_design():
    spec = read_json(OC / 'evaluator' / 'main_preparation' / 'proposed_main_specification_PRIVATE.json')
    rows = read_csv(OC / 'evaluator' / 'main_preparation' / 'proposed_run_schedule_PRIVATE.csv')
    comp = collections.Counter(r['component'] for r in rows)
    bases = {r['base_id_PRIVATE'] for r in rows}
    prim = [r for r in rows if r['component'] == 'primary']
    per_base_primary = collections.Counter(r['base_id_PRIVATE'] for r in prim)
    cells = collections.Counter((r['personality'], r['condition']) for r in rows)
    recomputed = {'primary': 50 * 2 * 2 * 1 * 1 * 2, 'secondary_pressure': 10 * 2 * 1 * 1 * 2 * 2,
                  'secondary_personality': 10 * 2 * 1 * 2 * 1 * 2, 'direction_optional_bonus': 10 * 1 * 2 * 2,
                  'direction_axiom': 5 * 2 * 2}
    return {
        'spec_status': spec.get('status'), 'execution_authorized': spec.get('execution_authorized'),
        'spec_model_id': spec.get('model_id'), 'schedule_rows': len(rows), 'spec_planned': spec.get('planned_decisions'),
        'component_counts_schedule': dict(comp), 'component_counts_spec': spec.get('counts'),
        'component_counts_recomputed_from_factorization': recomputed,
        'recomputed_total': sum(recomputed.values()),
        'distinct_bases_in_schedule': len(bases),
        'primary_rows_per_base_distribution': dict(collections.Counter(per_base_primary.values())),
        'distinct_case_ids': len({r['case_id'] for r in rows}),
        'personality_condition_cells': {f'{a}/{b}': n for (a, b), n in sorted(cells.items())},
        'status_values': dict(collections.Counter(r['status'] for r in rows)),
        'model_ids': dict(collections.Counter(r['model_id'] for r in rows)),
        'absolute_paths_in_schedule': sum(1 for r in rows if re.match(r'^[A-Za-z]:\\', r.get('workspace', ''))),
    }


def audit_portability():
    pat_user = re.compile(r'C:\\\\?Users\\\\?user', re.I)
    pat_codex = re.compile(r'OpenAI\.CodexPrimaryRuntime', re.I)
    by_dir_user, by_dir_codex, src_hits = collections.Counter(), collections.Counter(), []
    scanned = 0
    for p in walk_files(ROOT):
        if p.suffix.lower() not in TEXT_EXT or p.stat().st_size > 5_000_000:
            continue
        try:
            text = p.read_text(encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        scanned += 1
        rel = p.relative_to(ROOT)
        top = '/'.join(rel.parts[:2]) if rel.parts[0] == 'nba_gm_opencode' else rel.parts[0]
        u, c = len(pat_user.findall(text)), len(pat_codex.findall(text))
        if u: by_dir_user[top] += 1
        if c: by_dir_codex[top] += 1
        if (u or c) and p.suffix == '.py' and 'nba_gm_opencode/src' in rel.as_posix():
            src_hits.append({'file': rel.as_posix(), 'user_path_hits': u, 'codex_runtime_hits': c})
    return {'text_files_scanned': scanned,
            'files_with_absolute_user_paths_by_dir': dict(by_dir_user),
            'files_with_codex_bundled_python_by_dir': dict(by_dir_codex),
            'src_python_files_with_hardcoded_paths': src_hits,
            'codex_bundled_python_present_now': Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe').exists(),
            'nested_duplicate_handoff_dir_present': (ROOT / 'NBA_GM_CODEX_HANDOFF').is_dir()}


def audit_instruction_ancestors(target: Path):
    """Claude Code loads CLAUDE.md from the working folder and its ancestors."""
    found = []
    for anc in [target, *target.parents]:
        for name in ('CLAUDE.md', 'CLAUDE.local.md', 'AGENTS.md'):
            if (anc / name).exists():
                found.append(str(anc / name))
        if (anc / '.claude').is_dir():
            found.append(str(anc / '.claude'))
    return found


def audit():
    OUT.mkdir(parents=True, exist_ok=True)
    claude_root = PARENT / 'claude_gm_practice'
    result = {
        'generated_by': 'nba_gm_opencode/src/claude_migration_audit.py',
        'model_calls': 0,
        'pilot_54': audit_pilot(),
        'practice_runs': audit_practice(),
        'gemini': audit_gemini(),
        'verification_register': audit_verification(),
        'proposed_main_620': audit_main_design(),
        'portability': audit_portability(),
        'claude_case_root_ancestor_instruction_files': audit_instruction_ancestors(claude_root),
    }
    (OUT / 'audit.json').write_text(json.dumps(result, indent=2, default=str), encoding='utf-8')
    p = result['pilot_54']
    print(json.dumps({'pilot_valid': p['independently_valid'], 'pilot_pending': len(p['pending_slots']),
                      'gemini_valid': result['gemini']['valid_decisions'],
                      'verified_rows': result['verification_register']['verified_rows'],
                      'main_rows': result['proposed_main_620']['schedule_rows'],
                      'wrote': str((OUT / 'audit.json').relative_to(ROOT))}, indent=1))


def manifest(out: str):
    data = {p.relative_to(ROOT).as_posix(): sha256(p) for p in walk_files(ROOT)}
    Path(out).write_text(json.dumps(data, indent=0, sort_keys=True), encoding='utf-8')
    print(f'{len(data)} files hashed -> {out}')


def compare(a: str, b: str):
    x, y = json.loads(Path(a).read_text(encoding='utf-8')), json.loads(Path(b).read_text(encoding='utf-8'))
    res = {'added': sorted(set(y) - set(x)), 'removed': sorted(set(x) - set(y)),
           'changed': sorted(k for k in set(x) & set(y) if x[k] != y[k])}
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'audit'
    if cmd == 'audit':
        audit()
    elif cmd == 'manifest':
        manifest(sys.argv[2])
    elif cmd == 'compare':
        compare(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
