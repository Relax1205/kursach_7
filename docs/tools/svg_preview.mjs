// Снимки SVG в PNG для просмотра схем (не для отчёта): node docs/tools/svg_preview.mjs out_dir file.svg ...
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

export async function loadPuppeteer() {
  try { return (await import('puppeteer-core')).default; } catch { /* нет в docs/node_modules */ }
  const cache = path.join(os.homedir(), 'AppData/Local/npm-cache/_npx');
  for (const entry of await fs.readdir(cache).catch(() => [])) {
    try {
      const req = createRequire(path.join(cache, entry, 'node_modules/puppeteer-core/package.json'));
      return (await import(pathToFileURL(req.resolve('puppeteer-core')))).default;
    } catch { /* следующий каталог */ }
  }
  throw new Error('puppeteer-core не найден');
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [, , outDir, ...files] = process.argv;
  await fs.mkdir(outDir, { recursive: true });
  const puppeteer = await loadPuppeteer();
  const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true });
  const page = await browser.newPage();
  for (const file of files) {
    const svg = await fs.readFile(file, 'utf8');
    const w = Number(/width="([\d.]+)(?:pt|px)?"/.exec(svg)[1]), h = Number(/height="([\d.]+)(?:pt|px)?"/.exec(svg)[1]);
    await page.setViewport({ width: Math.ceil(w), height: Math.ceil(h), deviceScaleFactor: Math.min(1,1000/w) });
    await page.goto(pathToFileURL(path.resolve(file)).href);
    await page.screenshot({ path: path.join(outDir, path.basename(file, '.svg') + '.png') });
  }
  await browser.close();
}
