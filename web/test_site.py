"""在雲端實際操作網站上的每一套工具，任何一項失敗就不會上線。
用法：python web/test_site.py _site   （網站在 _site/toolbox 底下，跟 GitHub Pages 一樣不送任何特別的標頭）"""
import functools, html, http.server, io, json, math, os, re, struct, sys, tempfile, threading, time, traceback, wave, zipfile
from urllib.parse import unquote, urljoin
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT, PORT = os.path.abspath(sys.argv[1]), 8123
SITE = f'http://127.0.0.1:{PORT}/toolbox/'
TMP = tempfile.mkdtemp()
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'


class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.mjs': 'text/javascript', '.js': 'text/javascript'}

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 256


def tmp(name):
    return os.path.join(TMP, name)


def fixtures():
    def page(lines):
        im = Image.new('RGB', (1240, 1754), '#fff')
        d = ImageDraw.Draw(im)
        for k, x in enumerate(lines):
            d.text((120, 160 + k * 110), x, font=ImageFont.truetype(FONT, 56), fill='#111')
        return im
    a, b, c = page(['今天天氣很好', 'Invoice 2026 total 12345']), page(['第二頁']), page(['另一份'])
    a.save(tmp('a.pdf'), save_all=True, append_images=[b], resolution=150)
    c.save(tmp('b.pdf'), resolution=150)
    im = Image.effect_noise((1200, 800), 60).convert('RGB')
    ImageDraw.Draw(im).ellipse((300, 200, 900, 600), fill='#c4261d')
    im.save(tmp('photo.png'))
    im.save(tmp('photo.jpg'), quality=95)
    with wave.open(tmp('tone.wav'), 'wb') as w:
        w.setparams((1, 2, 22050, 0, 'NONE', ''))
        w.writeframes(b''.join(struct.pack('<h', int(9000 * math.sin(i * .1))) for i in range(22050)))
    with zipfile.ZipFile(tmp('doc.docx'), 'w', 8) as z:
        t = 'application/vnd.openxmlformats-'
        z.writestr('[Content_Types].xml', f'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="{t}package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{t}officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>你好 Word</w:t></w:r></w:p></w:body></w:document>')


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def saved(page, act, ms=120_000):
    with page.expect_download(timeout=ms) as d:
        act()
    with open(d.value.path(), 'rb') as f:
        return d.value.suggested_filename, f.read()


def pdf(name, files, starts=b'%PDF'):
    def run(page):
        page.goto(f'{SITE}pdf/zh-TW/{name}.html')
        page.locator('#file-input').set_input_files([tmp(f) for f in files])
        page.wait_for_timeout(1500)
        got, data = saved(page, lambda: page.locator('#process-btn').click(timeout=60_000))
        need(data.startswith(starts), f'{got} 內容不對：{data[:8]}')
        return f'{got} {len(data)} bytes'
    return run


def ocr(page):
    page.goto(SITE + 'pdf/zh-TW/ocr-pdf.html')
    page.locator('#file-input').set_input_files(tmp('a.pdf'))
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelectorAll('input[type=checkbox]').forEach(c=>{if(/^(eng|chi_tra)$/.test(c.value)&&!c.checked)c.click()})")
    page.locator('#process-btn').click(timeout=60_000)
    page.locator('#download-searchable-pdf').wait_for(state='visible', timeout=180_000)
    text = page.evaluate("[...document.querySelectorAll('textarea')].map(t=>t.value).join(' ')").replace(' ', '')
    need('2026' in text and '天' in text, 'OCR 沒讀到文字：' + text[:80])
    return text[:40].replace('\n', ' ')


