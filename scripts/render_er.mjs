import { chromium } from '../_env/pw/node_modules/playwright-core/index.mjs';

const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--no-sandbox', '--disable-gpu'] });
const page = await browser.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 2 });
await page.goto('file:///' + process.cwd().replace(/\\/g, '/') + '/docs/er_diagram.html', { waitUntil: 'networkidle' });
await page.waitForTimeout(800);
await page.screenshot({ path: 'docs/er_diagram.png', clip: { x: 0, y: 0, width: 1500, height: 900 } });
console.log('saved docs/er_diagram.png');
await browser.close();
