"""Stage the tested Pages tree for Workers. Leave Pages and its /toolbox/ paths intact."""
from pathlib import Path
import hashlib
import json
import mimetypes
import os
import re
from urllib.parse import urlsplit
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 25 * 1024 * 1024
PART = 16 * 1024 * 1024
REQUIRED = {'pdf','vert','compress','cyberchef','drawio','fonts','icons','image','qr','svg','whiteboard'}


def stage(site, output):
    if not (site / 'index.html').is_file():
        raise ValueError('Missing toolbox home')
    output.mkdir(parents=True, exist_ok=False)
    assets = output / 'assets'
    parts = assets / 'cf-parts'
    large = {}
    count = 0
    for src in sorted(site.rglob('*')):
        if src.is_symlink():
            raise ValueError(f'Unexpected symlink {src}')
        if not src.is_file() or src.name == '.nojekyll':
            continue
        rel = src.relative_to(site)
        size = src.stat().st_size
        if size <= LIMIT:
            target = assets / 'toolbox' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src, target)
            except OSError:
                shutil.copyfile(src, target)
            count += 1
            continue
        # Large binaries (e.g. pandoc.wasm) keep their original URL and content.
        media = mimetypes.guess_type(src.name)[0] or 'application/octet-stream'
        sha = hashlib.sha256()
        pieces = []
        parts.mkdir(exist_ok=True)
        with src.open('rb') as f:
            while block := f.read(PART):
                sha.update(block)
                name = hashlib.sha256(block).hexdigest() + '.bin'
                if not (parts / name).exists():
                    (parts / name).write_bytes(block)
                    count += 1
                pieces.append('/cf-parts/' + name)
        large['/toolbox/' + rel.as_posix()] = dict(size=size, type=media,
            etag='"' + sha.hexdigest() + '"', parts=pieces)
    if count > 20_000:
        raise ValueError(f'Workers asset count {count} exceeds 20,000')
    metadata = json.dumps(large, separators=(',', ':'))
    (output / 'parts.mjs').write_text(f'export const partSize={PART};\nexport default {metadata};\n')
    print(f'Workers assets: {count}, files split: {len(large)}')
    return large


if __name__ == '__main__':
    site = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '_site/toolbox'
    missing = REQUIRED.difference(json.loads((site / 'packs.json').read_text()))
    if missing:
        raise SystemExit(f'Missing bundles: {sorted(missing)}. Refusing a partial deployment.')
    for path in ['pdf/LICENSE.txt', 'vert/LICENSE.txt', 'VERSIONS.md', 'pdf/zh-TW/merge-pdf.html', 'vert/index.html']:
        if not (site / path).is_file():
            raise SystemExit(f'Missing file: {path}')
    # All entries currently use one line per tool in home/app.js.
    entries = re.findall(r"^    \['[\w-]+', '[^'\n]*', '[^'\n]*', (?:pdf\('([^']+)'\)|'([^']+)')",
                         (site / 'app.js').read_text(), re.M)
    if len(entries) != 28:
        raise SystemExit(f'Expected 28 toolbox links, found {len(entries)}')
    for pdf, url in entries:
        path = f'pdf/zh-TW/{pdf}.html' if pdf else urlsplit(url).path
        if path.endswith('/'):
            path += 'index.html'
        if not (site / path).is_file():
            raise SystemExit(f'Missing tool entry point: {path}')
    stage(site, ROOT / '_site/cloudflare')
