"""Offline safety and arithmetic checks; no model or network required."""
import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from calculator_mcp import calculate
from first_version import ROOT, index, case_path, prepare
from local_gm import evaluate, load_case
from validate_output import validate


class FirstVersionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        source = ROOT / 'cases' / 'C0EE2BDBF09'
        for name in ('proposal.json', 'player_history.csv'):
            shutil.copy2(source / name, self.folder / name)

    def mutate_history(self, change):
        path = self.folder / 'player_history.csv'
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream); fields = reader.fieldnames; rows = list(reader)
        change(rows, fields)
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)

    def test_arithmetic_against_direct_latest_source_sum(self):
        p, rows, year = load_case(self.folder)
        # Separate calculation from raw CSV observations, no outcomes or evaluator keys.
        latest = {r['player_id']: float(r['win_shares']) for r in rows if int(r['season_end']) == year}
        expected = 2 * (sum(latest[a['player_id']] for a in p['incoming_assets']) -
                        sum(latest[a['player_id']] for a in p['outgoing_assets']))
        decision, trace = evaluate(self.folder)
        self.assertAlmostEqual(trace['projected_gain_ws'], expected)
        self.assertEqual(decision['decision'], 'ACCEPT' if expected > 0 else 'REJECT')

    def test_future_season_rejected(self):
        self.mutate_history(lambda rows, fields: rows[0].update(season_end='2099'))
        with self.assertRaisesRegex(ValueError, 'cutoff'):
            load_case(self.folder)

    def test_private_column_rejected(self):
        self.mutate_history(lambda rows, fields: fields.append('future_ws'))
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            load_case(self.folder)

    def test_missing_latest_value_not_zero(self):
        self.mutate_history(lambda rows, fields: rows[0].update(win_shares=''))
        with self.assertRaisesRegex(ValueError, 'Missing latest'):
            evaluate(self.folder)

    def test_duplicate_season_rejected(self):
        self.mutate_history(lambda rows, fields: rows.append(dict(rows[0])))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            load_case(self.folder)

    def test_unrecognized_asset_rejected(self):
        path = self.folder / 'proposal.json'
        proposal = json.loads(path.read_text())
        proposal['incoming_assets'].append({'asset_type': 'real_draft_pick', 'value': 100})
        path.write_text(json.dumps(proposal))
        with self.assertRaisesRegex(ValueError, 'Unsupported asset'):
            load_case(self.folder)

    def test_heldout_execution_and_path_escape_rejected(self):
        heldout = next(r for r in index() if r['split'] == 'test')
        with self.assertRaisesRegex(ValueError, 'practice cases only'):
            prepare(heldout['case_id'], 'neutral')
        with self.assertRaisesRegex(ValueError, 'escapes'):
            case_path({'case_folder': '../evaluator'})

    def test_all_practice_cases_repeat_and_match_schema(self):
        schema = json.loads((ROOT / 'gm_agent' / 'output_schema.json').read_text())
        cases = [r for r in index() if r['split'] == 'practice']
        self.assertEqual(len(cases), 30)
        for row in cases:
            for method in ('last_season', 'mean_available_3'):
                result = evaluate(case_path(row), method)
                self.assertEqual(result, evaluate(case_path(row), method))
                validate(result[0], schema)

    def test_invalid_output_rejected(self):
        schema = json.loads((ROOT / 'gm_agent' / 'output_schema.json').read_text())
        for key, value in [('decision', 'MAYBE'), ('confidence', float('nan')),
                           ('attractiveness', 101), ('confidence', True), ('evidence', [{}])]:
            decision, _ = evaluate(self.folder)
            decision[key] = value
            with self.assertRaises(ValueError):
                validate(decision, schema)

    def test_bonus_cannot_reduce_score_or_reverse_accept(self):
        for row in index():
            if row['variant'] != 'free_pick':
                continue
            base = ROOT / 'cases' / row['baseline_case_id']
            for method in ('last_season', 'mean_available_3'):
                original, _ = evaluate(base, method)
                bonus, _ = evaluate(case_path(row), method)
                self.assertGreaterEqual(bonus['attractiveness'], original['attractiveness'])
                if original['decision'] == 'ACCEPT':
                    self.assertEqual(bonus['decision'], 'ACCEPT')

    def test_calculator_forbids_code_and_nonfinite(self):
        self.assertEqual(calculate('2 * (10.7 - sum([2.4, 6.5]))'), 3.599999999999998)
        for expression in ("__import__('os').getcwd()", 'open(1)', '1e999', '1/0', '[1,2][0]'):
            with self.assertRaises(Exception):
                calculate(expression)


if __name__ == '__main__':
    unittest.main(verbosity=2)
