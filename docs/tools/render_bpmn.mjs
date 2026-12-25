import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
import { loadPuppeteer } from './svg_preview.mjs';
const require = createRequire(import.meta.url);
const [, , src, dest] = process.argv;
const pup = await loadPuppeteer();
const browser = await pup.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true});
try {
 const page = await browser.newPage();
 await page.setViewport({width:1650,height:1000});
 await page.setContent('<div id="canvas" style="width:1600px;height:960px"></div>');
 await page.addScriptTag({path: require.resolve('bpmn-js/dist/bpmn-viewer.production.min.js')});
 const svg = await page.evaluate(async xml => {
    const viewer = new BpmnJS({container:'#canvas',textRenderer:{defaultStyle:{fontFamily:'Arial',fontSize:12},externalStyle:{fontSize:11.5}}});
    const {warnings} = await viewer.importXML(xml);
    if(warnings.length) throw Error(warnings.map(w=>w.message).join('\n'));
    const {svg} = await viewer.saveSVG();
    // Надписи сохраняют контраст и в печатной версии.
    const tree = new DOMParser().parseFromString(svg, 'image/svg+xml');
    const root = tree.documentElement;
    for (const label of root.querySelectorAll('text')) label.style.fill = '#12233f';
    for (const el of root.querySelectorAll('.djs-visual > rect, .djs-visual > polygon, .djs-visual > circle, .djs-connection .djs-visual > path')) {
        if (el.style.strokeWidth === '2px') el.style.strokeWidth = '1.5px';
        if (el.style.strokeWidth === '4px') el.style.strokeWidth = '2.7px';
    }
    // Обход в месте пересечения возврата после отказа с передачей заявки.
    const back = root.querySelector('[data-element-id="F_Decision_Analyze"] .djs-visual > path');
    if (back) {
        back.setAttribute('d', back.getAttribute('d').replace('900,637L370,637',
           '900,637L718,637Q710,644 702,637L370,637'));
    }
    return new XMLSerializer().serializeToString(root);
 }, await fs.readFile(src,'utf8'));
 await fs.writeFile(dest,svg);
} finally {await browser.close();}
