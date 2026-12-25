"""把 Duet 給的 site 資料夾，壓成 packs 裡一套工具一個檔。
用法：python build_packs.py <site 資料夾>
以後拿到新版，解壓縮後再跑一次就會更新。"""
import concurrent.futures as cf, gzip, lzma, os, struct, sys, time, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'packs')


def squeeze(path):
    """回傳 (壓縮方式, crc, 原始大小, 壓縮後內容)，挑最小又划算的方式。"""
    with open(path, 'rb') as f:
        raw = f.read()
    if path.endswith('.wasm') and raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)  # 為了 Cloudflare 先壓過的檔案，還原後重新壓
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    data, how = c.compress(raw) + c.flush(), zipfile.ZIP_DEFLATED
    if len(raw) >= 100_000 and len(data) < len(raw) * .97:
        filt = {'id': lzma.FILTER_LZMA1, 'preset': 9, 'dict_size': min(64 << 20, max(1 << 16, len(raw)))}
        props = lzma._encode_filter_properties(filt)
        x = lzma.LZMACompressor(lzma.FORMAT_RAW, filters=[filt])
        best = struct.pack('<BBH', 9, 4, len(props)) + props + x.compress(raw) + x.flush()
        if len(best) < len(data) * .92:
            data, how = best, zipfile.ZIP_LZMA
    if len(data) >= len(raw) * .97:
        data, how = raw, zipfile.ZIP_STORED
    return how, zlib.crc32(raw), len(raw), data


def add(z, name, item):
    how, crc, size, data = item
    i = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    i.compress_type, i.CRC, i.file_size, i.compress_size = how, crc, size, len(data)
    if how == zipfile.ZIP_LZMA:
        i.flag_bits |= 2
    z.fp.seek(z.start_dir)
    i.header_offset = z.fp.tell()
    z.fp.write(i.FileHeader(False))
    z.fp.write(data)
    z.start_dir = z.fp.tell()
    z._didModify = True
    z.filelist.append(i)
    z.NameToInfo[name] = i


def main(site):
    os.makedirs(OUT, exist_ok=True)
    apps = sorted(d for d in os.listdir(site) if os.path.isdir(os.path.join(site, d)) and d != '__pycache__')
    if 'pdf' not in apps:
        sys.exit('這個資料夾看起來不是工具箱的 site：' + site)
    start, before, after = time.time(), 0, 0
    with cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2)) as pool:
        for app in apps:
            files = []
            for folder, dirs, names in os.walk(os.path.join(site, app)):
                dirs[:] = [d for d in dirs if d != '__pycache__']
                files += [os.path.join(folder, n) for n in names if not n.endswith(('.map', '.pyc'))]
            files.sort(key=os.path.getsize, reverse=True)
            tmp, final = os.path.join(OUT, app + '.tmp'), os.path.join(OUT, app + '.zip')
            with zipfile.ZipFile(tmp, 'w') as z:
                for path, item in zip(files, pool.map(squeeze, files)):
                    add(z, os.path.relpath(path, site).replace(os.sep, '/'), item)
                    before += os.path.getsize(path)
            os.replace(tmp, final)
            after += os.path.getsize(final)
            print(f'{app:12} {len(files):5} 個檔案 → {os.path.getsize(final) / 1e6:7.1f} MB   {time.time() - start:4.0f} 秒', flush=True)
    print(f'合計 {before / 1e6:.0f} MB → {after / 1e6:.0f} MB')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
