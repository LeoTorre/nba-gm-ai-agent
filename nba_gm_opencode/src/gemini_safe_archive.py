"""Optional credential-filtered development transfer; never run the old package writer.

Does not generate a model response. Refuses to overwrite an existing archive.
"""
import argparse
from pathlib import Path
import zipfile

from first_version import PROJECT
from gemini_agent import get_key


def excluded(path):
    lowered = [part.lower() for part in path.parts]
    names = ('.git', '.gemini_deps', '.verification_deps', '.deps', '.uv-cache', '__pycache__', 'node_modules', 'profile', 'secrets', 'transfer')
    return (any(part in names or part.startswith('.venv') for part in lowered)
            or path.name.lower().startswith('.env')
            or any(word in path.name.lower() for word in ('credentials', 'service-account', 'service_account', 'token-cache'))
            or path.suffix.lower() in ('.zip', '.exe', '.dll', '.pyc', '.lock'))


def create(output, source=PROJECT, secret=None):
    output = Path(output)
    if output.exists(): raise ValueError('Refusing to overwrite a transfer archive')
    secret = secret if secret is not None else get_key()
    files = [p for p in Path(source).rglob('*') if p.is_file() and not p.is_symlink() and not excluded(p.relative_to(source))]
    for path in files:
        if secret.encode('utf-8') in path.read_bytes():
            raise ValueError('A live credential occurs in a candidate file; archive creation stopped without exposing its value')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files: archive.write(path, path.relative_to(source))
    return len(files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try: print({'files': create(args.output), 'credentials_included': False})
    except Exception as error: print({'status': 'stopped', 'error_type': type(error).__name__}); raise SystemExit(1) from None
