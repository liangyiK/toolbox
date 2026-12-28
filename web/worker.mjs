// Most requests go straight to Workers Static Assets. Only the directory
// fallback and oversized binaries need application code.
import files, { partSize } from '../_site/cloudflare/parts.mjs';

function byteRange(header, size) {
  const match = /^bytes=(\d*)-(\d*)$/i.exec(header ?? '');
  if (!match || !(match[1] || match[2])) return null; // Ignore unknown or multipart ranges.
  const start = match[1] ? Number(match[1]) : Math.max(0, size - Number(match[2]));
  const end = match[1] && match[2] ? Math.min(Number(match[2]), size - 1) : size - 1;
  if (start >= size || start > end) return false;
  return [start, end];
}

// Stream on demand. At most one asset is open at once, even for a very large WASM.
async function* readParts(origin, assets, file, start, end) {
  for (let i = Math.floor(start / partSize); i <= Math.floor(end / partSize); i++) {
    const first = Math.max(start - i * partSize, 0);
    const last = Math.min(end - i * partSize, partSize - 1);
    const req = new Request(new URL(file.parts[i], origin), {
      headers: { Range: 'bytes=' + first + '-' + last, 'Accept-Encoding': 'identity' },
    });
    const response = await assets.fetch(req);
    if (![200, 206].includes(response.status) || !response.body) throw new Error('Missing asset part');
    let pos = response.status === 206 ? first : 0;
    const reader = response.body.getReader();
    try {
      while (pos <= last) {
        const { done, value } = await reader.read();
        if (done) throw new Error('Truncated asset part');
        if (pos + value.length > first) yield value.subarray(Math.max(0, first - pos), last + 1 - pos);
        pos += value.length;
      }
    } finally {
      await reader.cancel();
    }
  }
}

export function largeResponse(request, assets, file) {
  const {size, type, etag} = file;
  const headers = new Headers({
    'Content-Type': type, 'Accept-Ranges': 'bytes', 'ETag': etag,
    'Cache-Control': 'public, max-age=0, must-revalidate',
  });
  if (request.headers.get('If-None-Match') === etag) return new Response(null, { status: 304, headers });
  const validator = request.headers.get('If-Range');
  const range = request.method === 'GET' && (!validator || validator === etag)
    ? byteRange(request.headers.get('Range'), size) : null;
  if (range === false) {
    headers.set('Content-Range', 'bytes */' + size);
    return new Response(null, {status: 416, headers});
  }
  const [start, end] = range ?? [0, size - 1];
  const length = end - start + 1;
  headers.set('Content-Length', String(length));
  if (range) headers.set('Content-Range', 'bytes ' + start + '-' + end + '/' + size);
  if (request.method === 'HEAD') return new Response(null, {headers});
  const chunks = readParts(request.url, assets, file, start, end);
  const source = new ReadableStream({
    async pull(controller) {
      const chunk = await chunks.next();
      if (chunk.done) controller.close();
      else controller.enqueue(chunk.value);
    },
    cancel() { return chunks.return(); },
  });
  // Workers only emits Content-Length for a fixed length stream.
  if (typeof FixedLengthStream === 'function') {
    const { readable, writable } = new FixedLengthStream(length);
    source.pipeTo(writable).catch(() => {}); // A failed pipe also errors the readable side.
    return new Response(readable, {status: range ? 206 : 200, headers});
  }
  return new Response(source, {status: range ? 206 : 200, headers});
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET' && request.method !== 'HEAD')
      return new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } });
    const url = new URL(request.url);
    if (url.pathname === '/' || url.pathname === '/toolbox') {
      url.pathname = '/toolbox/';
      return Response.redirect(url, 308);
    }
    if (!url.pathname.startsWith('/toolbox/')) return new Response(null, {status: 404});
    let path;
    try { path = decodeURIComponent(url.pathname); }
    catch { return new Response(null, {status: 400}); }
    if (Object.hasOwn(files, path)) return largeResponse(request, env.ASSETS, files[path]);
    if (url.pathname.endsWith('/')) {
      url.pathname += 'index.html';
      return env.ASSETS.fetch(new Request(url, { method: request.method }));
    }
    // Unmatched extensionless links in bundled apps may point to a page or a directory.
    if (!url.pathname.split('/').pop().includes('.')) {
      const page = new URL(url);
      page.pathname += '.html';
      const response = await env.ASSETS.fetch(new Request(page, { method: request.method }));
      if (response.status !== 404) return response;
      const index = new URL(url);
      index.pathname += '/index.html';
      if ((await env.ASSETS.fetch(new Request(index, {method: 'HEAD'}))).ok) {
        url.pathname += '/';
        return Response.redirect(url, 308);
      }
    }
    return new Response(null, { status: 404 });
  },
};
