'use strict';
/* 每個工具：代號、名稱、說明、網址、找得到它的其他說法、關掉前要不要提醒存檔 */
const pdf = n => `pdf/zh-TW/${n}.html`;
const GROUPS = [
  ['PDF', [
    ['merge', '合併 PDF', '多個 PDF 接成一份，可拖曳調整順序', pdf('merge-pdf'), '接 併 merge'],
    ['split', '分割 PDF', '依頁碼範圍或每幾頁拆成多個檔', pdf('split-pdf'), '拆 切 split'],
    ['organize', '整理頁面', '看縮圖、拖曳排序、旋轉、刪頁', pdf('organize-pdf'), '排序 旋轉 刪除 頁面'],
    ['multi', 'PDF 多功能', '合併、分割、整理在同一個畫面', pdf('pdf-multi-tool'), '合併 分割', 1],
    ['quickpdf', '圖片轉 PDF（快速）', '馬上好，把照片或掃描圖合成一份 A4', 'mini.html#pdf', 'jpg png webp 照片 掃描 合併'],
    ['img2pdf', '圖片轉 PDF（完整）', '支援的格式多、可選品質。第一次要等十幾秒', pdf('image-to-pdf'), 'jpg png tiff bmp 照片 掃描'],
    ['pdf2img', 'PDF 轉圖片', '每一頁存成 JPG', pdf('pdf-to-jpg'), 'jpg 匯出'],
    ['pdfmin', '壓縮 PDF', '縮小檔案大小', pdf('compress-pdf'), '變小 太大 compress'],
    ['ocr', '文字辨識（OCR）', '掃描檔變成可搜尋的 PDF，支援繁中與英文', pdf('ocr-pdf'), '掃描 辨識 文字 擷取'],
    ['pdfall', '全部 PDF 工具', '加密、浮水印、頁碼、簽名等其他功能', pdf('index'), '密碼 加密 解密 浮水印 頁碼 簽名 表單 書籤'],
  ]],
  ['圖片', [
    ['paint', '圖片編輯器', '圖層、裁切、文字。要留圖層請用 File → Save as 選 JSON 或 PSD', 'image/index.html', 'minipaint photoshop 修圖 改圖 裁切 透明 橡皮擦', 1],
    ['squeeze', '壓縮、縮圖', '一次拖進多張，壓縮、改尺寸、轉格式，打包下載', 'compress/zh-TW/', 'webp jpg png 變小 縮小 尺寸'],
    ['svg', 'SVG 編輯', '編輯向量圖、圖示，存成 SVG 或 PNG', 'svg/index.html', '向量 圖示 logo', 1],
    ['qr', 'QR Code', '產生 QR，也能從圖片或截圖讀出內容', 'qr/index.html', '二維碼 條碼 掃描 qrcode 網址'],
  ]],
  ['轉檔與資料', [
    ['vert', '萬用轉檔', '圖片、音訊、Word、Markdown、EPUB 互轉。影片格式不支援', 'vert/', 'vert 轉換 mp3 wav docx epub heic 音樂 文件 格式'],
    ['chef', '資料轉換（CyberChef）', '編碼解碼、雜湊、時間格式、文字擷取', 'cyberchef/index.html', 'base64 hash 編碼 解碼 加密 雜湊 時間戳'],
    ['json', 'JSON 與 CSV', '排版、檢查格式，兩種格式互轉', 'mini.html#json', 'excel 格式化 表格'],
  ]],
  ['畫圖', [
    ['board', '手繪白板', '手寫風格的示意圖。自動存在這個瀏覽器，重要的請存成檔案', 'whiteboard/index.html', 'excalidraw 草圖 白板 手寫', 1],
    ['flow', '流程圖（draw.io）', '流程圖、組織圖、SOP。存檔選「裝置」', 'drawio/index.html?offline=1&stealth=1&lang=zh-tw', 'drawio 組織圖 sop 配置圖 架構圖', 1],
  ]],
  ['文字與記事', [
    ['text', '文字整理', '算字數，清掉空白行、重複行和全形英數', 'mini.html#text', '字數 統計 排序 半形'],
    ['diff', '文字比對', '逐行找出兩段文字哪裡不一樣', 'mini.html#diff', 'compare 差異 比較'],
    ['note', '記事', '隨手記，自動儲存', 'mini.html#note', '筆記 備忘 memo'],
  ]],
  ['日常小工具', [
    ['pass', '密碼產生', '一次產生五組隨機密碼', 'mini.html#pass', 'password 隨機 亂數'],
    ['unit', '單位換算', '包含坪、台斤、台尺等常用單位', 'mini.html#unit', '坪數 台斤 長度 重量 溫度 面積 公斤'],
    ['date', '日期計算', '算天數、推日期、換民國年', 'mini.html#date', '天數 倒數 民國 西元 星期'],
    ['timer', '計時器', '倒數計時和碼錶', 'mini.html#timer', '番茄鐘 碼錶 倒數 鬧鐘'],
  ]],
  ['設計素材', [
    ['icons', '圖示庫', '9,299 個線條圖示，改顏色後下載 SVG 或 PNG（用英文搜尋）', 'icons/index.html', 'icon tabler lucide 圖案'],
    ['fonts', '中文字型', '霞鶩文楷、芫荽、粉圓，免費商用，可下載安裝', 'fonts/index.html', 'font 字體 手寫'],
  ]],
];
const ALL = new Map(GROUPS.flatMap(([group, list]) => list.map(([id, name, desc, url, words, keep]) => [id, { id, name, desc, url, words, keep, group }])));

