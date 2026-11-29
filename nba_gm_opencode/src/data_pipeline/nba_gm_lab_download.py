from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request, urllib.parse, json, hashlib, csv, io, datetime

ROOT=Path(__file__).resolve().parent/'nba_gm_lab'
RAW=ROOT/'datasets'/'raw'
RAW.mkdir(parents=True,exist_ok=True)
SHA='3981e43c07e963db539c527beb8a7b4b99ec8716'
REPO='sumitrodatta/bball-reference-datasets'
items=json.load(urllib.request.urlopen(f'https://api.github.com/repos/{REPO}/contents/Data?ref={SHA}'))
items=[r for r in items if r['name'].endswith('.csv')]
def download(item):
    name=item['name'];url=f'https://raw.githubusercontent.com/{REPO}/{SHA}/Data/'+urllib.parse.quote(name)
    dest=RAW/name
    if not dest.exists():dest.write_bytes(urllib.request.urlopen(url,timeout=60).read())
    data=dest.read_bytes()
    assert len(data)==item['size'],name
    reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
    rows=list(reader)
    years=sorted({int(r['season']) for r in rows if r.get('season','').isdigit()})
    return dict(file=name,url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),rows=len(rows),columns=reader.fieldnames,first_season=min(years) if years else None,last_season=max(years) if years else None)
with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(download,items))
manifest=dict(repository=f'https://github.com/{REPO}',commit=SHA,downloaded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=results)
(ROOT/'datasets'/'source_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for r in results:print(r['file'],r['rows'],r['first_season'],r['last_season'],'|',','.join(r['columns']))
