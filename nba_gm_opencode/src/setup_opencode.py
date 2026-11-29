from pathlib import Path
import urllib.request,hashlib,zipfile,json,datetime,tarfile,base64
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'tools'/'opencode';folder.mkdir(parents=True,exist_ok=True)
meta=json.load(urllib.request.urlopen('https://registry.npmjs.org/@opencode/cli-windows-x64/2.4.1',timeout=30))
url=meta['dist']['tarball']
archive=folder/'opencode-windows-x64-2.4.1.tgz'
if not archive.exists():
 with urllib.request.urlopen(url,timeout=60) as r:
  final_url=r.url
  with archive.open('wb') as f:
   while b:=r.read(1024*1024):f.write(b)
else:final_url=url
algorithm,digest=meta['dist']['integrity'].split('-',1)
assert algorithm=='sha512'
assert base64.b64encode(hashlib.sha512(archive.read_bytes()).digest()).decode()==digest
with tarfile.open(archive,'r:gz') as z:
 entries=z.getnames()
 for member in z.getmembers():
  name=member.name
  target=(folder/name).resolve()
  assert folder.resolve() in target.parents,('unsafe archive member',name)
  assert not member.issym() and not member.islnk()
 z.extractall(folder,filter='data')
info=dict(version=meta['version'],source_url=url,resolved_url=final_url,npm_integrity_verified=True,downloaded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),archive_bytes=archive.stat().st_size,files=entries)
(folder/'installation_manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print(json.dumps(info,indent=2))
