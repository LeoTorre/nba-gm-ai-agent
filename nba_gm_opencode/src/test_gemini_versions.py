"""Offline version/isolation/gate checks. No generation requests."""
import json
import unittest
from unittest.mock import patch

import gemini_v2 as v
from gemini_version_report import practice_gate,report
from first_version import read_csv,digest


class VersionsTests(unittest.TestCase):
    def setUp(self):v.activate()

    def test_cases_prompts_profiles_pressures_are_byte_identical(self):
        self.assertEqual(v.verify_isolation()['public_workspaces'],55)
        a=read_csv(v.V1/'proposed_schedule.csv');b=read_csv(v.EXPERIMENT/'proposed_schedule.csv')
        self.assertEqual(len(b),54)
        for x,y in zip(a,b):
            for k in ('execution_order','case_id','personality','condition','repetition'):
                self.assertEqual(x[k],y[k])

    def test_v1_failures_preserved_and_versions_separate(self):
        old=json.loads((v.V1/'runs/PRACTICE001/run_metadata.json').read_text())
        self.assertEqual(old['generation_requests_attempted'],6)
        self.assertFalse(old['valid_decision'])
        self.assertNotEqual(v.V1,v.EXPERIMENT)
        self.assertEqual(json.loads((v.EXPERIMENT/'configuration.json').read_text())['model_id'],'gemini-3.1-flash-lite')
        self.assertEqual(json.loads((v.ROOT/'gemini_v3_20261125_flash/configuration.json').read_text())['model_id'],'gemini-2.5-flash')

    def test_exhausted_connectivity_never_repeats_a_request(self):
        with patch.object(v.agent,'get_key',return_value='OFFLINE_FAKE_VALUE'),patch.object(v.agent,'make_client') as factory:
            with self.assertRaises(ValueError):v.connectivity()
            factory.assert_not_called()

    def test_practice_and_pilot_remain_unattempted_after_failed_probes(self):
        with patch.object(v.agent,'make_client') as factory:
            result=practice_gate(v)
            self.assertFalse(result['passed'])
            self.assertFalse((v.EXPERIMENT/'runs/PRACTICE001/decision.json').exists())
            factory.assert_not_called()

    def test_reports_keep_missing_decisions_null_not_rejections(self):
        summary=report(v)
        self.assertEqual(summary['completed_decisions'],0)
        self.assertEqual(summary['schema_valid_decisions'],0)
        self.assertEqual(summary['pending_runs'],54)
        rows=read_csv(v.RESULTS/'decisions.csv')
        self.assertTrue(all(r['decision']=='' for r in rows))
        self.assertTrue(all(r['attractiveness']=='' for r in rows))
        self.assertFalse(summary['main_launched'])


if __name__=='__main__':unittest.main(verbosity=2)
