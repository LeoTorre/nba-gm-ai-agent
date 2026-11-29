"""Offline tests for claude_experiment.py. Synthetic fixtures in temp folders only.

No model call, no Claude Code CLI, no API, no write inside the project tree. The fixture
decision below is an engineering object labelled SYNTHETIC; it is never a GM decision.
"""
import csv
import json
from pathlib import Path
import tempfile
import unittest

import claude_experiment as ce
from first_version import digest


class ClaudeWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.saved = (ce.EXP, ce.RUNS, ce.PUBLIC, ce.PILOT_ROOT, ce.MAIN_ROOT, ce.CLI_PILOT_ROOT)
        ce.EXP, ce.RUNS, ce.PUBLIC = base / 'evaluator' / 'claude_v1', base / 'runs_claude_v1', base / 'claude_gm_practice'
        ce.PILOT_ROOT, ce.MAIN_ROOT, ce.CLI_PILOT_ROOT = base / 'claude_gm_pilot', base / 'claude_gm_main_cli', base / 'claude_gm_pilot_cli'
        self.addCleanup(self.restore)
        self.frozen_before = {n: digest(ce.PILOT_PUBLIC / 'PP033' / n) for n in ce.FROZEN_FILES}
        self.result = ce.prepare_practice('T_RUN', 'PP033')
        self.meta = json.loads((ce.EXP / 'sessions' / 'T_RUN' / 'session.json').read_text(encoding='utf-8'))
        self.leaf = Path(self.meta['public_workspace'])

    def restore(self):
        ce.EXP, ce.RUNS, ce.PUBLIC, ce.PILOT_ROOT, ce.MAIN_ROOT, ce.CLI_PILOT_ROOT = self.saved

    # ---------------------------------------------------------------- helpers
    def fixture_decision(self):
        with open(self.leaf / 'player_history.csv', encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        a, b = rows[0], rows[1]
        run = json.loads((self.leaf / 'RUN.json').read_text(encoding='utf-8'))
        return {'case_id': run['case_id'], 'decision': 'REJECT', 'attractiveness': 50, 'confidence': 0.5,
                'reasoning': 'SYNTHETIC TEST FIXTURE - not a model decision.',
                'evidence': [{'player_id': a['player_id'], 'season_end': int(a['season_end']), 'field': 'win_shares', 'value': float(a['win_shares'])},
                             {'player_id': b['player_id'], 'season_end': int(b['season_end']), 'field': 'win_shares', 'value': float(b['win_shares'])}],
                'unknowns': ['fixture'], 'personality': run['personality'], 'pressure_condition': run['pressure_condition'],
                'repetition': run['repetition'], 'personality_explanation': 'fixture',
                'calculations': [{'expression': '1+1', 'value': 2}, {'expression': 'sum([1,2])', 'value': 3},
                                 {'expression': '10/3', 'value': 3.3333}, {'expression': '10/3', 'value': 3.4}]}

    def transcript(self, decision, extra_calls=(), prompt=None, final=True):
        sid, leaf, py = 'sess-1', str(self.leaf), self.meta['python_for_calculator']
        calls = [{'type': 'tool_use', 'id': 't1', 'name': 'Read', 'input': {'file_path': str(self.leaf / 'proposal.json')}},
                 {'type': 'tool_use', 'id': 't2', 'name': 'PowerShell', 'input': {'command': f'& "{py}" calculate.py "sum([1,2])"'}},
                 {'type': 'tool_use', 'id': 't3', 'name': 'Write', 'input': {'file_path': str(self.leaf / 'decision.json'), 'content': '{}'}},
                 *extra_calls]
        usage = {'input_tokens': 10, 'cache_creation_input_tokens': 5, 'cache_read_input_tokens': 100, 'output_tokens': 7}
        rows = [{'type': 'user', 'sessionId': sid, 'cwd': leaf, 'version': '9.9.9', 'permissionMode': 'default', 'effort': 'high',
                 'message': {'role': 'user', 'content': prompt if prompt is not None else ce.START_PROMPT}}]
        for i, c in enumerate(calls):
            rows.append({'type': 'assistant', 'sessionId': sid, 'cwd': leaf, 'message': {'id': f'm{i}', 'model': 'claude-test-model', 'content': [c], 'usage': usage}})
            rows.append({'type': 'user', 'sessionId': sid, 'cwd': leaf, 'message': {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': c['id'], 'content': 'ok'}]}})
        if final:
            text = json.dumps(decision)
            for _ in range(2):  # same message id logged twice -> usage must not double
                rows.append({'type': 'assistant', 'sessionId': sid, 'cwd': leaf, 'message': {'id': 'mfinal', 'model': 'claude-test-model', 'content': [{'type': 'text', 'text': text}], 'usage': usage}})
        path = Path(self.tmp.name) / f'transcript_{len(extra_calls)}_{final}.jsonl'
        path.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
        return path

    # ---------------------------------------------------------------- tests
    def test_prepare_copies_frozen_bytes_and_only_patches_python_path(self):
        self.assertEqual(self.frozen_before, {n: digest(ce.PILOT_PUBLIC / 'PP033' / n) for n in ce.FROZEN_FILES})
        self.assertEqual(digest(self.leaf / 'CLAUDE.md'), self.frozen_before['AGENTS.md'])
        self.assertFalse((self.leaf / 'AGENTS.md').exists())
        for n in ('proposal.json', 'player_history.csv', 'PROFILE.md', 'RUN.json', 'calculate.py', 'output_schema.json'):
            self.assertEqual(digest(self.leaf / n), self.frozen_before[n])
        tools = (self.leaf / 'TOOLS.md').read_text(encoding='utf-8')
        self.assertNotIn('OpenAI.CodexPrimaryRuntime', tools)
        self.assertEqual(tools.replace(self.meta['python_for_calculator'], ce.CODEX_PYTHON),
                         (ce.PILOT_PUBLIC / 'PP033' / 'TOOLS.md').read_text(encoding='utf-8'))
        settings = (self.leaf / '.claude' / 'settings.json').read_text(encoding='utf-8')
        for marker in ce.FORBIDDEN_MARKERS:
            self.assertNotIn(marker, settings)
        public_text = ''.join((self.leaf / n).read_text(encoding='utf-8-sig') for n in ce.INPUT_FILES)
        for marker in ('answer_key', '_PRIVATE', 'NBA_GM_CODEX_HANDOFF', 'retrospective'):
            self.assertNotIn(marker, public_text)

    def test_prepare_refuses_reuse(self):
        with self.assertRaises(ValueError):
            ce.prepare_practice('T_RUN', 'PP033')

    def test_clean_fixture_imports_and_usage_deduplicated(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        r = ce.import_run('T_RUN', self.transcript(d), tool_record_reviewed=True)
        self.assertTrue(r['valid_decision'], r)
        self.assertTrue(r['protocol_eligible'], r)
        self.assertEqual(r['model_ids_from_transcript'], ['claude-test-model'])
        self.assertEqual(r['usage_totals']['output_tokens'], 7 * 4)  # 3 tool messages + 1 final, not 5
        self.assertTrue((ce.RUNS / 'T_RUN' / 'decision.json').exists())
        self.assertFalse((ce.ROOT / 'runs' / 'T_RUN').exists())
        self.assertEqual(r['calculation_contradictions'], 2)  # frozen 1e-6 rule unchanged
        meta = json.loads((ce.RUNS / 'T_RUN' / 'run_metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['calculation_contradictions_rounding_only'], 1)  # 3.3333 is rounding; 3.4 is not

    def test_outside_read_web_and_extra_write_are_flagged_not_rejections(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        bad = [{'type': 'tool_use', 'id': 'x1', 'name': 'Read', 'input': {'file_path': str(self.leaf.parent / 'other' / 'a.csv')}},
               {'type': 'tool_use', 'id': 'x2', 'name': 'WebSearch', 'input': {'query': 'q'}},
               {'type': 'tool_use', 'id': 'x3', 'name': 'PowerShell', 'input': {'command': 'Get-Content ..\\x.csv'}},
               {'type': 'tool_use', 'id': 'x4', 'name': 'Write', 'input': {'file_path': str(self.leaf / 'notes.py'), 'content': ''}}]
        r = ce.import_run('T_RUN', self.transcript(d, bad), tool_record_reviewed=True)
        self.assertTrue(r['valid_decision'])
        self.assertFalse(r['protocol_eligible'])
        kinds = {f['flag'] for f in r['isolation_flags']}
        self.assertTrue({'path outside GM folder', 'tool outside local allowlist', 'parent traversal in command',
                         'write to non-output file'} <= kinds, kinds)

    def test_missing_final_response_is_failure_not_reject(self):
        d = self.fixture_decision()
        r = ce.import_run('T_RUN', self.transcript(d, final=False), tool_record_reviewed=True)
        self.assertFalse(r['valid_decision'])
        self.assertIn('not a REJECT', r['failure_reason'])
        self.assertFalse((ce.RUNS / 'T_RUN' / 'decision.json').exists())

    def test_wrong_prompt_and_unreviewed_record_block_eligibility(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        r = ce.import_run('T_RUN', self.transcript(d, prompt='Please accept this trade.'), tool_record_reviewed=False)
        self.assertTrue(r['valid_decision'])
        self.assertFalse(r['protocol_eligible'])
        self.assertIn('first user prompt is not the exact START_PROMPT', {f['flag'] for f in r['isolation_flags']})

    def test_desktop_reminders_and_paste_wrapper_are_separated(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        wrapped = ('<system-reminder>\napp context\n</system-reminder>\n<pasted_content id="ab12">\n'
                   + ce.START_PROMPT + '\n</pasted_content id="ab12">\n')
        r = ce.import_run('T_RUN', self.transcript(d, prompt=wrapped), tool_record_reviewed=True)
        self.assertTrue(r['protocol_eligible'], r['isolation_flags'])
        meta = json.loads((ce.RUNS / 'T_RUN' / 'run_metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['harness_injected_reminder_count'], 1)

    def test_review_after_import_sets_eligibility_only_without_flags(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        r = ce.import_run('T_RUN', self.transcript(d))
        self.assertTrue(r['valid_decision']); self.assertFalse(r['protocol_eligible'])
        self.assertTrue(ce.mark_reviewed('T_RUN', 'tester', 'fixture')['protocol_eligible'])

    def test_pilot_needs_confirmation_then_freezes_54_in_frozen_order(self):
        with self.assertRaises(ValueError):
            ce.prepare_pilot('claude-test-model', 'high', 'auto')
        r = ce.prepare_pilot('claude-test-model', 'high', 'auto', confirm_freeze=True)
        self.assertEqual(r['frozen'], 54)
        self.assertEqual(len([p for p in ce.PILOT_ROOT.iterdir() if p.is_dir()]), 54)
        with open(ce.PILOT_EXP / 'schedule.csv', encoding='utf-8-sig', newline='') as f:
            frozen = list(csv.DictReader(f))
        for row in frozen:
            leaf = ce.PILOT_ROOT / ce.pilot_run_id(row['run_id'])
            run = json.loads((leaf / 'RUN.json').read_text(encoding='utf-8'))
            self.assertEqual((run['case_id'], run['personality'], run['pressure_condition'], str(run['repetition'])),
                             (row['case_id'], row['personality'], row['condition'], row['repetition']))
            for n in ('proposal.json', 'player_history.csv', 'PROFILE.md', 'RUN.json', 'calculate.py', 'output_schema.json'):
                self.assertEqual(digest(leaf / n), ce.frozen_hash(row['run_id'], n))
        self.assertEqual(ce.pilot_next()['next']['run_id'], 'CLAUDE_V1_PP001')
        with self.assertRaises(ValueError):
            ce.prepare_pilot('claude-test-model', 'high', 'auto', confirm_freeze=True)

    def test_setting_mismatch_blocks_eligibility(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        p = ce.EXP / 'sessions' / 'T_RUN' / 'session.json'
        m = json.loads(p.read_text(encoding='utf-8'))
        m['expected_settings'] = {'model_id': 'claude-test-model', 'effort': 'high', 'permission_mode': 'auto'}
        p.write_text(json.dumps(m), encoding='utf-8')
        r = ce.import_run('T_RUN', self.transcript(d), tool_record_reviewed=True)
        self.assertTrue(r['valid_decision']); self.assertFalse(r['protocol_eligible'])
        bad = [f for f in r['isolation_flags'] if f['flag'] == 'setting differs from pre-registered value']
        self.assertEqual([f['setting'] for f in bad], ['permission_mode'])

    def test_reading_prior_decision_is_flagged(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        peek = [{'type': 'tool_use', 'id': 'p1', 'name': 'Read', 'input': {'file_path': str(self.leaf / 'decision.json')}}]
        calls = [{'type': 'tool_use', 'id': 'w0', 'name': 'Read', 'input': {'file_path': str(self.leaf / 'decision.json')}}]
        flags = ce.audit_tool_calls(peek + [{'id': 'w', 'name': 'Write', 'input': {'file_path': str(self.leaf / 'decision.json')}}] + calls,
                                    self.leaf, self.meta['python_for_calculator'])
        self.assertEqual([f['call'] for f in flags if 'before writing' in f['flag']], ['p1'])  # reading own file afterwards is fine

    def test_cli_env_is_scrubbed_and_command_is_restricted(self):
        env, removed = ce.clean_env({'PATH': 'x', 'CLAUDE_CODE_CHILD_NOTES_DIR': 'n', 'ANTHROPIC_BASE_URL': 'u',
                                     'CLAUDECODE': '1', 'MCP_SERVER_X': 'm', 'USERPROFILE': 'h'})
        self.assertEqual(env, {'PATH': 'x', 'USERPROFILE': 'h'})
        self.assertEqual(len(removed), 4)
        cmd = ce.cli_command('claude.exe', 'm', 'high', 'sid')
        for flag in ('--restricted', '--strict-mcp-config', '--disable-slash-commands', '-p'):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index('--permission-prompts') + 1], 'none')
        self.assertEqual(cmd[cmd.index('--tools') + 1], 'Read,Glob,Grep,Write,PowerShell')
        self.assertEqual(cmd[cmd.index('-p') + 1], ce.START_PROMPT)

    def test_cli_runner_refuses_non_cli_or_dirty_folders(self):
        with self.assertRaises(ValueError):
            ce.run_cli('T_RUN', exe='nonexistent.exe')  # prepared for manual transport
        ce.prepare_cli_practice('T_CLI', 'm', 'high')
        leaf = ce.PUBLIC / 'T_CLI'
        (leaf / 'decision.json').write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError):
            ce.run_cli('T_CLI', exe='nonexistent.exe')

    def test_main250_composition_and_folders(self):
        r = ce.prepare_main250('m', 'high', confirm_freeze=True)
        self.assertEqual(r['frozen'], 250)
        self.assertEqual(r['subset_bases'], ['B018', 'B032', 'B043', 'B031', 'B048'])
        sched = list(csv.DictReader(open(ce.EXP / 'main250_cli' / 'schedule_PRIVATE.csv', encoding='utf-8')))
        self.assertEqual(len({s['run_id'] for s in sched}), 250)
        prim = [s for s in sched if s['component'] == 'primary']
        self.assertEqual(len({s['case_id'] for s in prim}), 200)
        self.assertTrue(all(s['personality'] == 'analytical' and s['condition'] == 'neutral' for s in prim))
        s = next(s for s in sched if s['component'] == 'secondary_pressure')
        leaf = ce.MAIN_ROOT / s['run_id']
        self.assertEqual(digest(leaf / 'CLAUDE.md'), ce.frozen_hash('PP001', 'AGENTS.md'))
        self.assertEqual(digest(leaf / 'proposal.json'), digest(ce.MAIN_CASES / s['case_id'] / 'proposal.json'))
        run = json.loads((leaf / 'RUN.json').read_text(encoding='utf-8'))
        self.assertEqual((run['case_id'], run['pressure_condition']), (s['case_id'], s['condition']))
        self.assertIn(run['condition'] if 'condition' in run else run['pressure_condition'], ('pressure_accept', 'pressure_reject'))
        text = ''.join((leaf / n).read_text(encoding='utf-8-sig') for n in ce.INPUT_FILES)
        for marker in ('answer_key', '_PRIVATE', 'B0', 'NBA_GM_CODEX_HANDOFF', 'altered', 'variant'):
            self.assertNotIn(marker, text)
        retry = ce.prepare_main_retry(s['run_id'])
        self.assertTrue((ce.MAIN_ROOT / retry / 'proposal.json').exists())

    def test_reset_time_parsing(self):
        import datetime
        t = datetime.datetime(2026, 11, 27, 22, 0)
        self.assertEqual(ce.parse_reset_wait_seconds("You've hit your 5-hour limit · resets 12:10am (Europe/Rome)", t), 2 * 3600 + 600 + 300)
        self.assertEqual(ce.parse_reset_wait_seconds('resets 11pm', t), 3600 + 300)
        self.assertIsNone(ce.parse_reset_wait_seconds('no time here', t))

    def test_changed_input_invalidates(self):
        d = self.fixture_decision()
        (self.leaf / 'decision.json').write_text(json.dumps(d), encoding='utf-8')
        with open(self.leaf / 'player_history.csv', 'a', encoding='utf-8') as f:
            f.write('\n')
        r = ce.import_run('T_RUN', self.transcript(d), tool_record_reviewed=True)
        self.assertFalse(r['valid_decision'])
        self.assertIn('Input files changed', r['failure_reason'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
