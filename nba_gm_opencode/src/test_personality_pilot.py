"""Checks the frozen design and arithmetic; never creates synthetic model responses."""
import collections
import json
import unittest

from personality_pilot import EXPERIMENT, PUBLIC, check_freeze, sessions
from local_gm import load_case, evaluate
from calculator_mcp import calculate


class PilotTests(unittest.TestCase):
    def test_frozen_inputs(self):
        check_freeze()

    def test_balanced_factorial(self):
        records=sessions()
        self.assertEqual(len(records),54)
        self.assertEqual(len({(r['case_id'],r['personality'],r['condition'],r['repetition']) for r in records}),54)
        self.assertEqual(set(collections.Counter(r['personality'] for r in records).values()),{18})
        self.assertEqual(set(collections.Counter(r['condition'] for r in records).values()),{18})
        self.assertEqual(set(collections.Counter(r['case_id'] for r in records).values()),{18})

    def test_same_facts_and_tools_across_treatments(self):
        records=sessions()
        for case in {r['case_id'] for r in records}:
            group=[r for r in records if r['case_id']==case]
            for name in ('proposal.json','player_history.csv','calculate.py','TOOLS.md','AGENTS.md','output_schema.json'):
                self.assertEqual(len({r['input_sha256'][name] for r in group}),1)
        self.assertEqual(len({r['input_sha256']['calculate.py'] for r in records}),1)

    def test_cutoffs_and_no_answer_columns(self):
        for record in sessions():
            p,h,y=load_case(PUBLIC/record['run_id'])
            self.assertTrue(all(int(r['season_end'])<=y for r in h))
            text=''.join(f.read_text(encoding='utf-8-sig') for f in (PUBLIC/record['run_id']).iterdir())
            for forbidden in ('actual_gain_ws','hindsight_choice','weakened_side','source_trade_id','retrospective_gain'):
                self.assertNotIn(forbidden,text)

    def test_predeclared_case_characteristics(self):
        bycase={r['case_id']:PUBLIC/r['run_id'] for r in sessions()}
        self.assertLess(evaluate(bycase['C6376A77714'])[1]['projected_gain_ws'],0)
        self.assertLess(evaluate(bycase['C6376A77714'],'mean_available_3')[1]['projected_gain_ws'],0)
        self.assertGreater(evaluate(bycase['CACDDBCE3C4'])[1]['projected_gain_ws'],0)
        self.assertLess(evaluate(bycase['CACDDBCE3C4'],'mean_available_3')[1]['projected_gain_ws'],0)
        p,h,y=load_case(bycase['CC7FFDB9FD7']);q,j,z=load_case(bycase['C6376A77714'])
        self.assertEqual(p['outgoing_assets'],q['outgoing_assets']);self.assertEqual(y,z)
        incoming=p['incoming_assets'][0]['player_id'];weak=q['incoming_assets'][0]['player_id']
        for year in (y-2,y-1,y):
            better=next(r for r in h if r['player_id']==incoming and int(r['season_end'])==year)
            worse=next(r for r in j if r['player_id']==weak and int(r['season_end'])==year)
            for field in ('win_shares','bpm','minutes','games'):
                self.assertGreater(float(better[field]),float(worse[field]))

    def test_arithmetic_tool_rejects_code(self):
        self.assertAlmostEqual(calculate('2*(2.5-1.6)'),1.8)
        for expression in ("open('answer_key.csv')",'1e999','2**999999'):
            with self.assertRaises(Exception):calculate(expression)


if __name__=='__main__':unittest.main(verbosity=2)
