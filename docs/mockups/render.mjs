// Макеты экранов → PDF по одному на экран (вектор). Затем docs/mockups/pdf_to_svg.py делает из них SVG.
// Запуск: node docs/mockups/render.mjs out_dir
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { loadPuppeteer } from '../tools/svg_preview.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.resolve(process.argv[2]);
await fs.mkdir(out, { recursive: true });
const puppeteer = await loadPuppeteer();
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: true, args: ['--lang=ru-RU'] });
const page = await browser.newPage();
await page.goto(pathToFileURL(path.join(here, 'mockups.html')).href);
const screens = { alerts: '14_ui_alerts', recognition: '15_ui_recognition', position: '16_ui_position' };
for (const [id, name] of Object.entries(screens)) {
  const box = await page.evaluate(sel => {
    document.querySelectorAll('section').forEach(s => { s.style.display = s.id === sel ? 'block' : 'none'; });
    const r = document.getElementById(sel).getBoundingClientRect();
    return { w: Math.ceil(r.width), h: Math.ceil(r.height) };
  }, id);
  await page.pdf({ path: path.join(out, `${name}.pdf`), width: `${box.w}px`, height: `${box.h}px`,
    printBackground: true, pageRanges: '1', margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  console.log('готово:', name);
}
await browser.close();
