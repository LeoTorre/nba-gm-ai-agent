"""Verify public inputs and imported Codex records without any model calls."""
from html.parser import HTMLParser
import json
from pathlib import Path

from first_version import ROOT, PROJECT, digest, dump
from codex_experiment import SESSIONS, check_inputs
from validate_output import validate


def main():
    records = []
    for path in sorted(SESSIONS.glob('*/session.json')):
        metadata = json.loads(path.read_text(encoding='utf-8'))
        check_inputs(metadata)
        row = {'session_id': metadata['session_id'], 'prepared_inputs_unchanged': True,
               'split': metadata['split'], 'valid_decision': metadata.get('valid_decision', False)}
        if metadata.get('valid_decision'):
            out = Path(metadata['imported_run'])
            run = json.loads((out / 'run_metadata.json').read_text(encoding='utf-8'))
            decision = json.loads((out / 'decision.json').read_text(encoding='utf-8'))
            validate(decision, json.loads((Path(metadata['workspace']) / 'output_schema.json').read_text(encoding='utf-8')))
            if digest(out / 'response.txt') != run['response_sha256'] or digest(out / 'codex_provenance.json') != run['provenance_sha256']:
                raise ValueError('Imported response/provenance changed')
            provenance = json.loads((out / 'codex_provenance.json').read_text(encoding='utf-8'))
            actual = Path(provenance['actual_workspace'])
            hashes = {name: digest(actual / name) == expected for name, expected in metadata['input_sha256'].items()}
            row['actual_byte_hash_matches'] = hashes
            row['protocol_deviations'] = run.get('protocol_deviations', [])
            if not row['protocol_deviations'] and not all(hashes.values()):
                raise ValueError('Clean run input hash mismatch')
            HTMLParser().feed((out / 'review.html').read_text(encoding='utf-8'))
            row['html_parser_check'] = 'passed; no browser visual inspection claimed'
        records.append(row)
    report = {'generating_script': 'nba_gm_opencode/src/verify_codex_workflow.py',
              'sessions': records, 'all_practice_only': all(r['split'] == 'practice' for r in records),
              'original_raw_and_code_audit': 'results/development_audit/audit.json',
              'test_logs': ['results/development_audit/tests.txt', 'results/development_audit/codex_tests.txt']}
    dump(PROJECT / 'results' / 'codex_practice' / 'final_checks.json', report)
    print(json.dumps({'prepared_sessions_checked': len(records),
                      'imported_decisions_checked': sum(r['valid_decision'] for r in records),
                      'all_practice_only': report['all_practice_only']}, indent=2))


if __name__ == '__main__':
    main()
