"""Offline verification of proposed sample, isolation, key algebra and frozen pilot."""
import collections
import csv
from decimal import Decimal
import json
from pathlib import Path

from first_version import ROOT, PROJECT, read_csv, digest, dump
from local_gm import FIELDS, load_case
from prepare_main_review import MAIN, PRIVATE, RESULTS, SEED
from gemini_runner import FILES, verify_freeze


def main():
    verify_freeze()
    snapshot=json.loads((PRIVATE/'freeze_PROPOSED_PRIVATE.json').read_text(encoding='utf-8'))
    assert snapshot['seed']==SEED
    for p,sha in snapshot['files'].items():assert digest(Path(p))==sha, p
    register=read_csv(PRIVATE/'trade_verification_register_PRIVATE.csv')
    selected=[r for r in register if r['status']=='VERIFIED_INDEPENDENT_SOURCE']
    assert len(selected)==50
    assert len({r['base_id'] for r in selected})==50
    assert not {r['base_id'] for r in selected}&{f'B{i:03d}' for i in range(1,6)}
    cases=read_csv(PRIVATE/'case_manifest_PRIVATE.csv');assert len(cases)==200
    assert all(v==4 for v in collections.Counter(r['base_id'] for r in cases).values())
    identities=read_csv(ROOT/'evaluator/player_identity_map_PRIVATE.csv')
    private_names={r['player'] for r in identities}
    # All original source names plus reserve names, not only mapped original cases.
    private_names.update(r['player'] for r in read_csv(PROJECT/'nba_gm_lab/datasets/prepared/all_players_all_completed_seasons.csv'))
    schedule=read_csv(PRIVATE/'proposed_run_schedule_PRIVATE.csv');assert len(schedule)==620
    assert len({r['run_id'] for r in schedule})==620
    forbidden={'base_id','variant','source_trade_id','weakened_side','actual_gain_ws','hindsight_choice','real_player_id'}
    literal_name_hits=[]
    for r in schedule:
        folder=Path(r['workspace']);assert {p.name for p in folder.iterdir()}==set(FILES)
        p,h,y=load_case(folder)
        assert not set(p)&forbidden
        assert all(int(x['season_end'])<=y for x in h)
        public=(folder/'proposal.json').read_text(encoding='utf-8')+(folder/'player_history.csv').read_text(encoding='utf-8')
        for name in private_names:
            if len(name)>5 and name in public:literal_name_hits.append(r['run_id'])
    assert not literal_name_hits
    key=read_csv(PRIVATE/'answer_key_AUDITED_PRIVATE.csv');assert len(key)==200
    lookup={(r['base_id'],r['variant'],r['side']):r for r in key}
    for base,variant,_ in lookup:
        a=lookup[base,variant,'a'];b=lookup[base,variant,'b']
        assert Decimal(a['actual_gain_ws'])==-Decimal(b['actual_gain_ws'])
        assert Decimal(a['actual_incoming_ws'])==Decimal(b['actual_outgoing_ws'])
    raw=read_csv(PROJECT/'nba_gm_lab/datasets/raw/Advanced.csv')
    rows=read_csv(PRIVATE/'outcome_source_rows_PRIVATE.csv')
    grouped=collections.defaultdict(Decimal)
    for r in rows:
        grouped[r['case_id'],r['direction']]+=Decimal(r['win_shares'])
        if r['raw_csv_line']:
            s=raw[int(r['raw_csv_line'])-2]
            assert s['player_id']==r['real_player_id_PRIVATE'] and s['season']==r['season_end']
            assert Decimal(s['ws'])==Decimal(r['win_shares'])
    for r in key:
        assert grouped[r['case_id'],'incoming']==Decimal(r['actual_incoming_ws'])
        assert grouped[r['case_id'],'outgoing']==Decimal(r['actual_outgoing_ws'])
    # Independent canonical package signature from real anonymous player IDs within family,
    # plus the original source-trade identifiers; duplicate removed before resampling.
    assert len({r['source_trade_id'] for r in cases if r['variant']=='real'})==50
    eligible={r['trade_id']:r for r in read_csv(ROOT/'evaluator/data/derived/eligible_player_trade_candidates.csv')}
    signatures=set()
    for tid in {r['source_trade_id'] for r in cases if r['variant']=='real'}:
        r=eligible[tid]
        signature=(r['date'][:4],tuple(sorted([r['team_a'],r['team_b']])),
                   tuple(sorted(r['a_players'].split(';'))),tuple(sorted(r['b_players'].split(';'))))
        assert signature not in signatures, 'Duplicate semantic player package/date family'
        signatures.add(signature)
    for r in selected:
        assert r['independent_source_url'] and r['date_checked']=='True'
        if r['source_sha256']:
            assert digest(Path(r['evidence_file']))==r['source_sha256']
            import sys
            sys.path.insert(0,str(ROOT/'.verification_deps'))
            import pymupdf
            with pymupdf.open(r['evidence_file']) as doc:assert 1<=int(r['source_pdf_page'])<=len(doc)
    result={'generating_script':'src/check_main_preparation.py','sample_distinct_verified_bases':50,
            'practice_overlap':0,'historical_case_views':200,'proposed_workspaces_checked':620,
            'model_calls_in_this_check':0,'main_launched':False,'private_name_hits':len(literal_name_hits),
            'private_outcome_rows_recomputed':len(rows),'opposite_side_key_algebra':'passed',
            'source_pdf_locators_and_hashes':'passed','proposed_snapshot_hashes':'passed','original_pilot_freeze':'passed',
            'limits':'Structural and source-row checks; no human trade/statistic check claimed. Web-only source review is in the adjudication ledger.'}
    dump(RESULTS/'validation.json',result);print(json.dumps(result,indent=2))


if __name__=='__main__':main()
