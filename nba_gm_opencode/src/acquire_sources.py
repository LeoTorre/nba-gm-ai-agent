from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request,urllib.parse,json,hashlib,csv,io,datetime
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'evaluator'/'data'/'raw';RAW.mkdir(parents=True,exist_ok=True)
SOURCES=[
 ('pst_archive_1976_2019.csv','https://raw.githubusercontent.com/svitkin/bball-trade-network/c9e648c369be2f1dd005630a1c6ac78e3fadd814/data-raw/1976-11-16_2019-02-24_transactions.csv'),
 ('pst_edges_1976_2019.csv','https://raw.githubusercontent.com/svitkin/bball-trade-network/c9e648c369be2f1dd005630a1c6ac78e3fadd814/data/1976-11-16_2019-02-24_edgelist-df.csv'),
 ('sna_transactions.RData','https://raw.githubusercontent.com/Z-Richardson/NBA_SNA_Project/4beb056103ce72ff28aab4897b652631c4429d47/data/NBA_Transactions.RData'),
 ('nba_player_movement.json','https://stats.nba.com/js/data/playermovement/NBA_Player_Movement.json'),
 ('nba_player_movement_cdn.json','https://cdn.nba.com/static/json/staticData/playerMovement.json'),
]
def fetch(item):
 name,url=item
 try:
  p=RAW/name
  if p.exists():b=p.read_bytes()
  else:
   b=urllib.request.urlopen(url,timeout=25).read();p.write_bytes(b)
  meta=dict(file=name,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),status='downloaded')
  if name.endswith('.csv'):
   rr=csv.DictReader(io.StringIO(b.decode('utf-8-sig')));rs=list(rr);meta.update(rows=len(rs),columns=rr.fieldnames,sample=rs[:2])
  elif name.endswith('.json'):
   data=json.loads(b);meta.update(json_keys=list(data)[:15] if isinstance(data,dict) else 'array',sample=str(data)[:800])
  return meta
 except Exception as e:return dict(file=name,url=url,status='unavailable',reason=str(e))
with ThreadPoolExecutor(max_workers=4) as pool:result=list(pool.map(fetch,SOURCES))
(ROOT/'evaluator'/'data'/'source_manifest.json').write_text(json.dumps(dict(downloaded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=result),indent=2),encoding='utf-8')
for r in result:print(json.dumps(r,ensure_ascii=False))