def vert(name, starts, framed=False):
    def run(top):
        page = top
        page.goto(SITE)  # 先經過首頁，會設定檔案上限和語言
        page.wait_for_selector('.go')
        if framed:  # 跟一般人一樣，從首頁開在分頁裡
            page.goto(SITE + '#vert')
            page.locator('#frames p').wait_for(state='detached', timeout=60_000)
            page = page.frame(url=re.compile('/toolbox/vert/'))
        else:  # 另開視窗：它會自己重新整理一次，換成比較快的引擎
            page.goto(SITE + 'vert/')
            end = time.time() + 20
            while time.time() < end:
                try:
                    if page.evaluate('crossOriginIsolated'):
                        break
                except Exception:
                    pass  # 正好在重新整理
                top.wait_for_timeout(300)
            else:
                need(False, '另開視窗後沒有換成比較快的引擎')
        top.wait_for_timeout(2500)
        page.locator('input[type=file]').first.set_input_files(tmp(name))
        page.wait_for_url('**/convert/**', timeout=30_000)
        page.wait_for_timeout(3000)
        click = "names=>{const b=[...document.querySelectorAll('button')].find(b=>names.some(n=>b.innerText.trim()===n)&&!b.disabled);if(b)b.click();return !!b}"
        end = time.time() + 40
        while not page.evaluate(click, ['Convert all', '全部轉換', '轉換全部']):
            need(time.time() < end, '按不到「全部轉換」：' + page.inner_text('body')[:300])
            page.wait_for_timeout(500)
        ready = "names=>[...document.querySelectorAll('button')].some(b=>names.some(n=>b.innerText.trim()===n)&&!b.disabled)"
        names = ['Download all', '全部下載', '下載全部']
        try:
            page.wait_for_function(ready, arg=names, timeout=90_000)
        except Exception:
            raise AssertionError('沒有轉完：' + page.inner_text('body')[:300])
        page.wait_for_timeout(500)
        _, data = saved(top, lambda: page.evaluate(click, names))
        z = zipfile.ZipFile(io.BytesIO(data)) if data[:2] == b'PK' else None
        inner = z.read(z.namelist()[0]) if z else data
        need(any(inner.startswith(s) for s in starts), f'轉出來的內容不對：{inner[:12]}')
        return (z.namelist()[0] if z else '') + f' {len(inner)} bytes'
    return run


def vert_pages(page):
    page.goto(SITE)
    page.wait_for_selector('.go')
    page.goto(SITE + 'vert/')
    page.wait_for_timeout(6000)
    for path, word in (('settings', '設定'), ('about', '關於'), ('convert', '轉換')):
        page.locator(f'a[href="/toolbox/vert/{path}"]').first.click()
        page.wait_for_url(f'**/toolbox/vert/{path}/**', timeout=20_000)
        page.wait_for_timeout(800)
        need(word in page.inner_text('body'), f'{path} 頁沒有內容')
    need(page.locator('a[href="https://github.com/liangyiK/toolbox/tree/main/sources/vert"]').count() > 0, '頁尾沒有原始碼連結')
    return '設定、關於、轉換三頁都打得開'


def pdf_index(page):
    page.goto(SITE + 'pdf/zh-TW/index.html')
    page.wait_for_timeout(2500)
    text = page.inner_text('body')
    need('合併' in text and '壓縮' in text, '工具清單沒有出現：' + text[:120])
    need('github.com/liangyiK/toolbox' in text, '頁尾沒有原始碼說明')
    page.locator('a[href*="merge-pdf"]').first.click()
    page.locator('#file-input').wait_for(state='attached', timeout=30_000)
    return '從清單點進合併 PDF'


def links(page):
    top = os.path.join(ROOT, 'toolbox')
    names = {os.path.relpath(os.path.join(d, n), top).replace(os.sep, '/') for d, _, fs in os.walk(top) for n in fs}
    missing, checked, pages = {}, 0, 0
    for name in names:
        if not name.endswith('.html'):
            continue
        pages += 1
        with open(os.path.join(top, name), encoding='utf-8', errors='replace') as f:
            text = re.sub(r'<script(?![^>]*src)[^>]*>.*?</script>|<!--.*?-->', '', f.read(), flags=re.S)
        for u in set(re.findall(r'<(?:script|link|img|a|iframe)\b[^>]*?\b(?:src|href)=["\']([^"\'#?]+)', text)):
            u = html.unescape(u)
            if re.match(r'[a-z]+:|//', u, re.I):
                continue
            checked += 1
            full = unquote(urljoin('/toolbox/' + name, u))
            f = full[9:]
            if not full.startswith('/toolbox/') or not (not f or f in names or f.rstrip('/') + '/index.html' in names or f + '.html' in names):
                missing.setdefault(full, name)
    need(not missing, f'{len(missing)} 個連結找不到：{list(missing.items())[:6]}')
    return f'{pages} 頁、{checked} 個連結都對得上'


def squeeze(page):
    page.goto(SITE + 'compress/zh-TW/')
    page.wait_for_timeout(1500)
    page.locator('input[type=file]').first.set_input_files(tmp('photo.png'))
    page.wait_for_function("/1 \\/ 1/.test(document.body.innerText.replace(/\\s+/g,' '))", timeout=60_000)
    return '壓縮完成'


