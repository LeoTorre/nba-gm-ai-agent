"""Recheck local-run file allowlists, saved hashes, schemas and review HTML syntax."""
from html.parser import HTMLParser
import json

from first_version import ROOT, AUDIT, digest, dump
from local_gm import load_case
from validate_output import validate


def main():
    successes = []
    for path in sorted((ROOT / 'local_runs').glob('*/run_metadata.json')):
        metadata = json.loads(path.read_text())
        workspace = path.parent / 'workspace'
        expected = {'proposal.json', 'player_history.csv', 'AGENTS.md', 'output_schema.json'}
        if metadata['run_kind'] == 'opencode_prepared_only':
            expected |= {'calculator_mcp.py', 'opencode.json', '.opencode'}
        if {p.name for p in workspace.iterdir()} != expected:
            raise ValueError(f'Unexpected workspace files: {workspace}')
        for name, saved_hash in metadata['input_sha256'].items():
            if digest(workspace / name) != saved_hash:
                raise ValueError(f'Input changed: {workspace / name}')
        load_case(workspace)
        if metadata['status'] == 'completed_offline':
            decision = json.loads((path.parent / 'decision.json').read_text())
            validate(decision, json.loads((workspace / 'output_schema.json').read_text()))
            report = path.parent / 'review.html'
            HTMLParser().feed(report.read_text(encoding='utf-8'))
            successes.append({'run': path.parent.name, 'method': metadata['baseline_method'],
                              'status': metadata['status'], 'review_file': str(report)})
    summary = {'generating_script': 'nba_gm_opencode/src/verify_local_runs.py',
               'successful_offline_demos': successes,
               'workspace_file_allowlists_and_input_hashes_checked': True,
               'review_check': 'HTML parser only; not a browser visual inspection',
               'model_calls': 0, 'formal_model_results': 0,
               'test_log': 'results/development_audit/tests.txt',
               'audit_file': 'results/development_audit/audit.json'}
    dump(AUDIT / 'first_version_checks.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
