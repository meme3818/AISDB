// Capture UI screenshots with Playwright (Microsoft Edge channel).
// Usage: node scripts/capture_ui.mjs [baseUrl] [outDir]
import { chromium } from '../_env/pw/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';

const base = process.argv[2] || 'http://127.0.0.1:5173/#';
const outDir = process.argv[3] || 'screenshots';
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({
  channel: 'msedge',
  headless: true,
  args: ['--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1']
});
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();
page.on('dialog', (d) => d.dismiss());

async function shot(name, url, prepare, waitMs = 1500) {
  await page.goto(`${base}${url}`, { waitUntil: 'networkidle' });
  // hash 路由只改 URL 不会重新挂载组件，这里强制刷新一次，保证 onMounted 的深链接逻辑执行
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForTimeout(600);
  if (prepare) await prepare();
  await page.waitForTimeout(waitMs);
  await page.screenshot({ path: path.join(outDir, `${name}.png`) });
  console.log('saved', name);
}

// 1. dashboard
await shot('dashboard', '/dashboard');

// 2. vessel list
await shot('vessels', '/vessels');

// 3. vessel detail drawer
await shot('vessel_detail', '/vessels?mmsi=366629000', async () => {
  await page.waitForSelector('.el-drawer');
  await page.waitForTimeout(900);
});

// 4. track
await shot('track_cargo', '/track?mmsi=366629000', async () => {
  await page.waitForSelector('.leaflet-container');
  await page.waitForTimeout(2500);
}, 2500);

// 5. ports
await shot('ports', '/ports', async () => {
  await page.waitForSelector('.el-table__row');
  await page.waitForTimeout(800);
});

// 6. dock dialog
await shot('dock_dialog', '/ports', async () => {
  await page.click('button:has-text("靠泊登记")');
  await page.waitForSelector('.el-dialog');
  await page.waitForTimeout(800);
});

// 7. data quality
await shot('data', '/data', async () => {
  await page.waitForSelector('.el-table__row');
  await page.waitForTimeout(800);
});

await browser.close();
