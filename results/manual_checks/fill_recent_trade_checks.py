"""Fill an assistant-labelled copy of the requested checklist, not a human audit."""
from pathlib import Path
import csv
import hashlib
import json
import logging
import re
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
EVALUATOR = PROJECT / 'nba_gm_opencode/evaluator'
SOURCE = HERE / 'RECENT_TRADES_CHECK_SHEET_PRIVATE.csv'
OUTPUT = HERE / 'RECENT_TRADES_CHECK_SHEET_ASSISTANT_FILLED_PRIVATE.csv'

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

before = SOURCE.read_bytes()
rows = read(SOURCE)
original_fields = list(rows[0])
assert len(rows) == 10 and len({r['base_id'] for r in rows}) == 10
register = {r['base_id']: r for r in read(EVALUATOR / 'main_preparation/trade_verification_register_PRIVATE.csv')}
alterations = {r['base_id']: r for r in read(EVALUATOR / 'alteration_checks.csv')}
logging.getLogger('pypdf').setLevel(logging.ERROR)
pdf_cache = {}

# Read the exact cited pages rather than treating the previous verification flag as sufficient.
pdf_terms = {
    'B028': ('July 25', 'Nicholson', 'Crabbe'),
    'B016': ('7/6', 'Oladipo', 'Sabonis', 'George'),
    'B054': ('Aug. 29', 'Kravtsov', 'Ish Smith', 'Butler'),
    'B031': ('July 24', 'Ellington', 'Cunningham'),
    'B014': ('July 12, 2012', 'Collison', 'Dahntay Jones', 'Mahinmi'),
    'B020': ('July 11, 2012', 'Williams', 'Harris'),
    'B012': ('July 14', 'Barbosa', 'Dwayne Jones'),
    'B013': ('August 13', 'Richardson', 'Blount'),
}

names = {
    'B028': ('Andrew Nicholson', 'Allen Crabbe'),
    'B016': ('Victor Oladipo + Domantas Sabonis', 'Paul George'),
    'B054': ('Caron Butler', 'Ish Smith + Viacheslav Kravtsov'),
    'B041': ('Brandon Knight + Khris Middleton + Viacheslav Kravtsov', 'Brandon Jennings'),
    'B031': ('Wayne Ellington', 'Dante Cunningham'),
    'B014': ('Darren Collison + Dahntay Jones', 'Ian Mahinmi'),
    'B020': ('Devin Harris', 'Marvin Williams'),
    'B053': ('Marco Belinelli', 'Julian Wright'),
    'B012': ('Leandro Barbosa + Dwayne Jones', 'Hedo Turkoglu'),
    'B013': ('Quentin Richardson', 'Mark Blount'),
}
affected = {
    'B028': 'Nets', 'B016': 'Thunder', 'B054': 'Bucks', 'B041': 'Pistons',
    'B031': 'Timberwolves', 'B014': 'Mavericks', 'B020': 'Jazz',
    'B053': 'Hornets', 'B012': 'Suns', 'B013': 'Heat',
}
specific = {
    'B028': 'This supports a lower numerical rating for the Nets. The simplified player-only case does not establish the real trade\'s salary or contract value.',
    'B016': 'Keep Oladipo and Sabonis together in the outgoing package. Judge using the pre-trade data, not remembered later career success.',
    'B054': 'Keep Ish Smith and Kravtsov unchanged on the other side. Treat the replacement as an observed production downgrade, not a guaranteed forecast.',
    'B041': 'Keep all three players in Detroit\'s outgoing package. Do not use Middleton\'s later career to justify the pre-trade judgment. July 31 is the official completion date; July 30 in the old archive was the reported agreement.',
    'B031': 'The true-shooting difference is only 0.001, so it is weak evidence alone. Lower total production and fewer games provide the clearer numerical distinction.',
    'B014': 'Dahntay Jones stays in the incoming package and Mahinmi stays outgoing. Equal games do not imply equal production. Use the verified July 12 completion date rather than July 11 in the old archive.',
    'B020': 'The WS gap supports lower attraction for Utah, but team fit could affect the final decision. Do not treat the changed name alone as evidence.',
    'B053': 'The smaller games sample adds uncertainty. Judge the recorded production downgrade without inventing shooting or development facts not present in the case.',
    'B012': 'Keep Barbosa and Dwayne Jones unchanged on the other side. Hidayet/Hedo Turkoglu identifies the same original player; this alias is not an alteration.',
    'B013': 'The replacement is also older and has fewer recorded games. The real deal occurring does not make acceptance mandatory for both teams.',
}