const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('home.' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('home.' + k, JSON.stringify(v)); } catch { /* 存不了就算了，下次用預設 */ } },
};
let toastTimer;
function toast(text) { const t = $('#toast'); t.textContent = text; t.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 3500); }

const ROOT = location.pathname.replace(/[^/]*$/, ''), LOCAL = ['127.0.0.1', 'localhost'].includes(location.hostname);

/* ---------- 首頁 ---------- */
let pins = store.get('pins', ['merge', 'paint', 'vert', 'squeeze', 'board', 'flow']);
if (!Array.isArray(pins)) pins = [];
let has = () => true;
const usable = () => [...ALL.values()].filter(t => has(t));

function drawPins() {
  const list = pins.map(id => ALL.get(id)).filter(t => t && has(t));
  $('#fav').replaceChildren(...(list.length ? list.map(t => el('button', { type: 'button', onclick: () => go(t.id) }, t.name)) : [el('p', {}, '按工具右邊的星星，就會放到這裡。')]));
}
function pin(id) {
  pins = pins.includes(id) ? pins.filter(x => x !== id) : [...pins, id];
  store.set('pins', pins); drawPins(); drawList();
}
function matches() {
  const words = $('#find').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return usable().filter(t => { const s = (t.name + t.desc + t.words + t.group).toLowerCase(); return words.every(w => s.includes(w)); });
}
/* 按 Enter 時打開最像的那個：名稱先比，再來是說明和別的說法 */
function best() {
  const q = $('#find').value.trim().toLowerCase(), rank = t => t.name.toLowerCase().startsWith(q) ? 0 : t.name.toLowerCase().includes(q) ? 1 : (t.words + t.desc).toLowerCase().includes(q) ? 2 : 3;
  return q ? matches().sort((a, b) => rank(a) - rank(b))[0] : null;
}
function drawList() {
  const hit = matches(), searching = !!$('#find').value.trim();
  $('#fav').hidden = searching; $('#none').hidden = hit.length > 0;
  $('#chest').replaceChildren(...GROUPS.map(([group]) => [group, hit.filter(t => t.group === group)]).filter(([, l]) => l.length).map(([group, list]) =>
    el('section', {}, el('h2', {}, group), ...list.map(t => {
      const on = pins.includes(t.id), star = el('button', { type: 'button', className: 'pin', title: on ? '從常用移除' : '放到常用', onclick: () => { pin(t.id); $(`[data-pin=${t.id}]`)?.focus(); } }, on ? '★' : '☆');
      star.setAttribute('aria-pressed', on); star.setAttribute('aria-label', `${on ? '從常用移除' : '放到常用'}：${t.name}`); star.dataset.pin = t.id;
      return el('div', { className: 'row' }, el('button', { type: 'button', className: 'go', onclick: () => go(t.id) }, el('b', {}, t.name), el('span', {}, t.desc)), star);
    }))));
}

/* ---------- 開啟的工具（分頁） ---------- */
const open = new Map();
let now = null;
const go = id => { if (location.hash.slice(1) === (id || '')) show(id); else location.hash = id || ''; };

