"""我的工具箱：直接從 packs 裡的壓縮檔開啟工具，不用解壓縮。
只有這台電腦連得到，也不會對外連線。點兩下「開啟工具箱.bat」就會執行這個檔案。"""
import http.server, json, os, struct, sys, threading, urllib.parse, urllib.request, webbrowser, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOME, PACKS = os.path.join(HERE, 'home'), os.path.join(HERE, 'packs')
PORT = 8790  # 白板和記事存在瀏覽器裡，而且跟著這個號碼走，請不要隨便改

BASE = ("default-src 'self'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' blob: data:; "
        "media-src 'self' blob: data:; object-src 'none'; base-uri 'self'; frame-src 'self' blob:; "
        "form-action 'self'; frame-ancestors 'self'")
INLINE_OK = ('/image/', '/drawio/', '/cyberchef/', '/compress/', '/vert/', '/mini.html')
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
         '.json': 'application/json', '.wasm': 'application/wasm', '.svg': 'image/svg+xml', '.png': 'image/png',
         '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp', '.ico': 'image/x-icon',
         '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf', '.xml': 'text/xml',
         '.txt': 'text/plain; charset=utf-8', '.md': 'text/plain; charset=utf-8', '.gz': 'application/gzip', '.pdf': 'application/pdf',
         '.webmanifest': 'application/manifest+json', '.mp3': 'audio/mpeg', '.mp4': 'video/mp4'}

files, folders, zips = {}, set(), {}


def load():
    if os.path.isdir(PACKS):
        for name in sorted(os.listdir(PACKS)):
            if not name.endswith('.zip'):
                continue
            path = os.path.join(PACKS, name)
            try:
                z = zipfile.ZipFile(path)
            except zipfile.BadZipFile:
                print(f'略過壞掉的檔案：packs\\{name}')
                continue
            zips[path] = z
            for i in z.infolist():
                files['/' + i.filename] = (path, i)
                part = '/' + i.filename
                while (part := part.rsplit('/', 1)[0]) and part not in folders:
                    folders.add(part)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'Toolbox'

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            self.answer()
        except (ConnectionError, TimeoutError):
            self.close_connection = True

    def answer(self):
        # 只接受從本機網址進來的要求，避免其他網站繞進來
        if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'):
            return self.reply(403, b'')
        url = urllib.parse.urlsplit(self.path)
        path = self.at = urllib.parse.unquote(url.path)
        if path == '/packs.json':
            return self.reply(200, json.dumps(sorted(f[1:] for f in folders if f.count('/') == 1)).encode(), '.json')
        if path in folders:
            return self.reply(301, b'', extra={'Location': urllib.parse.quote(path) + '/' + ('?' + url.query if url.query else '')})
        if path.endswith('/'):
            path += 'index.html'
        for name in (path, path + '.html'):
            if name in files:
                return self.packed(name, *files[name])
        name = path[1:]
        full = os.path.join(HOME, name)
        if name and '/' not in name and '\\' not in name and ':' not in name and os.path.isfile(full):
            with open(full, 'rb') as f:
                return self.reply(200, f.read(), os.path.splitext(name)[1])
        self.reply(404, '找不到這個頁面'.encode(), '.txt')

    def packed(self, name, path, i):
        tag, ext = f'"{i.CRC:08x}-{i.file_size:x}"', os.path.splitext(name)[1].lower()
        if self.headers.get('If-None-Match') == tag:
            return self.head(304, None, ext, {'ETag': tag})
        zipped = i.compress_type == zipfile.ZIP_DEFLATED and 'gzip' in self.headers.get('Accept-Encoding', '')
        if zipped or i.compress_type == zipfile.ZIP_STORED:
            extra = {'ETag': tag, 'Vary': 'Accept-Encoding'}
            if zipped:
                extra['Content-Encoding'] = 'gzip'
            self.head(200, i.compress_size + (18 if zipped else 0), ext, extra)
            if self.command == 'HEAD':
                return
            with open(path, 'rb') as f:
                f.seek(i.header_offset + 26)
                a, b = struct.unpack('<HH', f.read(4))
                f.seek(a + b, 1)
                if zipped:
                    self.wfile.write(b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff')
                left = i.compress_size
                while left:
                    chunk = f.read(min(left, 1 << 18))
                    self.wfile.write(chunk)
                    left -= len(chunk)
                if zipped:
                    self.wfile.write(struct.pack('<II', i.CRC, i.file_size & 0xffffffff))
            return
        self.head(200, i.file_size, ext, {'ETag': tag, 'Vary': 'Accept-Encoding'})
        if self.command != 'HEAD':
            with zips[path].open(i) as f:
                while chunk := f.read(1 << 18):
                    self.wfile.write(chunk)

    def head(self, code, size, ext, extra=()):
        self.send_response(code)
        if size is not None:
            self.send_header('Content-Length', str(size))
            self.send_header('Content-Type', TYPES.get(ext, 'application/octet-stream'))
        for k, v in dict(extra).items():
            self.send_header(k, v)
        inline = "'unsafe-inline' " if getattr(self, 'at', '').startswith(INLINE_OK) else ''
        self.send_header('Content-Security-Policy', f"script-src 'self' {inline}'wasm-unsafe-eval' 'unsafe-eval' blob:; {BASE}")
        for k, v in (('Cross-Origin-Opener-Policy', 'same-origin'), ('Cross-Origin-Embedder-Policy', 'credentialless'),
                     ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'), ('Cache-Control', 'no-cache')):
            self.send_header(k, v)
        self.end_headers()

    def reply(self, code, body, ext='.txt', extra=()):
        self.head(code, len(body), ext, extra)
        if self.command != 'HEAD':
            self.wfile.write(body)

    def log_message(self, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # Windows 上設成 True 會讓兩個程式搶同一個號碼
    daemon_threads = True
    request_queue_size = 256  # 預設只有 5，一次載入很多檔案時會漏接

    def handle_error(self, request, address):
        # 瀏覽器關分頁時會直接斷線，這是正常的，不用嚇人
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, address)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    args = [a for a in sys.argv[1:] if a != '--no-open']
    port, show = int(args[0]) if args else PORT, '--no-open' not in sys.argv
    url = f'http://127.0.0.1:{port}/'
    try:
        server = Server(('127.0.0.1', port), Handler)
    except OSError:
        try:
            with urllib.request.urlopen(url + 'packs.json', timeout=3) as r:
                ours = r.headers.get('Server', '').startswith('Toolbox')
        except OSError:
            ours = False
        if not ours:
            print(f'打不開：{port} 這個號碼被其他程式占用了。請重新開機後再試一次。')
            return 1
        print('工具箱已經開著了，直接幫你打開頁面。')
        if show:
            webbrowser.open(url)
        return 0
    load()
    print(f'\n  我的工具箱已開啟：{url}\n\n  使用時請讓這個視窗開著（可以縮小）。\n  用完把這個視窗關掉就會停止。\n', flush=True)
    if not zips:
        print('  注意：packs 資料夾是空的，只有小工具能用。\n', flush=True)
    if show:
        threading.Timer(.3, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
