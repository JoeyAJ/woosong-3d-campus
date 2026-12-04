// 用 Chromium 開 web/demo.html，截日景／夜景圖並讀出載入數字。
// 用法：node pipeline/test/shoot.mjs <demo 網址> <輸出資料夾> [throttle]
//   throttle=4g：模擬 4G（下行 9 Mbps、上行 1.5 Mbps、RTT 170 ms，Lighthouse 的 Slow 4G 是 1.6 Mbps/150 ms）
// 數字只是模擬，正式驗收以實機為準（CHECKLIST C-4、C-5）。
import { createRequire } from 'node:module';
const { chromium, devices } = createRequire(import.meta.url)('playwright');
import fs from 'node:fs';
const [url, outDir, throttle] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await browser.newContext(process.env.DESKTOP ? { viewport: { width: 1280, height: 800 } } : { ...devices['Pixel 7'], deviceScaleFactor: 1 });
const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
if (throttle === '4g') {
  await cdp.send('Network.emulateNetworkConditions', {
    offline: false, latency: 170, downloadThroughput: 9e6 / 8, uploadThroughput: 1.5e6 / 8 });
}
// 環境連不到 jsDelivr 時（THREE_LOCAL=<node_modules/three 的路徑>），改從本機提供 three；
// 模擬 4G 時照同樣的頻寬與延遲補上等待時間，讓 decoder 下載也算進載入時間。
if (process.env.THREE_LOCAL) {
  await page.route(/cdn\.jsdelivr\.net\/npm\/three@[^/]+\//, async (route) => {
    const rel = new URL(route.request().url()).pathname.replace(/^\/npm\/three@[^/]+\//, '');
    const body = fs.readFileSync(`${process.env.THREE_LOCAL}/${rel}`);
    if (throttle === '4g') await new Promise((r) => setTimeout(r, 170 + body.length / (9e6 / 8) * 1000));
    const type = rel.endsWith('.wasm') ? 'application/wasm' : 'text/javascript';
    await route.fulfill({ body, contentType: type, headers: { 'access-control-allow-origin': '*' } });
  });
}
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text()); });
await page.goto(url);
await page.waitForFunction(() => window.__wsu && window.__view, null, { timeout: 120000 });
const stats = await page.evaluate(() => window.__wsu.stats);
if (process.env.HIDE_UI) await page.addStyleTag({ content: '#out,button{display:none!important}' });
const views = JSON.parse(process.env.VIEWS || '[[0.7,0.5,1.0,1.0]]');
const shots = [];
for (const mode of ['day', 'night']) {
  await page.evaluate((m) => document.getElementById(m).click(), mode);
  await page.waitForTimeout(1500);
  for (const [i, v] of views.entries()) {
    await page.evaluate(([x, y, z, k]) => {
      const { camera, controls, THREE } = window.__view;
      const box = new THREE.Box3().setFromObject(window.__wsu.visual);
      const c = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length();
      controls.target.copy(c);
      camera.position.copy(c).add(new THREE.Vector3(x, y, z).normalize().multiplyScalar(r * k));
      controls.update();
    }, v);
    await page.waitForTimeout(1200);
    const f = `${outDir}/${mode}_${i}.png`;
    await page.screenshot({ path: f });
    shots.push(f);
  }
}
const fps = await page.evaluate(() => document.getElementById('out').textContent);
console.log(JSON.stringify({ stats, overlay: fps, shots }, null, 1));
await browser.close();
