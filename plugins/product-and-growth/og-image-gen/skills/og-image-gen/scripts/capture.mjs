#!/usr/bin/env node
// Capture a share-image frame ([data-og-frame] by default) as a PNG with Playwright.
// Usage: node capture.mjs --url <url> --out <file.png> [options]   (run --help for all)
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const HELP = `Capture a share-image frame as a PNG.

Required:
  --url <url>              Page that renders the frame. "{v}" expands per --variants id.
  --out <file>             PNG path to write. "{v}" expands per --variants id.

Options:
  --variants a,b,c         Capture once per id, substituting {v} in --url and --out.
  --selector <css>         Frame element (default: [data-og-frame]).
  --width <px>             Viewport and expected frame width (default: 1200).
  --height <px>            Viewport and expected frame height (default: 630).
  --scale <n>              Device scale factor (default: 1; 2 gives 2400x1260).
  --hide <css>             Extra selector to hide; repeatable.
  --wait <ms>              Extra settle time after fonts and images (default: 250).
  --timeout <ms>           Navigation and selector timeout (default: 30000).
  --expect-font <family>   Fail unless this font family has loaded; repeatable.
  --color-scheme <mode>    Emulate dark or light (default: no emulation).
  --keep-animations        Do not force CSS animations and transitions to their end.
  --allow-broken-images    Do not fail when an <img> inside the frame failed to load.
  --executable-path <file> Chromium binary (or set OG_CHROMIUM_PATH).
  --help                   Show this help.

Prints a JSON array with one result per capture. Exits 1 on any failure.`;

const DEV_OVERLAYS = [
  '#__next-build-indicator', 'nextjs-portal', '[data-nextjs-dialog-overlay]',
  '[data-nextjs-dialog]', '[data-nextjs-toast]', 'vite-error-overlay',
  'astro-dev-toolbar', '.tsqd-parent-container', '.TanStackRouterDevtools',
  '[class*="ReactQueryDevtools"]', '[data-sonner-toaster]', '.Toastify',
  '#webpack-dev-server-client-overlay',
];

function parseArgs(argv) {
  const opts = {
    selector: '[data-og-frame]', width: 1200, height: 630, scale: 1, hide: [],
    wait: 250, timeout: 30000, expectFont: [], variants: null,
  };
  const repeatable = { '--hide': 'hide', '--expect-font': 'expectFont' };
  const flags = { '--keep-animations': 'keepAnimations', '--allow-broken-images': 'allowBrokenImages' };
  const values = {
    '--url': 'url', '--out': 'out', '--selector': 'selector', '--width': 'width',
    '--height': 'height', '--scale': 'scale', '--wait': 'wait', '--timeout': 'timeout',
    '--color-scheme': 'colorScheme', '--executable-path': 'executablePath', '--variants': 'variants',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') { console.log(HELP); process.exit(0); }
    if (flags[arg]) { opts[flags[arg]] = true; continue; }
    const key = repeatable[arg] || values[arg];
    if (!key) throw new Error(`Unknown option: ${arg}`);
    const value = argv[i + 1];
    if (value === undefined || value.startsWith('--')) throw new Error(`Missing value for ${arg}`);
    i += 1;
    if (repeatable[arg]) opts[key].push(value);
    else opts[key] = value;
  }
  for (const key of ['width', 'height', 'scale', 'wait', 'timeout']) {
    opts[key] = Number(opts[key]);
    if (!Number.isFinite(opts[key]) || opts[key] < 0) throw new Error(`--${key} must be a number`);
  }
  if (!opts.url || !opts.out) throw new Error('--url and --out are required (see --help)');
  if (opts.colorScheme && !['dark', 'light'].includes(opts.colorScheme)) {
    throw new Error('--color-scheme must be dark or light');
  }
  opts.variants = opts.variants ? opts.variants.split(',').map((v) => v.trim()).filter(Boolean) : null;
  if (opts.variants && !(opts.url.includes('{v}') && opts.out.includes('{v}'))) {
    throw new Error('--variants needs "{v}" in both --url and --out');
  }
  return opts;
}

function loadPlaywright() {
  const attempts = [
    () => createRequire(path.join(process.cwd(), 'noop.js'))('playwright'),
    () => createRequire(import.meta.url)('playwright'),
    () => createRequire(path.join(process.cwd(), 'noop.js'))('playwright-core'),
  ];
  for (const attempt of attempts) {
    try { return attempt(); } catch { /* try the next resolver */ }
  }
  throw new Error('Playwright not found. Run from the project root where playwright is installed, '
    + 'or add the global module folder to NODE_PATH. This script installs nothing.');
}

