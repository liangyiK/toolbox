#!/usr/bin/env bash
# 從官方原始碼重建兩套 AGPL 工具，由 GitHub Actions 在 Linux 上執行。
# 用法：bash web/build_apps.sh pdf|vert 網站前綴 輸出資料夾
set -euo pipefail
app=$1 base=${2%/}
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$3"
out=$(cd "$3" && pwd)/$app
work=$(mktemp -d)
[ ! -e "$out" ] || { echo "輸出資料夾已經有東西：$out"; exit 1; }

fetch() { # 倉庫 提交編號：只抓指定的那一版
  git init -q "$work/src"
  git -C "$work/src" remote add origin "https://github.com/$1.git"
  git -C "$work/src" fetch -q --depth 1 origin "$2"
  git -C "$work/src" checkout -q FETCH_HEAD
  [ "$(git -C "$work/src" rev-parse HEAD)" = "$2" ]
}

npm_files() { # npm 套件 目的資料夾：官方套件解開後的內容
  mkdir -p "$2"
  local tgz
  tgz=$(cd "$work" && npm pack --silent "$1")
  tar -xzf "$work/$tgz" -C "$2" --strip-components=1
}

case $app in
pdf)
  # BentoPDF v2.8.12，程式沒有修改，只用官方提供的設定
  fetch alam00000/bentopdf f1d685bcf607c904f0c6fb385e8048974a2bc8b0
  cd "$work/src"
  w=$base/pdf/wasm
  export HUSKY=0 BASE_URL=$base/pdf/ SIMPLE_MODE=true DISABLE_GITHUB_STARS=true COMPRESSION_MODE=o \
    NODE_OPTIONS=--max-old-space-size=6144 \
    VITE_DEFAULT_LANGUAGE=zh-TW \
    VITE_FOOTER_TEXT='© BentoPDF（AGPL-3.0）。本站使用 2.8.12 版，原始碼與建置方式：github.com/liangyiK/toolbox' \
    VITE_WASM_PYMUPDF_URL=$w/pymupdf/ VITE_WASM_GS_URL=$w/gs/ VITE_WASM_CPDF_URL=$w/cpdf/ \
    VITE_TESSERACT_WORKER_URL=$w/ocr/worker.min.js VITE_TESSERACT_CORE_URL=$w/ocr/core \
    VITE_TESSERACT_LANG_URL=$w/ocr/lang-data VITE_TESSERACT_AVAILABLE_LANGUAGES=eng,chi_tra \
    VITE_OCR_FONT_BASE_URL=$w/ocr/fonts
  # 要連外部伺服器的（簽章、時間戳記），和需要 LibreOffice 的 Office 類工具
  export DISABLE_TOOLS=digital-sign-pdf,timestamp-pdf,pdf-to-excel,excel-to-pdf,word-to-pdf,powerpoint-to-pdf,odt-to-pdf,ods-to-pdf,odp-to-pdf,odg-to-pdf,rtf-to-pdf,pub-to-pdf,vsd-to-pdf,wpd-to-pdf,wps-to-pdf,pages-to-pdf
  npm ci --no-audit --no-fund
  npm run build
  rm -rf dist/libreoffice-wasm
  cp LICENSE dist/LICENSE.txt

  # 官方版會從 jsDelivr 下載這些元件，這裡改成放在自己的網站，內容不變
  d=$PWD/dist/wasm
  mkdir -p "$d"/{gs,cpdf,ocr/lang-data,ocr/fonts}
  npm_files @bentopdf/pymupdf-wasm@0.11.16 "$d/pymupdf"
  npm_files @bentopdf/gs-wasm@0.1.1 "$work/gs"
  npm_files coherentpdf@2.5.5 "$work/cpdf"
  npm_files tesseract.js@7.0.0 "$work/tess"
  npm_files tesseract.js-core@7.0.0 "$d/ocr/core"
  cp "$work"/gs/assets/gs.{js,wasm} "$d/gs/"
  cp "$work"/cpdf/dist/* "$d/cpdf/"
  cp "$work/cpdf/README.md" "$d/cpdf/" 2>/dev/null || true
  cp "$work/tess/dist/worker.min.js" "$d/ocr/"
  for lang in eng chi_tra; do
    npm_files "@tesseract.js-data/$lang@1.0.0" "$work/$lang"
    cp "$work/$lang/4.0.0_best_int/$lang.traineddata.gz" "$d/ocr/lang-data/"
  done
  g=https://raw.githubusercontent.com/googlefonts
  curl -fsSL --retry 3 -o "$d/ocr/fonts/NotoSans-Regular.ttf" "$g/noto-fonts/ffebf8c1ee449e544955a7e813c54f9b73848eac/hinted/ttf/NotoSans/NotoSans-Regular.ttf"
  curl -fsSL --retry 3 -o "$d/ocr/fonts/NotoSansCJKtc-Regular.otf" "$g/noto-cjk/f8d157532fbfaeda587e826d4cd5b21a49186f7c/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf"

  # 只留清單上的檔案，並確認每一個的指紋
  cd dist
  find wasm -type f | sort >"$work/have"
  cut -c67- "$root/sources/bentopdf/SHA256SUMS" | sort >"$work/want"
  comm -23 "$work/have" "$work/want" | while IFS= read -r extra; do rm -- "$extra"; done
  sha256sum --quiet -c "$root/sources/bentopdf/SHA256SUMS"
  cd ..
  mv dist "$out"
  ;;
vert)
  # VERT，2026-11-26 的版本，加上 sources/vert/toolbox.patch
  sha=5f014fb6fc9fadf17ac226741dd25058a6092c96
  fetch VERT-sh/VERT $sha
  cd "$work/src"
  git apply --verbose "$root/sources/vert/toolbox.patch"
  bun install --frozen-lockfile
  export BASE_PATH=$base/vert SOURCE_COMMIT=$sha PUB_ENV=production PUB_HOSTNAME= PUB_PLAUSIBLE_URL= PUB_VERTD_URL= \
    PUB_DISABLE_ALL_EXTERNAL_REQUESTS=true PUB_DISABLE_FAILURE_BLOCKS=true PUB_DONATION_URL= PUB_STRIPE_KEY= \
    NODE_OPTIONS=--max-old-space-size=6144
  bun run build
  cp LICENSE build/LICENSE.txt
  mv build "$out"
  ;;
*)
  echo "不認識的工具：$app"
  exit 1
  ;;
esac
find "$out" -name '*.map' -delete
echo "完成：$app，$(find "$out" -type f | wc -l) 個檔案，$(du -sm "$out" | cut -f1) MB"
