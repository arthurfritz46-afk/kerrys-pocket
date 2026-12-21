// Test reel du visualiseur : charge la page, capture console + screenshots.
import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';
import path from 'node:path';

const LIBS = path.resolve('.chromium-libs');

const URL = 'http://localhost:8000/site/';
const OUT = 'previews';

const errors = [];
const logs = [];

const browser = await puppeteer.launch({
  executablePath: await chromium.executablePath(),
  args: [
    ...chromium.args,
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--window-size=1440,900',
  ],
  defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1 },
  headless: true,
  env: { ...process.env, LD_LIBRARY_PATH: LIBS },
});

const page = await browser.newPage();
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
page.on('console', m => {
  const t = `[${m.type()}] ${m.text()}`;
  if (m.type() === 'error') errors.push(t);
  else logs.push(t);
});

await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 30000 });

const webgl2 = await page.evaluate(() => !!document.createElement('canvas').getContext('webgl2'));
logs.push('webgl2: ' + webgl2);

try {
  await page.waitForSelector('#loader.done', { timeout: 25000 });
  logs.push('modele charge: OK');
} catch {
  const msg = await page.$eval('#loader p', el => el.textContent).catch(() => '?');
  errors.push('loader KO: ' + msg);
}

await new Promise(r => setTimeout(r, 2500));
await page.screenshot({ path: `${OUT}/web_1_muscles.png` });

// mode articulations
await page.click('.mode-btn[data-mode="articulations"]');
await new Promise(r => setTimeout(r, 1800));
await page.screenshot({ path: `${OUT}/web_2_articulations.png` });

// clic sur l'os (centre du canvas) -> fiche info
const box = await page.$eval('#canvas', el => {
  const r = el.getBoundingClientRect();
  return { x: r.x + r.width * 0.5, y: r.y + r.height * 0.52 };
});
await page.mouse.click(box.x, box.y);
await new Promise(r => setTimeout(r, 1600));
const infoVisible = await page.$eval('#infocard', el => !el.classList.contains('hidden'));
const infoTitle = await page.$eval('#info-title', el => el.textContent).catch(() => '');
logs.push(`fiche info visible: ${infoVisible} — titre: "${infoTitle}"`);
await page.screenshot({ path: `${OUT}/web_3_info.png` });

// mode os naturel + vue de face
await page.click('.mode-btn[data-mode="os"]');
await page.click('.view-btn[data-view="anterior"]');
await new Promise(r => setTimeout(r, 1800));
await page.screenshot({ path: `${OUT}/web_4_os_face.png` });

// etiquettes masquees ?
const labelCount = await page.$$eval('.lbl', els => els.length);
logs.push(`etiquettes: ${labelCount}`);

console.log('--- LOGS ---');
console.log(logs.join('\n'));
console.log('--- ERREURS ---');
console.log(errors.length ? errors.join('\n') : 'AUCUNE ✓');

await browser.close();
