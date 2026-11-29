"""Private official-source cache and text search; never a GM input or model call."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evaluator' / 'main_preparation' / 'evidence'
sys.path.insert(0, str(ROOT / '.verification_deps'))
import pymupdf
SOURCES = {
 'pacers': 'https://cdn.nba.com/teams/uploads/sites/1610612754/2025/10/2025-26-Indiana-Pacers-Media-Guide-web.pdf',
 'kings': 'https://cdn.nba.com/teams/uploads/sites/1610612758/2025/10/2025-26-Sacramento-Kings-Media-Guide-copy.pdf',
 'warriors': 'https://cdn.nba.com/teams/uploads/sites/1610612744/2023/12/2324-gsw-media-guide.pdf',
 'bulls': 'https://chibullsdigital.com/mediaGuide/2022_ChicagoBulls_MG_NBA_HI.pdf',
 'heat': 'https://cdn.nba.com/teams/uploads/sites/1610612748/2023/11/2023-24-Miami-Heat-Media-Guide_39884007.pdf',
 'suns': 'https://sunsdigital.com/pdf/2019-20%20Suns%20Media%20Guide-FL.pdf',
 'magic': 'https://cdn.nba.com/teams/uploads/sites/1610612753/2022/11/orlando-magic-media-guide-2022-23.pdf',
 'grizzlies': 'https://ak-static-int.nba.com/wp-content/uploads/sites/3/2016/10/2016-17-Media-Guide-Grizzlies.pdf',
 'sixers': 'https://cdn.nba.com/teams/uploads/sites/1610612755/2023/10/Full_Media_Guide_23-24-1.pdf',
 'lakers': 'https://lalweb.blob.core.windows.net/public/lakers/media-relations/2025-26-Lakers-Media-Guide.pdf',
 'blazers': 'https://www.ripcityresource.com/pdf/26-27_Media-Guide_02.pdf',
 'mavericks': 'https://cdn.nba.com/teams/legacy/www.mavs.com/wp-content/uploads/2023/10/2023-24-Dallas-Mavericks-Media-Guide-1.pdf',
 'nets': 'https://library.sfo2.cdn.digitaloceanspaces.com/publications/basketball/yearbooks/KNJNTMG-1996.pdf',
 'nuggets': 'https://cdn.nba.com/teams/uploads/sites/1610612743/2022/11/2022-23-Denver-Nuggets-Media-Guide.pdf',
 'jazz': 'https://ak-static-int.nba.com/wp-content/uploads/sites/3/2016/10/2016-17-Media-Guide-Jazz.pdf',
 'wolves': 'https://cdn.wolveslynx.com/timberwolves/communications/guides/2024-25_Wolves-MediaGuide.pdf',
 'hornets': 'https://cdn.nba.com/teams/uploads/sites/1610612766/2023/10/2023-24-Charlotte-Hornets-Media-Guide.pdf',
 'unc': 'https://s3.us-east-2.amazonaws.com/sidearm.nextgen.sites/unc.sidearmsports.com/documents/2022/12/7/2002-03_Media_Guide.pdf?timestamp=20221207112635',
 'spurs1996': 'https://library.sfo2.cdn.digitaloceanspaces.com/publications/basketball/yearbooks/KSASPMG-1996.pdf',
}


def cache(name, url):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE / (name + '.pdf')
    if not path.exists():
        request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (academic source verification)'})
        with urllib.request.urlopen(request, timeout=45) as response:
            data = response.read(100 * 1024 * 1024 + 1)
        if not data.startswith(b'%PDF') or len(data) > 100 * 1024 * 1024:
            raise ValueError('Not a bounded PDF download')
        path.write_bytes(data)
    pages_path = EVIDENCE / (name + '_pages.json')
    if not pages_path.exists():
        with pymupdf.open(path) as doc:
            pages = [{'pdf_page': i, 'text': p.get_text()} for i, p in enumerate(doc, 1)]
        pages_path.write_text(json.dumps(pages, ensure_ascii=False), encoding='utf-8')
    else:
        pages = json.loads(pages_path.read_text(encoding='utf-8'))
    record = {'source': name, 'url': url, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'pdf_pages': len(pages), 'independence': 'Team publication, independently consulted from PST downloads; automated/developer check, not student manual verification'}
    (EVIDENCE / (name + '_source.json')).write_text(json.dumps(record, indent=2), encoding='utf-8')
    return record


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('sources', nargs='*'); p.add_argument('--find'); a = p.parse_args()
    if a.find:
        for path in EVIDENCE.glob('*_pages.json'):
            for page in json.loads(path.read_text(encoding='utf-8')):
                text = page['text']; offset = 0
                while (offset := text.lower().find(a.find.lower(), offset)) >= 0:
                    print(json.dumps({'source': path.stem, 'page': page['pdf_page'], 'context': text[max(0, offset-180):offset+330]}))
                    offset += len(a.find)
    else:
        for name in a.sources or SOURCES:
            try: print(json.dumps(cache(name, SOURCES[name])), flush=True)
            except Exception as e: print(json.dumps({'source': name, 'status': 'fetch_failed', 'error_type': type(e).__name__}), flush=True)
