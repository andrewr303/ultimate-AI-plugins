#!/usr/bin/env node
// Build a review sheet for share images with Playwright.
//   preview: one image at full size, at 600 and 400 px, with safe-area guides,
//            an X-style 2:1 crop, a square crop and a Messages-style caption.
//   compare: several images side by side with labels and 400 px thumbnails.
// The crops and captions are approximations for judging layout, not platform renders.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const HELP = `Build a review sheet for share images.

  node sheet.mjs preview --image <file> --out <sheet.png> [--title <text>] [--domain <host>]
  node sheet.mjs compare --image <file> --label <text> [--image <file> --label <text> ...]
                         [--today <file>] [--heading <text>] --out <sheet.png>

  Both modes accept --note <text> to replace the line under the heading.

Options:
  --scale <n>              Device scale factor for the sheet (default: 1).
  --executable-path <file> Chromium binary (or set OG_CHROMIUM_PATH).
  --help                   Show this help.`;

const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif' };

function parseArgs(argv) {
  const mode = argv[0];
  if (!mode || mode === '--help' || mode === '-h') { console.log(HELP); process.exit(0); }
  if (!['preview', 'compare'].includes(mode)) throw new Error(`Unknown mode: ${mode} (use preview or compare)`);
  const opts = { mode, images: [], labels: [], scale: 1, title: '', domain: '', heading: '', note: '' };
  for (let i = 1; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') { console.log(HELP); process.exit(0); }
    const value = argv[i + 1];
    if (value === undefined || value.startsWith('--')) throw new Error(`Missing value for ${arg}`);
    i += 1;
    if (arg === '--image') opts.images.push(value);
    else if (arg === '--label') opts.labels.push(value);
    else if (arg === '--out') opts.out = value;
    else if (arg === '--today') opts.today = value;
    else if (arg === '--title') opts.title = value;
    else if (arg === '--domain') opts.domain = value;
    else if (arg === '--heading') opts.heading = value;
    else if (arg === '--note') opts.note = value;
    else if (arg === '--scale') opts.scale = Number(value);
    else if (arg === '--executable-path') opts.executablePath = value;
    else throw new Error(`Unknown option: ${arg}`);
  }
  if (!opts.out || !opts.images.length) throw new Error('--image and --out are required (see --help)');
  if (opts.mode === 'preview' && opts.images.length !== 1) throw new Error('preview takes exactly one --image');
  if (opts.mode === 'compare' && opts.labels.length !== opts.images.length) {
    throw new Error('compare needs one --label per --image');
  }
  return opts;
}

function dataUrl(file) {
  const mime = MIME[path.extname(file).toLowerCase()];
  if (!mime) throw new Error(`Unsupported image type: ${file}`);
  return `data:${mime};base64,${fs.readFileSync(file).toString('base64')}`;
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const kb = (file) => `${Math.round(fs.statSync(file).size / 1024)} KB`;

const BASE_CSS = `
*{box-sizing:border-box;margin:0}
body{background:#f4f4f2;color:#1b1b1f;font:16px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;padding:32px;width:max-content}
h1{font-size:26px;font-weight:700;margin-bottom:6px}
.note{color:#4a4a52;font-size:15px;margin-bottom:24px;max-width:1240px}
.label{font-size:15px;font-weight:600;color:#33333a;margin:0 0 8px}
.meta{font:13px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;color:#4a4a52;margin-top:6px}
.row{display:flex;gap:28px;align-items:flex-start;margin-bottom:28px}
.panel{background:#fff;border:1px solid #dcdcd6;border-radius:14px;padding:18px}
.img{display:block;border-radius:6px}
.badge{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:3px 8px;border-radius:999px;background:#1b1b1f;color:#fff;margin-right:8px;vertical-align:2px}
.today .badge{background:#0b6e4f}
`;

function previewHtml(opts) {
  const src = dataUrl(opts.images[0]);
  const title = esc(opts.title || 'Page title from og:title');
  const domain = esc(opts.domain || 'example.com');
  return `<!doctype html><html><head><style>${BASE_CSS}
.guides{position:relative;width:600px}
.guides img{width:600px}
.g{position:absolute;pointer-events:none}
.margin{inset:30px;border:2px dashed #ff3b8d}
.square{top:0;bottom:0;left:142.5px;width:315px;border-left:2px dashed #00b3ff;border-right:2px dashed #00b3ff}
.xzone{left:0;bottom:0;width:180px;height:40px;background:rgba(255,196,0,.45);border-top:2px solid #ffb000;border-right:2px solid #ffb000}
.crop{left:0;right:0;height:8px;background:rgba(255,59,141,.35)}
.legend span{display:inline-block;margin-right:14px;font-size:13px}
.legend i{display:inline-block;width:14px;height:10px;margin-right:5px;vertical-align:0}
.xcard{width:560px;border:1px solid #cfd9de;border-radius:16px;overflow:hidden;position:relative;background:#000}
.xcard .crop2{width:560px;height:280px;overflow:hidden;position:relative}
.xcard .crop2 img{width:560px;position:absolute;top:50%;transform:translateY(-50%)}
.xcard .chip{position:absolute;left:12px;bottom:12px;background:rgba(0,0,0,.77);color:#fff;font-size:13px;padding:2px 6px;border-radius:4px}
.bubble{width:340px;border-radius:18px;overflow:hidden;background:#e9e9eb}
.bubble img{width:340px;display:block}
.bubble .cap{padding:10px 14px 12px}
.bubble .t{font-weight:600;font-size:15px;line-height:1.25}
.bubble .d{color:#4a4a52;font-size:13px;margin-top:2px}
.sq{width:200px;height:200px;overflow:hidden;border-radius:10px;position:relative}
.sq img{height:200px;position:absolute;left:50%;transform:translateX(-50%)}
</style></head><body>
<h1>Share preview check</h1>
<p class="note">${esc(path.basename(opts.images[0]))} · <span id="dims"></span> · ${kb(opts.images[0])}. ${esc(opts.note || 'Crops and captions approximate common link previews to judge layout and legibility; they are not platform renders.')}</p>
<div class="row"><div class="panel"><p class="label">Full size</p><img id="full" class="img" src="${src}" width="1200"></div></div>
<div class="row">
  <div class="panel"><p class="label">Safe areas (shown at 600 px)</p>
    <div class="guides"><img class="img" src="${src}">
      <div class="g margin"></div><div class="g square"></div><div class="g xzone"></div>
      <div class="g crop" style="top:0"></div><div class="g crop" style="bottom:0"></div></div>
    <p class="legend meta"><span><i style="border:2px dashed #ff3b8d"></i>60 px margins</span><span><i style="border:2px dashed #00b3ff"></i>centered square</span><span><i style="background:#ffc400"></i>X domain label</span><span><i style="background:#ff3b8d88"></i>2:1 trim</span></p></div>
  <div class="panel"><p class="label">400 px wide</p><img class="img" src="${src}" width="400">
    <p class="label" style="margin-top:18px">300 px wide</p><img class="img" src="${src}" width="300"></div>
</div>
<div class="row">
  <div class="panel"><p class="label">2:1 crop with domain label (X-like)</p>
    <div class="xcard"><div class="crop2"><img src="${src}"></div><span class="chip">From ${domain}</span></div></div>
  <div class="panel"><p class="label">Image with caption (Messages-like)</p>
    <div class="bubble"><img src="${src}"><div class="cap"><div class="t">${title}</div><div class="d">${domain}</div></div></div></div>
  <div class="panel"><p class="label">Square center crop</p><div class="sq"><img src="${src}"></div></div>
</div>
<script>const i=document.getElementById('full');const s=()=>{document.getElementById('dims').textContent=i.naturalWidth+' × '+i.naturalHeight+' px'};i.complete?s():i.onload=s;</script>
</body></html>`;
}

function compareHtml(opts) {
  const entries = [];
  if (opts.today) entries.push({ file: opts.today, label: 'Current image', today: true });
  opts.images.forEach((file, i) => entries.push({ file, label: opts.labels[i] }));
  const rows = entries.map((e, i) => {
    const src = dataUrl(e.file);
    return `<div class="row panel ${e.today ? 'today' : ''}">
  <div><p class="label"><span class="badge">${e.today ? 'Today' : 'Option'}</span>${esc(e.label)}</p>
    <img class="img" data-i="${i}" src="${src}" width="840"><p class="meta" id="m${i}">${kb(e.file)}</p></div>
  <div><p class="label">At 400 px</p><img class="img" src="${src}" width="400">
    <p class="label" style="margin-top:16px">Square crop</p>
    <div style="width:180px;height:180px;overflow:hidden;border-radius:10px;position:relative"><img src="${src}" style="height:180px;position:absolute;left:50%;transform:translateX(-50%)"></div></div>
</div>`;
  }).join('\n');
  return `<!doctype html><html><head><style>${BASE_CSS}</style></head><body>
<h1>${esc(opts.heading || 'Share image options')}</h1>
<p class="note">${esc(opts.note || 'Each option at 840 px, at 400 px (a typical feed preview) and as a centered square crop.')}</p>
${rows}
<script>document.querySelectorAll('img[data-i]').forEach(i=>{const s=()=>{const m=document.getElementById('m'+i.dataset.i);m.textContent=i.naturalWidth+' × '+i.naturalHeight+' px · '+m.textContent};i.complete?s():i.onload=s;});</script>
</body></html>`;
}

function loadPlaywright() {
  for (const attempt of [
    () => createRequire(path.join(process.cwd(), 'noop.js'))('playwright'),
    () => createRequire(import.meta.url)('playwright'),
  ]) {
    try { return attempt(); } catch { /* next */ }
  }
  throw new Error('Playwright not found. Run from the project root where playwright is installed, or set NODE_PATH.');
}

async function main() {
  let opts;
  try { opts = parseArgs(process.argv.slice(2)); } catch (error) {
    console.error(String(error.message || error));
    process.exit(2);
  }
  const html = opts.mode === 'preview' ? previewHtml(opts) : compareHtml(opts);
  const { chromium } = loadPlaywright();
  const executablePath = opts.executablePath || process.env.OG_CHROMIUM_PATH || undefined;
  const browser = await chromium.launch(executablePath ? { executablePath } : {});
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 900 }, deviceScaleFactor: opts.scale });
    await page.setContent(html, { waitUntil: 'load' });
    await page.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => { i.onload = r; i.onerror = r; })))));
    fs.mkdirSync(path.dirname(path.resolve(opts.out)), { recursive: true });
    await page.screenshot({ path: opts.out, fullPage: true });
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({ out: opts.out, bytes: fs.statSync(opts.out).size }));
}

main().catch((error) => { console.error(String(error.message || error)); process.exit(1); });