function show(id) {
  const t = ALL.get(id);
  now = t && has(t) ? id : null;
  if (now && !open.has(id)) {
    const frame = el('iframe', { className: 'wait', title: t.name, src: t.url, allow: 'fullscreen; clipboard-read; clipboard-write' }), wait = el('p', {}, `正在打開「${t.name}」…`);
    // 工具還沒載完時是一片空白，先蓋著，讓底下的「正在打開」看得到
    const ready = () => { if (!wait.isConnected) return; wait.remove(); frame.classList.remove('wait'); if (now === id) frame.focus(); };
    const slow = setTimeout(() => { wait.textContent = `正在下載「${t.name}」…第一次打開比較久，之後會快很多。`; }, 3000), limit = setTimeout(ready, 60000);
    frame.addEventListener('load', () => { clearTimeout(slow); clearTimeout(limit); ready(); tidy(id, frame); });
    open.set(id, { t, frame, wait });
    $('#frames').append(wait, frame);
  }
  for (const [k, o] of open) { o.frame.hidden = k !== now; o.wait.hidden = k !== now; }
  $('#shelf').hidden = !!now; $('#frames').hidden = !now; $('#pop').hidden = !now;
  if (now) $('#pop').href = t.url;
  document.title = now ? `${t.name}｜我的工具箱` : '我的工具箱';
  drawTabs();
  if (now) open.get(id).frame.focus();
}
/* 有些工具頁有「回工具箱」連結，在分頁裡按了會變成首頁套首頁，所以藏起來；真的走到首頁就關掉那個分頁 */
function tidy(id, frame) {
  try {
    if ([ROOT, ROOT + 'index.html'].includes(frame.contentWindow.location.pathname)) { const o = open.get(id); if (o) { o.frame.remove(); open.delete(id); } if (now === id) go(); else drawTabs(); return; }
    for (const a of frame.contentDocument.querySelectorAll('a.back')) a.hidden = true, a.style.display = 'none';
  } catch { /* 讀不到就算了，不影響使用 */ }
}
function drawTabs() {
  $('#home').setAttribute('aria-current', !now);
  $('#tabs').replaceChildren(...[...open.values()].map(({ t }) => {
    const x = el('button', { type: 'button', className: 'x', title: '關掉', onclick: () => shut(t.id) }, '×'), b = el('button', { type: 'button', onclick: () => go(t.id) }, t.name);
    x.setAttribute('aria-label', `關掉${t.name}`); if (t.id === now) b.setAttribute('aria-current', 'page');
    return el('div', { className: t.id === now ? 'tab on' : 'tab' }, b, x);
  }));
  $('#tabs .on')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}
function shut(id) {
  const o = open.get(id);
  if (o.t.keep && !confirm(`要關掉「${o.t.name}」嗎？\n還沒存成檔案的內容可能會不見。`)) return;
  const ids = [...open.keys()], i = ids.indexOf(id);
  o.frame.remove(); o.wait.remove(); open.delete(id);
  if (now === id) go(ids[i + 1] || ids[i - 1]); else drawTabs();
}

/* ---------- 操作 ---------- */
$('#home').onclick = () => go();
$('#find').addEventListener('input', drawList);
$('#find').addEventListener('keydown', e => {
  if (e.isComposing) return;
  if (e.key === 'Enter') { const t = best(); if (t) { e.target.value = ''; drawList(); go(t.id); } }
  if (e.key === 'Escape') { e.target.value = ''; drawList(); }
});
addEventListener('keydown', e => { if (e.key === '/' && !now && document.activeElement !== $('#find')) { e.preventDefault(); $('#find').focus(); } });
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => { e.preventDefault(); if (e.dataTransfer.files.length) toast('請先打開要用的工具，再把檔案拖進去。'); });
addEventListener('hashchange', () => show(location.hash.slice(1)));

/* 萬用轉檔開啟時會試探記憶體上限，記憶體吃緊時會算成負數，結果什麼檔案都不能轉。先給它 2 GB 就不會試探。語言也預設繁體中文。 */
try { if (!(Number(localStorage.getItem('maxArrayBufferSize')) > 0)) localStorage.setItem('maxArrayBufferSize', String(2 ** 31 - 1)); if (!localStorage.getItem('locale')) localStorage.setItem('locale', 'zh-Hant'); } catch { /* 存不了就照原本的方式 */ }

drawPins(); drawList();
fetch('packs.json').then(r => r.json()).then(list => { has = t => t.url.startsWith('mini.html') || list.includes(t.url.split('/')[0]); }).catch(() => toast(LOCAL ? '工具箱的程式好像關掉了，請重新點兩下「開啟工具箱」。' : '工具清單讀不到，請重新整理頁面。')).finally(() => { drawPins(); drawList(); show(location.hash.slice(1)); });
