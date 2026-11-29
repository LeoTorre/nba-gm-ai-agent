"""Build the student's manual check sheet for the 10 most recent main-sample trades (2009-2017).

Offline; reads the developer verification register, alteration audit and prepared player names.
Writes results/manual_checks/RECENT_TRADES_CHECK_SHEET_PRIVATE.csv (blank columns for the
student to fill) and never fills any check itself. PRIVATE: real identities; never copy into
any GM folder.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
MP = ROOT / 'evaluator' / 'main_preparation'
OUT = PROJECT / 'results' / 'manual_checks'
N = 10


def main():
    reg = [r for r in csv.DictReader(open(MP / 'trade_verification_register_PRIVATE.csv', encoding='utf-8-sig'))
           if r['status'].startswith('VERIFIED')]
    recent = sorted(reg, key=lambda r: r['canonical_date'], reverse=True)[:N]
    alts = {a['base_id']: a for a in json.load(open(MP / 'alteration_audit_PRIVATE.json', encoding='utf-8'))}
    names = {}
    with open(PROJECT / 'nba_gm_lab' / 'datasets' / 'prepared' / 'all_players_all_completed_seasons.csv', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            names.setdefault(r['player_id'], r['player'])
    rows = []
    for r in recent:
        a = alts.get(r['base_id'], {})
        side_team = r['team_a'] if a.get('affected_side') == 'a' else r['team_b']
        local = r['evidence_file'] if r.get('source_sha256') else ''
        rows.append({
            'base_id': r['base_id'], 'date': r['canonical_date'],
            'team_a': r['team_a'], 'team_a_receives': r['a_receives'].replace('•', '; ').strip('; '),
            'team_b': r['team_b'], 'team_b_receives': r['b_receives'].replace('•', '; ').strip('; '),
            'source_link': r['independent_source_url'],
            'saved_pdf': Path(local).name if local else 'none (web page only)',
            'pdf_page': r['source_pdf_page'] or '',
            'altered_version': (f"{side_team} receive {names.get(a.get('substitute_player_id_PRIVATE'), a.get('substitute_player_id_PRIVATE'))} "
                                f"instead of {names.get(a.get('original_player_id_PRIVATE'), a.get('original_player_id_PRIVATE'))} "
                                f"(last-season Win Shares {a.get('latest_substitute_ws')} vs {a.get('latest_original_ws')})") if a else '',
            # columns the STUDENT fills; left blank deliberately
            'YOU_trade_happened_as_listed (yes/no/partly)': '', 'YOU_date_correct (yes/no)': '',
            'YOU_altered_version_clearly_worse_for_that_team (yes/no/unsure)': '',
            'YOU_what_you_remember_about_this_trade': '', 'YOU_checked_on_date': '', 'YOU_notes': '',
        })
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'RECENT_TRADES_CHECK_SHEET_PRIVATE.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps({'trades': len(rows), 'years': sorted({r['date'][:4] for r in rows}),
                      'wrote': str((OUT / 'RECENT_TRADES_CHECK_SHEET_PRIVATE.csv').relative_to(PROJECT))}))


if __name__ == '__main__':
    main()
