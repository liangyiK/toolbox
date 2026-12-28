import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createReadStream, existsSync } from 'node:fs';
import { Readable } from 'node:stream';
import test from 'node:test';
import files, { partSize } from '../_site/cloudflare/parts.mjs';
import worker from './worker.mjs';

const ORIGIN = 'https://toolbox.example';
const assets = new URL('../_site/cloudflare/assets/', import.meta.url);
function request(path, {method = 'GET', headers, ranges = true} = {}) {
  const ASSETS = {
    async fetch(req) {
      const url = new URL(req.url);
      assert.equal(url.origin, ORIGIN);
      const file = new URL(url.pathname.slice(1), assets);
      if (!existsSync(file)) return new Response(null, {status: 404});
      if (req.method === 'HEAD') return new Response(null);
      const range = ranges && /^bytes=(\d+)-(\d+)$/.exec(req.headers.get('Range') ?? '');
      const opts = range ? {start: Number(range[1]), end: Number(range[2])} : {};
      const body = Readable.toWeb(createReadStream(file, opts));
      return new Response(body, {status: range ? 206 : 200});
    },
  };
  return worker.fetch(new Request(ORIGIN + path, {method, headers}), { ASSETS });
}

test('保留主站前綴和查詢字串，僅供靜態讀取', async () => {
  assert.equal((await request('/?ref=test')).headers.get('Location'), ORIGIN + '/toolbox/?ref=test');
  assert.equal((await request('/toolbox')).status, 308);
  const home = await (await request('/toolbox/')).text();
  assert.match(home, /我的工具箱/);
  assert.match(home, /Content-Security-Policy/);
  assert.match(home, /github.com\/liangyiK\/toolbox/);
  assert.equal((await request('/toolbox/', {method:'POST'})).status, 405);
  assert.equal((await request('/toolbox/nothing-here')).status, 404);
  assert.equal((await request('/toolbox/qr')).status, 308);
  assert.equal((await request('/toolbox/qr/', {method:'HEAD'})).status, 200);
});

for (const [path, file] of Object.entries(files)) {
  test('分段還原並驗證完整性與跨段 Range ' + path, async () => {
    assert.equal((await request(file.parts[0])).status, 404);
    const res = await request(path);
    assert.equal(res.status, 200);
    assert.equal(res.headers.get('Content-Type'), file.type);
    const digest = createHash('sha256');
    for await (const data of res.body) digest.update(data);
    assert.equal('"' + digest.digest('hex') + '"', file.etag);
    const head = await request(path, {method: 'HEAD'});
    assert.equal(head.headers.get('Content-Length'), String(file.size));
    assert.equal(head.body, null);
    assert.equal((await request(path, {headers:{'If-None-Match':file.etag}})).status, 304);
    for (const [range, first, last] of [
      ['bytes=' + (partSize - 3) + '-' + (partSize + 5), partSize - 3, partSize + 5],
      ['bytes=-8',file.size - 8,file.size - 1],
      ['bytes=' + (file.size - 1) + '-',file.size - 1,file.size - 1],
    ]) {
      const options = {headers:{Range:range}};
      const response = await request(path, options);
      assert.equal(response.status, 206);
      assert.equal(response.headers.get('Content-Range'), 'bytes ' + first + '-' + last + '/' + file.size);
      const direct = await response.arrayBuffer();
      assert.equal(direct.byteLength, last - first + 1);
      const fallback = await request(path, {...options,ranges:false});
      assert.deepEqual(await fallback.arrayBuffer(), direct);
    }
    assert.equal((await request(path, {headers:{Range:'bytes=' + file.size + '-'}})).status, 416);
  });
}