def qr(page):
    page.goto(SITE + 'qr/index.html')
    page.fill('#text', 'https://example.com/測試')
    page.click('#make')
    page.wait_for_selector('#out img')
    _, data = saved(page, lambda: page.click('#png'))
    with open(tmp('q.png'), 'wb') as f:
        f.write(data)
    page.locator('#file').set_input_files(tmp('q.png'))
    page.wait_for_selector('#result .res')
    need('https://example.com/測試' in page.inner_text('#result'), '讀回來不一樣')
    return '產生後讀得回來'


def chef(page):
    page.goto(SITE + "cyberchef/index.html#recipe=To_Base64('A-Za-z0-9%2B/%3D')&input=aGVsbG8")
    page.wait_for_function("document.body.innerText.includes('aGVsbG8=')", timeout=60_000)
    return 'hello → aGVsbG8='


def board(page):
    page.goto(SITE + 'whiteboard/index.html')
    page.locator('canvas.interactive').wait_for(timeout=60_000)
    page.wait_for_timeout(1500)
    page.locator('label:has([data-testid="toolbar-rectangle"])').click()
    page.mouse.move(500, 300)
    page.mouse.down()
    page.mouse.move(800, 500, steps=8)
    page.mouse.up()
    page.wait_for_timeout(2500)
    kept = "Object.values(localStorage).some(v=>v.includes('\"rectangle\"'))"
    need(page.evaluate(kept), '畫了方形卻沒有自動存檔')
    page.reload()
    page.locator('canvas.interactive').wait_for(timeout=60_000)
    need(page.evaluate(kept), '重新整理後圖不見了')
    return '畫方形、重新整理後還在'


def flow(page):
    page.goto(SITE + 'drawio/index.html?offline=1&stealth=1&lang=zh-tw')
    page.locator('.geDiagramContainer').first.wait_for(timeout=60_000)
    page.wait_for_timeout(2000)
    before = page.locator('.geDiagramContainer svg g g g').count()
    page.locator('.geSidebar a.geItem').first.click()
    page.wait_for_timeout(1000)
    need(page.locator('.geDiagramContainer svg g g g').count() > before, '點元件沒有加到畫布')
    return '加得進元件'


def svg(page):
    page.goto(SITE + 'svg/index.html')
    page.locator('#svgcontent').wait_for(state='attached', timeout=60_000)
    page.wait_for_timeout(1500)
    page.locator('#storage_ok').click()  # 第一次打開會問要不要存在瀏覽器
    page.wait_for_timeout(500)
    page.locator('#tools_rect').click()
    box = page.locator('#svgcanvas').bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    page.mouse.move(x - 60, y - 40)
    page.mouse.down()
    page.mouse.move(x + 60, y + 40, steps=6)
    page.mouse.up()
    page.wait_for_timeout(500)
    need(page.locator('#svgcontent rect').count() > 0, '畫不出方形')
    return '畫得出方形'


def paint(page):
    page.goto(SITE + 'image/index.html')
    page.locator('#canvas_minipaint').wait_for(timeout=60_000)
    page.wait_for_timeout(2500)
    ink = "()=>{const c=document.querySelector('#canvas_minipaint'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let h=0;for(let i=0;i<d.length;i+=4)h=(h*31+d[i]+d[i+1]*3+d[i+2]*7+d[i+3])|0;return h}"
    before = page.evaluate(ink)
    page.keyboard.press('b')
    box = page.locator('#canvas_minipaint').bounding_box()
    page.mouse.move(box['x'] + 200, box['y'] + 200)
    page.mouse.down()
    page.mouse.move(box['x'] + 400, box['y'] + 330, steps=12)
    page.mouse.up()
    page.wait_for_timeout(800)
    need(page.evaluate(ink) != before, '筆刷畫不上去')
    return '筆刷畫得上去'


def icons(page):
    page.goto(SITE + 'icons/index.html')
    page.fill('#q', 'home')
    page.wait_for_timeout(800)
    page.locator('#grid > *').first.click()
    _, data = saved(page, lambda: page.click('#dlpng'))
    need(data.startswith(b'\x89PNG'), '下載的不是 PNG')
    return page.inner_text('#count')


def fonts(page):
    page.goto(SITE + 'fonts/index.html')
    page.evaluate('document.fonts.ready.then(()=>1)')
    need(page.evaluate("[...document.fonts].some(f=>f.status==='loaded')"), '字型沒有載入')
    return '字型有載入'


