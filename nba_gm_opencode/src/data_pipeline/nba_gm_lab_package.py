from pathlib import Path
import json,csv,zipfile

root=Path(__file__).resolve().parent/'nba_gm_lab'
manifest=json.loads((root/'datasets/source_manifest.json').read_text())
rows=['# Source table catalogue','','Season is labelled by ending year. Tables have different coverage. Raw files may include NBA, BAA and ABA. Full schemas and checksums are in source_manifest.json.','','| Source table | Data rows | Columns | First season | Last season |','|---|---:|---:|---:|---:|']
rows += ['| '+r['file']+' | '+str(r['rows'])+' | '+str(len(r['columns']))+' | '+str(r['first_season'] or 'n/a')+' | '+str(r['last_season'] or 'n/a')+' |' for r in manifest['files']]
(root/'datasets/DATA_CATALOGUE.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
repro=root/'reproducibility';repro.mkdir(exist_ok=True)
for name in ['nba_gm_lab_download.py','nba_gm_lab_prepare.py']:
    src=(root.parent/name).read_text(encoding='utf-8')
    src=src.replace("ROOT=Path(__file__).resolve().parent/'nba_gm_lab'","ROOT=Path(__file__).resolve().parents[1]")
    (repro/name).write_text(src,encoding='utf-8')
for f in (root/'gm_workspace/data').glob('*.csv'):
    with f.open(encoding='utf-8-sig',newline='') as h:rs=list(csv.DictReader(h))
    if 'players_' in f.name or 'team_summaries' in f.name:assert all(2024<=int(r['season'])<=2026 for r in rs),f
    if 'draft_history' in f.name:assert all(int(r['season'])<=2025 for r in rs),f
with zipfile.ZipFile(root/'NBA_FULL_DATASET.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((root/'datasets').rglob('*')):
        if f.is_file():z.write(f,f.relative_to(root))
    for f in sorted(repro.glob('*.py')):z.write(f,f.relative_to(root))
with zipfile.ZipFile(root/'NBA_GM_STARTER.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder in ['gm_workspace','evaluator_workspace','guides']:
        for f in sorted((root/folder).rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root))
    z.write(root/'START_HERE.md','START_HERE.md')
for name in ['NBA_FULL_DATASET.zip','NBA_GM_STARTER.zip']:
    with zipfile.ZipFile(root/name) as z:
        assert z.testzip() is None
        print(name,'files',len(z.namelist()),'bytes',(root/name).stat().st_size)
print('GM cutoff checks passed. Source files retained unchanged. No decisions generated.')