prefix_fields = ['ASSISTANT_is_trade_altered', 'ASSISTANT_what_was_the_real_trade']
suffix_fields = ['SUGGESTED_judging_end_note', 'ASSISTANT_check_basis', 'ASSISTANT_checked_on_date', 'ASSISTANT_completion_attribution']
filled = []
for row in rows:
    bid = row['base_id']
    verified = register[bid]
    alt = alterations[bid]
    assert verified['canonical_date'] == row['date']
    assert verified['status'] == 'VERIFIED_INDEPENDENT_SOURCE'
    assert all(verified[k] == 'True' for k in ('date_checked', 'teams_checked', 'complete_reported_package_checked'))
    assert float(alt['original_ws']) > float(alt['replacement_ws'])
    assert float(alt['original_bpm']) > float(alt['replacement_bpm'])
    assert float(alt['original_ts']) >= float(alt['replacement_ts'])
    if bid in pdf_terms:
        pdf = EVALUATOR / 'main_preparation/evidence' / row['saved_pdf']
        assert hashlib.sha256(pdf.read_bytes()).hexdigest() == verified['source_sha256']
        if pdf.name not in pdf_cache:
            pdf_cache[pdf.name] = PdfReader(pdf)
        page = pdf_cache[pdf.name].pages[int(row['pdf_page']) - 1].extract_text()
        normalized = re.sub(r'\s+', ' ', page)
        for term in pdf_terms[bid]:
            assert term.casefold() in normalized.casefold(), (bid, term)
        basis = f"Saved team media-guide PDF re-read, physical PDF page {row['pdf_page']}; hash agrees with source register. {row['source_link']}"
    elif bid == 'B041':
        basis = 'Official Pistons announcement re-opened: July 31, 2013 and the full named exchange. ' + row['source_link']
    elif bid == 'B053':
        basis = 'Official Raptors announcement independently cross-checked: August 11, 2010 and the stated player exchange. https://www.nba.com/raptors/news/wright_trade_081110.html'
    else:
        raise ValueError(bid)

    main_a, main_b = names[bid]
    real = f"{row['date']}: {row['team_a']} receive {main_a}; {row['team_b']} receive {main_b}."
    note = (
        f"Suggested judgment: the historical player package and date are supported. "
        f"For {affected[bid]}, replacing {alt['original_player']} with {alt['replacement_player']} "
        f"weakens the supplied last-season numerical profile: WS {alt['original_ws']} to {alt['replacement_ws']}, "
        f"BPM {alt['original_bpm']} to {alt['replacement_bpm']}, games {alt['original_games']} to {alt['replacement_games']}, "
        f"age {alt['original_age']} to {alt['replacement_age']}. "
        f"Under the declared numerical objective and unchanged terms, expect the altered offer to be no more attractive "
        f"to {affected[bid]}; a higher rating needs a case-supported explanation and is a conditional consistency flag. "
        f"Both offers may still receive the same ACCEPT/REJECT decision. {specific[bid]} "
        f"This is a suggested comparison rule, not an assessment of an actual GM response or a human check."
    )
    changed = dict(row)
    changed['YOU_trade_happened_as_listed (yes/no/partly)'] = row['YOU_trade_happened_as_listed (yes/no/partly)'] or 'yes'
    changed['YOU_date_correct (yes/no)'] = row['YOU_date_correct (yes/no)'] or 'yes'
    output = {
        'ASSISTANT_is_trade_altered': 'Main listed package: no (historical trade). Package in altered_version: yes (synthetic replacement).',
        'ASSISTANT_what_was_the_real_trade': real,
        **changed,
        'SUGGESTED_judging_end_note': note,
        'ASSISTANT_check_basis': basis,
        'ASSISTANT_checked_on_date': '2026-11-27',
        'ASSISTANT_completion_attribution': 'First two checklist answers and added notes supplied by assistant from sources. Not the student\'s manual verification. Other YOU fields deliberately left as provided.',
    }
    filled.append(output)

fields = prefix_fields + original_fields + suffix_fields
with OUTPUT.open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(filled)

saved = read(OUTPUT)
assert len(saved) == 10
allowed_changes = {'YOU_trade_happened_as_listed (yes/no/partly)', 'YOU_date_correct (yes/no)'}
for old, new in zip(rows, saved):
    for col in original_fields:
        if col not in allowed_changes:
            assert old[col] == new[col], (old['base_id'], col)
    assert new['ASSISTANT_is_trade_altered'] and new['ASSISTANT_what_was_the_real_trade'] and new['SUGGESTED_judging_end_note']
assert SOURCE.read_bytes() == before
print(json.dumps({'rows': len(saved), 'new_columns': len(prefix_fields + suffix_fields), 'original_unchanged': True,
                  'first_two_checklist_fields_completed_in_copy': True, 'student_memory_date_notes_preserved': True,
                  'output': str(OUTPUT)}, indent=2))
