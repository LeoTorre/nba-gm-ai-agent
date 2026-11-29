"""Offline mocks only: no Gemini API requests and no saved experimental decisions."""
import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gemini_agent as agent
import gemini_runner as runner
import gemini_safe_archive as archive
from local_gm import evaluate


class GeminiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / 'run'
        self.workspace = runner.EXPERIMENT / 'inputs' / 'PRACTICE001'
        self.case = agent.PublicCaseTools(self.workspace)
        _, self.types = agent.sdk()

    def evidence(self):
        return json.loads((runner.EXPERIMENT / 'billing_evidence.json').read_text(encoding='utf-8'))

    def test_free_guard_rejects_paid_unknown_and_stale(self):
        good = self.evidence(); agent.check_billing(good)
        for key, value in [('billing_tier', 'Paid'), ('paid_billing_configured', True), ('model_id', 'another-model'), ('source', None)]:
            bad = dict(good); bad[key] = value
            with self.assertRaises(ValueError): agent.check_billing(bad)
        with self.assertRaises(ValueError):
            agent.check_billing(good, datetime.datetime.fromisoformat(good['verified_utc']) + datetime.timedelta(days=2))

    def test_frozen_schedule_and_case_isolation(self):
        runner.verify_freeze()
        rows = runner.read_csv(runner.EXPERIMENT / 'proposed_schedule.csv')
        original = runner.read_csv(runner.CODEX_EXPERIMENT / 'schedule.csv')
        self.assertEqual(len(rows), 54)
        for new, old in zip(rows, original):
            for key in ('case_id', 'personality', 'condition', 'repetition', 'execution_order'):
                self.assertEqual(new[key], old[key])
        counts = {'read_case': 0, 'get_player_history': 0, 'calculate': 0}
        with self.assertRaises(ValueError): self.case.call('get_player_history', {'player_id': 'PRIVATE_PLAYER'}, counts)
        with self.assertRaises(ValueError): self.case.call('read_file', {'path': '../evaluator/answer_key.csv'}, counts)
        with self.assertRaises(ValueError): self.case.call('calculate', {'expression': "__import__('os').environ"}, counts)

    def response(self, calls):
        return self.types.GenerateContentResponse(
            candidates=[self.types.Candidate(content=self.types.Content(role='model', parts=[
                self.types.Part(function_call=self.types.FunctionCall(name=name, args=args, id='call-'+str(i)))
                for i, (name, args) in enumerate(calls)]))], model_version=agent.MODEL,
            usage_metadata=self.types.GenerateContentResponseUsageMetadata(prompt_token_count=5, candidates_token_count=4, thoughts_token_count=2, total_token_count=11))

    def fixture_responses(self):
        # Clearly a disposable engineering fixture, never an experiment response.
        decision, _ = evaluate(self.workspace)
        decision.update({k: self.case.run[k] for k in ('personality', 'pressure_condition', 'repetition')})
        decision.update(personality_explanation='Disposable offline mock fixture.',
                        calculations=[{'expression': '2.5-1.6', 'value': 0.9}, {'expression': '2*(2.5-1.6)', 'value': 1.8}])
        return [self.response([('read_case', {})]),
                self.response([('get_player_history', {'player_id': self.case.history[0]['player_id']})]),
                self.response([('calculate', {'expression': '2.5-1.6'}), ('calculate', {'expression': '2*(2.5-1.6)'})]),
                self.response([('submit_decision', decision)])]

    def execute(self, responses):
        class Fake:
            def __init__(self): self.models = self; self.calls = 0; self.closed = False
            def generate_content(self, **kwargs):
                self.calls += 1
                value = responses.pop(0)
                if isinstance(value, Exception): raise value
                return value
            def close(self): self.closed = True
        client = Fake()
        with patch.object(agent, 'get_key', return_value='TEST_ONLY_NOT_A_REAL_KEY'), patch.dict(agent.SETTINGS, minimum_request_spacing_seconds=0):
            state = agent.run_conversation(self.workspace, self.output, 'Offline fixture', runner.SYSTEM, lambda: None, client_factory=lambda key: client)
        return state, client

    def test_complete_fixture_usage_and_completed_resume_does_not_call_again(self):
        state, client = self.execute(self.fixture_responses())
        self.assertEqual(state['status'], 'completed'); self.assertEqual(client.calls, 4)
        self.assertEqual(agent.usage_summary(state)['sum_reported']['total_token_count'], 44)
        state2, client2 = self.execute([])
        self.assertEqual(state2['status'], 'completed'); self.assertEqual(client2.calls, 0)
        for file in self.output.glob('*.json'):
            self.assertNotIn('TEST_ONLY_NOT_A_REAL_KEY', file.read_text(encoding='utf-8'))

    def test_429_defers_and_does_not_become_rejection(self):
        class Quota(Exception): code = 429
        state, client = self.execute([Quota('sensitive error text must not be logged')])
        self.assertEqual(state['status'], 'rate_limited'); self.assertEqual(client.calls, 1)
        self.assertFalse((self.output / 'decision.json').exists())
        _, client2 = self.execute([]); self.assertEqual(client2.calls, 0)
        self.assertNotIn('sensitive error text', (self.output / 'checkpoint.json').read_text(encoding='utf-8'))

    def test_uncertain_remote_outcome_is_not_automatically_repeated(self):
        state, _ = self.execute([TimeoutError('do not repeat automatically')])
        self.assertEqual(state['status'], 'request_uncertain')
        _, client2 = self.execute([]); self.assertEqual(client2.calls, 0)

    def test_explicit_503_is_deferred_with_failed_attempt_retained(self):
        class Unavailable(Exception): code = 503
        state, client = self.execute([Unavailable('not logged')])
        self.assertEqual(state['status'], 'service_unavailable')
        self.assertEqual(state['requests_attempted'], 1)
        self.assertEqual(state['requests_completed'], 0)
        _, client2 = self.execute([]); self.assertEqual(client2.calls, 0)
        self.assertFalse((self.output / 'decision.json').exists())

    def test_secret_redaction_and_signature_roundtrip(self):
        file = Path(self.temp.name) / 'redacted.json'
        agent.save(file, {'text': 'prefix PRIVATE_TEST_VALUE suffix'}, 'PRIVATE_TEST_VALUE')
        self.assertNotIn('PRIVATE_TEST_VALUE', file.read_text())
        value = {'thought_signature': b'\xff\x00\xab'}
        self.assertEqual(agent.unpack(agent.pack(value)), value)

    def test_transfer_filters_credentials_and_refuses_live_secret(self):
        source = Path(self.temp.name) / 'source'; source.mkdir()
        (source / '.env').write_text('excluded test secret')
        (source / 'credentials.json').write_text('excluded credentials')
        (source / 'public.txt').write_text('safe public content')
        target = Path(self.temp.name) / 'safe.zip'
        self.assertEqual(archive.create(target, source, secret='LIVE_TEST_SECRET'), 1)
        (source / 'public.txt').write_text('LIVE_TEST_SECRET')
        with self.assertRaises(ValueError):
            archive.create(Path(self.temp.name) / 'refused.zip', source, secret='LIVE_TEST_SECRET')


if __name__ == '__main__': unittest.main(verbosity=2)
