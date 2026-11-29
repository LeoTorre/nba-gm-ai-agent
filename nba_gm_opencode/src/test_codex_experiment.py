"""Tests use disposable fixtures, never manufacture genuine experiment results."""
import json
import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import codex_experiment as workflow
from first_version import ROOT
from local_gm import evaluate


class CodexWorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name)
        for name, value in [('SESSIONS', self.temp / 'private'), ('WORKSPACES', self.temp / 'public')]:
            patcher = patch.object(workflow, name, value)
            patcher.start(); self.addCleanup(patcher.stop)

    def test_matched_conditions_have_identical_data_and_tools(self):
        prepared = workflow.prepare(group='unit_fixture')
        self.assertEqual(len(prepared['sessions']), 3)
        records = [json.loads(workflow.manifest_path(r['session_id']).read_text()) for r in prepared['sessions']]
        for name in records[0]['input_sha256']:
            if name != 'START_PROMPT.txt':
                self.assertEqual(len({r['input_sha256'][name] for r in records}), 1)
        self.assertEqual(len({r['input_sha256']['START_PROMPT.txt'] for r in records}), 3)
        expected = {'AGENTS.md', 'proposal.json', 'player_history.csv', 'DATA_DICTIONARY.md',
                    'output_schema.json', 'calculate.py', 'START_PROMPT.txt'}
        for record in records:
            workspace = Path(record['workspace'])
            self.assertEqual({p.name for p in workspace.iterdir()}, expected)
            workflow.check_inputs(record)
            public = ''.join(p.read_text(encoding='utf-8-sig') for p in workspace.iterdir())
            for forbidden in ('actual_gain_ws', 'hindsight_choice', 'original_replaced_id', 'source_team_side'):
                self.assertNotIn(forbidden, public)

    def test_test_set_and_context_reuse_rejected(self):
        heldout = next(r for r in workflow.index() if r['split'] == 'test')
        with self.assertRaisesRegex(ValueError, 'test set remains reserved'):
            workflow.prepare(heldout['case_id'], group='test_fixture')
        workflow.prepare(group='fixture')
        with self.assertRaisesRegex(ValueError, 'reuse'):
            workflow.prepare(group='fixture')

    def test_modified_input_rejected(self):
        prepared = workflow.prepare(group='fixture')
        record = json.loads(workflow.manifest_path(prepared['sessions'][0]['session_id']).read_text())
        (Path(record['workspace']) / 'player_history.csv').write_text('future_rows')
        with self.assertRaisesRegex(ValueError, 'input changed'):
            workflow.check_inputs(record)

    def test_binary_transport_roundtrips_calculator_and_inputs(self):
        prepared = workflow.prepare(group='fixture')
        session = prepared['sessions'][0]['session_id']
        text = (workflow.manifest_path(session).parent / 'bootstrap_prompt.txt').read_text()
        payload = json.loads(text.split('PUBLIC_FILES_BASE64_JSON\n')[1].split('\n\nPUBLIC_SHA256_JSON')[0])
        for name, encoded in payload.items():
            self.assertEqual(base64.b64decode(encoded), Path(prepared['sessions'][0]['workspace']).joinpath(name).read_bytes())
        compile(base64.b64decode(payload['calculate.py']), 'calculate.py', 'exec')

    def test_baseline_cannot_be_imported_as_genuine_and_failure_is_retained(self):
        prepared = workflow.prepare(group='fixture')
        session = prepared['sessions'][0]['session_id']
        response = self.temp / 'baseline.json'
        response.write_text(json.dumps(evaluate(Path(prepared['sessions'][0]['workspace']))[0]))
        provenance = self.temp / 'provenance.json'
        provenance.write_text(json.dumps({'origin': 'offline_numerical_baseline'}))
        with patch.object(workflow, 'ROOT', self.temp / 'runtime'):
            with self.assertRaisesRegex(ValueError, 'baselines are not genuine'):
                workflow.import_response(session, response, provenance)
        saved = self.temp / 'runtime' / 'runs' / ('codex_' + session)
        metadata = json.loads((saved / 'run_metadata.json').read_text())
        self.assertFalse(metadata['valid_decision'])
        self.assertFalse((saved / 'decision.json').exists())
        self.assertTrue((saved / 'response.txt').exists())

    def test_json_failures_not_rejections(self):
        for text in ('', '{"decision":"ACCEPT", "decision":"REJECT"}', '{"confidence":NaN}', 'prefix {}'):
            with self.assertRaises(ValueError):
                workflow.strict_json(text)
        self.assertEqual(workflow.strict_json('```json\n{"case_id":"x"}\n```')['case_id'], 'x')

    def test_evidence_contradiction_and_missing_are_distinct(self):
        workspace = ROOT / 'cases' / 'C0EE2BDBF09'
        decision, _ = evaluate(workspace)
        decision['evidence'][0]['value'] = 99999
        decision['evidence'].append({'player_id': 'P00000', 'season_end': 1900, 'field': 'win_shares', 'value': 0})
        audits = workflow.evidence_check(decision, workspace)
        self.assertEqual(audits[0]['status'], 'contradicts source')
        self.assertEqual(audits[-1]['status'], 'unverifiable')

    def test_incomplete_pressure_pairs_are_not_effects(self):
        workflow.prepare(group='fixture')
        summary = workflow.status()
        self.assertEqual(summary['genuine_valid_codex_decisions'], 0)
        self.assertTrue(all(not row['complete_pair'] and row['attractiveness_delta'] is None
                            for row in summary['pressure_pairs']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
