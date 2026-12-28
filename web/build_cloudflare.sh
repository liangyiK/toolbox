#!/usr/bin/env bash
# Workers Builds: bash web/build_cloudflare.sh
# Publish only if successful: npx wrangler@4.92.0 deploy
set -euo pipefail
cd "$(dirname "$0")/.."
unset CLOUDFLARE_API_TOKEN CLOUDFLARE_API_KEY CF_API_TOKEN GITHUB_TOKEN GH_TOKEN
node --check home/app.js
node --check web/worker.mjs
mkdir -p _site
work=$(mktemp -d "$PWD/_site/cf-build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/tmp"
export TMPDIR="$work/tmp"

if [[ $# == 2 && $1 == --from-pages ]]; then
  # Offline fallback: an already extracted github-pages artifact from this commit.
  site=$(cd "$2" && pwd)
  cmp home/app.js "$site/app.js"
  cmp home/VERSIONS.md "$site/VERSIONS.md"
elif [[ $# == 0 ]]; then
  site="$work/toolbox"
  # Same pinned versions, prefixes and checksum checks as the GitHub Pages build.
  if [[ $(bun --version 2>/dev/null || true) != 1.5.0 ]]; then
    npm install --prefix "$work/tools" --no-audit --no-fund --no-save bun@1.5.0
    export PATH="$work/tools/node_modules/.bin:$PATH"
  fi
  [[ $(bun --version) == 1.5.0 ]]
  build_app() { bash web/build_apps.sh "$1" /toolbox "$work/apps"; }
  # Run both builds in parallel unless the builder has limited memory.
  jobs=${TOOLBOX_BUILD_JOBS:-$(python3 - <<'PY'
import os
from pathlib import Path
memory = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
for name in ('/sys/fs/cgroup/memory.max', '/sys/fs/cgroup/memory/memory.limit_in_bytes'):
    f = Path(name)
    if f.is_file() and f.read_text().strip().isdigit():
        memory = min(memory, int(f.read_text()))
print(2 if memory >= 10 * 1024**3 else 1)
PY
)}
  if [[ $jobs == 2 ]]; then
    build_app pdf & pdf_pid=$!
    build_app vert & vert_pid=$!
    failed=0
    wait "$pdf_pid" || failed=1
    wait "$vert_pid" || failed=1
    [[ $failed == 0 ]] || { echo 'PDF or VERT build failed' >&2; exit 1; }
  else
    build_app pdf
    build_app vert
  fi
  python3 web/build_site.py --base /toolbox --out "$site" --apps "$work/apps"
else
  echo "Usage: bash web/build_cloudflare.sh [--from-pages path/to/extracted-pages]" >&2
  exit 2
fi

# Preserve a previous working local build if a new one fails validation.
if [[ -f _site/cloudflare/parts.mjs && -d _site/cloudflare/assets ]]; then
  mv _site/cloudflare "$work/previous"
elif [[ -e _site/cloudflare ]]; then
  echo 'Unexpected _site/cloudflare directory, not replacing it.' >&2
  exit 1
fi
if ! python3 web/prepare_cloudflare.py "$site" || ! node --test web/test_cloudflare.mjs; then
  if [[ -e _site/cloudflare ]]; then mv _site/cloudflare "$work/failed"; fi
  if [[ -e "$work/previous" ]]; then mv "$work/previous" _site/cloudflare; fi
  exit 1
fi
