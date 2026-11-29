"""Find candidate source passages for developer adjudication; matches are not verification."""
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evaluator/main_preparation/evidence'
CORPUS = [(path.stem.replace('_pages',''), page['pdf_page'], re.sub(r'\s+', ' ', page['text']))
          for path in EVIDENCE.glob('*_pages.json') for page in json.loads(path.read_text(encoding='utf-8'))]
def read(p): return list(csv.DictReader(p.open(encoding='utf-8-sig', newline='')))


def matches(row):
    names = [v.strip().split(' / ')[0] for v in (row['a_receives'] + row['b_receives']).split('•') if v.strip()]
    names = [n.replace(' Sr.','') for n in names]
    result = []
    for source, number, t in CORPUS:
            for name in names:
                for m in re.finditer(re.escape(name), t, re.I):
                    passage = t[max(0,m.start()-160):m.end()+300]
                    score = sum(n.lower() in passage.lower() for n in names)
                    if score >= min(2, len(names)) and any(x in passage.lower() for x in ('exchange','trad','acquir')):
                        result.append({'source': source, 'pdf_page': number,
                                       'score': score, 'context': passage})
    unique = {}; result.sort(key=lambda r: (-r['score'], r['source'], r['pdf_page']))
    for m in result: unique.setdefault((m['source'],m['pdf_page']), m)
    return list(unique.values())[:4]


if __name__ == '__main__':
    rows = read(ROOT/'evaluator/trade_review_register.csv')
    wanted = set(sys.argv[1:])
    for row in rows:
        if wanted and row['base_id'] not in wanted: continue
        print(json.dumps({'base_id':row['base_id'], 'date':row['date'], 'teams':[row['team_a'],row['team_b']], 'matches':matches(row)},ensure_ascii=False))
