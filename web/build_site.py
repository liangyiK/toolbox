"""把 packs 和 home 組成可以放上 GitHub Pages 的靜態網站。平常由 GitHub Actions 執行。
用法：python web/build_site.py --base /toolbox --out _site/toolbox [--only qr,icons]"""
import argparse, json, os, re, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXED = ('pdf', 'vert', 'compress')  # 這三套建置時把網址寫死在最上層，要補上網站的前綴
TEXT = ('.html', '.js', '.mjs', '.css', '.json', '.xml', '.webmanifest', '.txt', '.svg')
INLINE_OK = ('image/', 'drawio/', 'cyberchef/', 'compress/', 'vert/', 'mini.html')

# GitHub Pages 不能設定網頁標頭，所以把「只准連本站」的規則寫進每一頁
CSP = ("default-src 'self'; script-src 'self' {inline}'wasm-unsafe-eval' 'unsafe-eval' blob:; worker-src 'self' blob:; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' blob: data:; "
       "media-src 'self' blob: data:; object-src 'none'; base-uri 'self'; frame-src 'self' blob:; form-action 'self'")


def prefixer(app, base):
    rx = re.compile(rb'(\\?)(?<![\w./-])/' + app.encode() + rb'(?=[/"\'`?#)\\]|$)')
    plain, escaped = f'{base}/{app}'.encode(), f'{base}/{app}'.replace('/', '\\/').encode()
    # 前面有反斜線的是正規表示式，裡面的斜線也要加反斜線
    return lambda data: rx.sub(lambda m: escaped if m.group(1) else plain, data)


def guard(name, data):
    inline = "'unsafe-inline' " if name.startswith(INLINE_OK) else ''
    meta = f'<meta http-equiv="Content-Security-Policy" content="{CSP.format(inline=inline)}">'.encode()
    return re.sub(rb'<head(\s[^>]*)?>', lambda m: m.group(0) + meta, data, count=1, flags=re.I)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--base', default='/toolbox')
    a.add_argument('--out', default=os.path.join('_site', 'toolbox'))
    a.add_argument('--only', default='')
    a.add_argument('--apps', default='', help='build_apps.sh 重建好的工具放在哪裡')
    a = a.parse_args()
    base, out, only = a.base.rstrip('/'), os.path.abspath(a.out), set(filter(None, a.only.split(',')))
    if not re.fullmatch(r'(/[\w.-]+)*', base):
        sys.exit('網站前綴不對：' + base + '（在 Git Bash 執行時，前面要加 MSYS_NO_PATHCONV=1）')
    if os.path.exists(out) and os.listdir(out):
        sys.exit('輸出資料夾不是空的：' + out)
    os.makedirs(out, exist_ok=True)
    apps, count, changed = [], 0, 0
    for app in sorted(os.listdir(a.apps)) if a.apps else []:
        apps.append(app)  # 重建時就用了正確的網址，只要補上每一頁的連線規則
        for d, _, fs in os.walk(os.path.join(a.apps, app)):
            for n in fs:
                src = os.path.join(d, n)
                name = os.path.relpath(src, a.apps).replace(os.sep, '/')
                dst = os.path.join(out, name)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if name.endswith('.html'):
                    with open(src, 'rb') as r, open(dst, 'wb') as f:
                        f.write(guard(name, r.read()))
                else:
                    shutil.copyfile(src, dst)
                count += 1
    for pack in sorted(os.listdir(os.path.join(ROOT, 'packs'))):
        app = pack[:-4]
        if not pack.endswith('.zip') or (only and app not in only) or app in apps:
            continue
        apps.append(app)
        fix = prefixer(app, base) if app in FIXED and base else None
        with zipfile.ZipFile(os.path.join(ROOT, 'packs', pack)) as z:
            for i in z.infolist():
                dst = os.path.abspath(os.path.join(out, i.filename))
                if not dst.startswith(out + os.sep):
                    sys.exit('壓縮檔裡有不安全的路徑：' + i.filename)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if i.filename.endswith(TEXT):
                    data = old = z.read(i)
                    if fix:
                        data = fix(data)
                    changed += data != old
                    if i.filename.endswith('.html'):
                        data = guard(i.filename, data)
                    with open(dst, 'wb') as f:
                        f.write(data)
                else:
                    with z.open(i) as r, open(dst, 'wb') as f:
                        shutil.copyfileobj(r, f, 1 << 20)
                count += 1
    for name in os.listdir(os.path.join(ROOT, 'home')):
        with open(os.path.join(ROOT, 'home', name), 'rb') as f:
            data = f.read()
        if name == 'index.html':
            data = data.replace(b'<meta name="robots" content="noindex,nofollow">\n', b'')  # 公開網站的首頁可以被搜尋到
        if name.endswith('.html'):
            data = guard(name, data)
        with open(os.path.join(out, name), 'wb') as f:
            f.write(data)
    shutil.copytree(os.path.join(ROOT, 'licenses'), os.path.join(out, 'licenses'))
    with open(os.path.join(out, 'packs.json'), 'w') as f:
        json.dump(apps, f)
    open(os.path.join(out, '.nojekyll'), 'w').close()
    total = sum(os.path.getsize(os.path.join(d, n)) for d, _, fs in os.walk(out) for n in fs) / 1e6
    if total > 950:
        sys.exit(f'網站太大：{total:.0f} MB，GitHub Pages 上限是 1 GB')
    big = [(n, os.path.getsize(os.path.join(d, n))) for d, _, fs in os.walk(out) for n in fs if os.path.getsize(os.path.join(d, n)) > 95e6]
    if big:
        sys.exit(f'有檔案超過 GitHub 單檔上限：{big}')
    print(f'完成：{len(apps)} 套工具，{count} 個檔案，{total:.0f} MB，改了 {changed} 個檔案的網址前綴')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main()