async function captureOne(browser, opts, url, out) {
  const context = await browser.newContext({
    viewport: { width: opts.width, height: opts.height },
    deviceScaleFactor: opts.scale,
    reducedMotion: 'reduce',
    ...(opts.colorScheme ? { colorScheme: opts.colorScheme } : {}),
  });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on('pageerror', (error) => consoleErrors.push(String(error.message || error)));
  try {
    const response = await page.goto(url, { waitUntil: 'load', timeout: opts.timeout });
    if (response && response.status() >= 400) throw new Error(`HTTP ${response.status()} for ${url}`);
    const hideCss = [...DEV_OVERLAYS, ...opts.hide].map((s) => `${s}{display:none!important}`).join('\n');
    const motionCss = opts.keepAnimations ? '' : '*,*::before,*::after{animation-duration:0s!important;'
      + 'animation-delay:0s!important;transition-duration:0s!important;transition-delay:0s!important}';
    await page.addStyleTag({ content: `${hideCss}\n${motionCss}\n*{caret-color:transparent!important}` });
    const frame = page.locator(opts.selector).first();
    await frame.waitFor({ state: 'visible', timeout: opts.timeout });
    const status = await frame.evaluate(async (root) => {
      await document.fonts.ready;
      const imgs = [...root.querySelectorAll('img')];
      await Promise.all(imgs.map((img) => (img.complete ? null
        : new Promise((done) => { img.addEventListener('load', done, { once: true }); img.addEventListener('error', done, { once: true }); }))));
      const broken = imgs.filter((img) => !img.naturalWidth).map((img) => img.currentSrc || img.src);
      const fonts = [...new Set([...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/^["']|["']$/g, '')))];
      return { broken, fonts };
    });
    if (opts.wait) await page.waitForTimeout(opts.wait);
    const box = await frame.boundingBox();
    const problems = [];
    if (!box || Math.abs(box.width - opts.width) > 0.5 || Math.abs(box.height - opts.height) > 0.5) {
      problems.push(`frame is ${box ? `${box.width}x${box.height}` : 'not measurable'}, expected ${opts.width}x${opts.height}`);
    }
    if (status.broken.length && !opts.allowBrokenImages) problems.push(`broken images: ${status.broken.join(', ')}`);
    const missingFonts = opts.expectFont.filter((family) => !status.fonts.some((f) => f.toLowerCase() === family.toLowerCase()));
    if (missingFonts.length) problems.push(`fonts not loaded: ${missingFonts.join(', ')}`);
    if (problems.length) throw new Error(problems.join('; '));
    fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
    await frame.screenshot({ path: out, type: 'png', animations: 'disabled' });
    return {
      url, out, ok: true,
      pixels: `${Math.round(opts.width * opts.scale)}x${Math.round(opts.height * opts.scale)}`,
      bytes: fs.statSync(out).size,
      fontsLoaded: status.fonts,
      pageErrors: consoleErrors,
    };
  } finally {
    await context.close();
  }
}

async function main() {
  let opts;
  try { opts = parseArgs(process.argv.slice(2)); } catch (error) {
    console.error(String(error.message || error));
    process.exit(2);
  }
  const { chromium } = loadPlaywright();
  const executablePath = opts.executablePath || process.env.OG_CHROMIUM_PATH || undefined;
  let browser;
  try {
    browser = await chromium.launch(executablePath ? { executablePath } : {});
  } catch (error) {
    console.error(`Chromium failed to launch: ${String(error.message || error).split('\n')[0]}`);
    console.error('Pass --executable-path <chromium> or set OG_CHROMIUM_PATH to a browser already on this machine.');
    process.exit(1);
  }
  const jobs = (opts.variants || [null]).map((v) => ({
    url: v === null ? opts.url : opts.url.replaceAll('{v}', encodeURIComponent(v)),
    out: v === null ? opts.out : opts.out.replaceAll('{v}', v),
  }));
  const results = [];
  for (const job of jobs) {
    try {
      results.push(await captureOne(browser, opts, job.url, job.out));
    } catch (error) {
      results.push({ url: job.url, out: job.out, ok: false, error: String(error.message || error).split('\n')[0] });
    }
  }
  await browser.close();
  console.log(JSON.stringify(results, null, 2));
  process.exit(results.every((r) => r.ok) ? 0 : 1);
}

main();
