"""Local-only provider provenance and credential check. Makes no API request."""
import json
from pathlib import Path
import zipfile

from gemini_agent import get_key, save, utc
from gemini_runner import EXPERIMENT, ROOT, PROJECT, verify_freeze
from first_version import digest


def main():
    verify_freeze()
    key = get_key(); needle = key.encode('utf-8')
    scanned = 0; matching_files = 0; zip_entries = 0
    for path in PROJECT.rglob('*'):
        if not path.is_file() or path.is_symlink(): continue
        if any(p in ('.git', '.gemini_deps', '.verification_deps', '__pycache__', 'node_modules') for p in path.parts): continue
        scanned += 1
        if path.suffix.lower() == '.zip':
            with zipfile.ZipFile(path) as archive:
                for name in archive.namelist():
                    zip_entries += 1
                    matching_files += needle in archive.read(name)
        else:
            matching_files += needle in path.read_bytes()
    output = EXPERIMENT / 'runs' / 'PRACTICE001'
    state = json.loads((output / 'checkpoint.json').read_text(encoding='utf-8'))
    # Correct only harness classification, never model text or attempted-call records.
    for path in (output / 'run_metadata.json', EXPERIMENT / 'sessions' / 'PRACTICE001' / 'manifest.json'):
        value = json.loads(path.read_text(encoding='utf-8')); value['pilot'] = False
        if 'model_kind' in value and not value['valid_decision']:
            value['model_kind'] = 'gemini_attempt_without_valid_decision'
        save(path, value, key)
    record = {'checked_utc': utc(), 'frozen_inputs_and_original_codex_design': 'unchanged',
              'credential_scan': {'files_scanned': scanned, 'archive_entries_scanned': zip_entries,
                                  'live_key_occurrences': int(matching_files)},
              'practice': {'status': state['status'], 'requests_attempted': state['requests_attempted'],
                           'requests_completed': state['requests_completed'],
                           'valid_decisions': int(state['status'] == 'completed'), 'errors': state['errors']},
              'gemini_pilot_decisions_completed': 0, 'gemini_pilot_launched': False,
              'harness_notes': ['After first explicit HTTP 503, added delayed resumption for explicit 503 only; original failed attempt retained. Timeout/lost responses remain uncertain.',
                                'No changes to model ID, settings, case facts, profiles, pressure wording, randomization or scoring.'],
              'source_sha256': {p.name: digest(p) for p in (ROOT / 'src').glob('gemini*.py')}}
    save(EXPERIMENT / 'local_audit.json', record, key)
    print(json.dumps(record, indent=2))
    if matching_files: raise SystemExit(1)


if __name__ == '__main__': main()