def home(page):
    page.goto(SITE)
    page.wait_for_selector('.go')
    page.wait_for_timeout(500)
    n = page.locator('.go').count()
    need(n == 28 if ALL else n > 12, f'首頁工具數量不對：{n} 個')
    page.fill('#find', '坪')
    page.keyboard.press('Enter')
    frame = page.frame_locator('#frames iframe')
    frame.locator('#unit-v').fill('30')
    need('99.17' in frame.locator('.units').inner_text(), '坪數換算不對')
    held = []
    page.route('**/toolbox/qr/index.html', lambda r: held.append(r))  # 先卡住，看載入中的提示
    page.goto(SITE + '#qr')
    page.locator('#frames p').wait_for(state='visible')
    page.wait_for_function("document.querySelector('#frames p').textContent.includes('第一次打開比較久')", timeout=10_000)
    need(page.evaluate("getComputedStyle(document.querySelector('#frames iframe:not([hidden])')).opacity") == '0', '空白頁蓋住了載入中的提示')
    held[0].continue_()
    page.locator('#frames p').wait_for(state='detached')
    need(page.evaluate("getComputedStyle(document.querySelector('#frames iframe:not([hidden])')).opacity") == '1', '載入完還是看不到工具')
    need(page.locator('.tab').count() >= 1, '分頁沒有出現')
    page.set_viewport_size({'width': 380, 'height': 760})
    need(page.evaluate('document.documentElement.scrollWidth<=innerWidth'), '手機寬度會左右溢出')
    return f'{n} 個工具，搜尋、分頁、載入提示、手機版正常'


TESTS = {
    '首頁': home, '合併 PDF': pdf('merge-pdf', ['a.pdf', 'b.pdf']), '整理頁面': pdf('organize-pdf', ['a.pdf']),
    'PDF 轉圖片': pdf('pdf-to-jpg', ['a.pdf'], b'PK'), '圖片轉 PDF': pdf('image-to-pdf', ['photo.jpg']),
    '壓縮 PDF': pdf('compress-pdf', ['a.pdf']), 'OCR': ocr,
    '轉檔：圖片': vert('photo.png', (b'\xff\xd8', b'RIFF', b'\x89PNG')), '轉檔：音訊': vert('tone.wav', (b'ID3', b'\xff'), True),
    '轉檔：Word': vert('doc.docx', ('你好'.encode(),), True), '轉檔：圖片（分頁）': vert('photo.png', (b'\xff\xd8', b'RIFF', b'\x89PNG'), True), '轉檔：各頁面': vert_pages, 'PDF 工具清單': pdf_index, '全站連結': links, '壓縮縮圖': squeeze, 'QR Code': qr, 'CyberChef': chef,
    '手繪白板': board, '流程圖': flow, 'SVG 編輯': svg, '圖片編輯器': paint, '圖示庫': icons, '中文字型': fonts,
}


NEEDS = {'壓縮縮圖': 'compress', 'QR Code': 'qr', 'CyberChef': 'cyberchef', '手繪白板': 'whiteboard', '流程圖': 'drawio',
         'SVG 編輯': 'svg', '圖片編輯器': 'image', '圖示庫': 'icons', '中文字型': 'fonts', '首頁': None, '全站連結': None}
with open(os.path.join(ROOT, 'toolbox', 'packs.json')) as f:
    PACKS = set(json.load(f))
ALL = len(PACKS) == 11
# 沒有放上來的工具就不測；其餘每一套都要測
TESTS = {k: v for k, v in TESTS.items() if (n := NEEDS.get(k, 'vert' if k.startswith('轉檔') else 'pdf')) is None or n in PACKS}


def main():
    fixtures()
    server = Server(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failed, lines = [], ['| 工具 | 結果 | 說明 |', '|---|---|---|']
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, test in TESTS.items():
            context = browser.new_context(accept_downloads=True, viewport={'width': 1280, 'height': 860}, locale='zh-TW')
            page, outside, t = context.new_page(), set(), time.time()
            page.on('response', lambda r: outside.add(r.url[:80]) if r.url.startswith('http') and not r.url.startswith(f'http://127.0.0.1:{PORT}/') else None)
            page.on('dialog', lambda d: d.accept())
            try:
                note = test(page)
                need(not outside, f'連到外面的網站了：{sorted(outside)[:3]}')
                ok = True
            except Exception as e:
                ok, note = False, str(e).split('\n')[0][:300]
                failed.append(name)
                try:
                    os.makedirs('shots', exist_ok=True)
                    page.screenshot(path=f'shots/{len(failed)}.png')
                except Exception:
                    pass
                traceback.print_exc()
            line = f"| {name} | {'通過' if ok else '**失敗**'} | {note}（{time.time() - t:.0f} 秒） |"
            lines.append(line)
            print(line, flush=True)
            context.close()
        browser.close()
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    if failed:
        sys.exit('沒通過：' + '、'.join(failed))


if __name__ == '__main__':
    main()
