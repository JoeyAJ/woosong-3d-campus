// WSU-3D：lightmap 縮圖與壓縮、產生 manifest、檢查檔案大小預算。
// 由 compress.sh 呼叫：node finalize.mjs <build/B> <dist/B> <B> "<LM_SIZES>" <webp|ktx2>
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, statSync, existsSync, mkdtempSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import sharp from 'sharp';

const [IN, OUT, B, LM_SIZES, TEX_FORMAT] = process.argv.slice(2);
const sizes = LM_SIZES.split(/\s+/).filter(Boolean).map(Number);

// 驗收預算（與 CHECKLIST.md 一致，改這裡也要改 checklist）
const BUDGET = {
  glbBytes: 2 * 1024 * 1024,          // 單棟 GLB（visual）< 2 MB
  mobileTextureBytes: 4 * 1024 * 1024, // 手機版貼圖總量（GLB 內貼圖 + 1K lightmap 日夜）< 4 MB
};

const kb = (n) => `${(n / 1024).toFixed(1)} KB`;

function readGlbJson(path) {
  const buf = readFileSync(path);
  const len = buf.readUInt32LE(12);
  return JSON.parse(buf.subarray(20, 20 + len).toString('utf8'));
}

function glbStats(path) {
  const j = readGlbJson(path);
  const imageBytes = (j.images || []).reduce((s, im) => s + (j.bufferViews[im.bufferView]?.byteLength || 0), 0);
  let tris = 0;
  for (const m of j.meshes || []) for (const p of m.primitives) {
    const acc = j.accessors[p.indices ?? p.attributes.POSITION];
    tris += Math.floor(acc.count / 3);
  }
  const uv1 = (j.meshes || []).every((m) => m.primitives.every((p) => 'TEXCOORD_1' in p.attributes));
  return {
    bytes: statSync(path).size, imageBytes, images: (j.images || []).length,
    tris, meshes: (j.meshes || []).length, materials: (j.materials || []).length,
    extensions: j.extensionsUsed || [], hasUV1: uv1,
  };
}

const hasToktx = (() => { try { execFileSync('toktx', ['--version'], { stdio: 'ignore' }); return true; } catch { return false; } })();

const lmMeta = existsSync(join(IN, `${B}.lightmaps.json`))
  ? JSON.parse(readFileSync(join(IN, `${B}.lightmaps.json`), 'utf8')) : null;

const manifest = {
  building: B,
  glb: `${B}.glb`,
  collision: `${B}_collision.glb`,
  lightmaps: {},
  // three.js：material.lightMapIntensity = intensity * Math.PI
  lightMapIntensityNote: 'lightMapIntensity = intensity * PI',
};

const tmp = mkdtempSync(join(tmpdir(), 'wsu-lm-'));
try {
  for (const [mode, info] of Object.entries(lmMeta?.modes || {})) {
    const entry = { intensity: info.intensity, sizes: {} };
    for (const size of sizes) {
      const base = `${B}_lm_${mode}_${size}`;
      const src = sharp(join(IN, info.file)).resize(size, size, { kernel: 'lanczos3' });
      await src.clone().webp({ quality: 85, effort: 6 }).toFile(join(OUT, `${base}.webp`));
      const files = { webp: `${base}.webp` };
      if (TEX_FORMAT === 'ktx2' && hasToktx) {
        const png8 = join(tmp, `${base}.png`);
        await src.clone().toColourspace('srgb').png({ compressionLevel: 9 }).toFile(png8);
        // lightmap 是平滑漸層，用 UASTC 才不會有色塊；sRGB 編碼，附 mipmap
        execFileSync('toktx', ['--t2', '--encode', 'uastc', '--uastc_quality', '2', '--zcmp', '18',
          '--genmipmap', '--assign_oetf', 'srgb', join(OUT, `${base}.ktx2`), png8], { stdio: 'inherit' });
        files.ktx2 = `${base}.ktx2`;
      }
      entry.sizes[size] = Object.fromEntries(Object.entries(files).map(([k, f]) => [k, { file: f, bytes: statSync(join(OUT, f)).size }]));
    }
    manifest.lightmaps[mode] = entry;
  }
} finally {
  rmSync(tmp, { recursive: true, force: true });
}

const vis = glbStats(join(OUT, manifest.glb));
const col = glbStats(join(OUT, manifest.collision));
const mobileSize = Math.min(...sizes);
const pickBytes = (s) => s ? (s.ktx2 ?? s.webp).bytes : 0;
const mobileLmBytes = Object.values(manifest.lightmaps).reduce((t, e) => t + pickBytes(e.sizes[mobileSize]), 0);
const mobileTexBytes = vis.imageBytes + mobileLmBytes;
const mobileDownload = vis.bytes + col.bytes + mobileLmBytes;

manifest.stats = { visual: vis, collision: col, mobileLightmapBytes: mobileLmBytes,
  mobileTextureBytes: mobileTexBytes, mobileFirstLoadBytes: mobileDownload, textureFormat: TEX_FORMAT };
writeFileSync(join(OUT, `${B}.manifest.json`), JSON.stringify(manifest, null, 2));

const checks = [
  ['GLB（visual）< 2 MB', vis.bytes < BUDGET.glbBytes, kb(vis.bytes)],
  ['手機貼圖總量 < 4 MB', mobileTexBytes < BUDGET.mobileTextureBytes, kb(mobileTexBytes)],
  ['所有 mesh 都有 UV1（TEXCOORD_1）', vis.hasUV1, vis.hasUV1 ? '有' : '缺少'],
  ['使用 Draco', vis.extensions.includes('KHR_draco_mesh_compression'), vis.extensions.join(', ')],
];
console.log(`\n[WSU] ${B} 壓縮結果`);
console.log(`  visual    ${kb(vis.bytes)}（貼圖 ${vis.images} 張 ${kb(vis.imageBytes)}，${vis.tris.toLocaleString()} 三角面，${vis.meshes} mesh，${vis.materials} 材質）`);
console.log(`  collision ${kb(col.bytes)}（${col.tris.toLocaleString()} 三角面）`);
for (const [m, e] of Object.entries(manifest.lightmaps))
  for (const [s, f] of Object.entries(e.sizes))
    console.log(`  lightmap ${m} ${s}px：${Object.entries(f).map(([k, v]) => `${k} ${kb(v.bytes)}`).join('，')}`);
console.log(`  手機首次下載合計 ≈ ${kb(mobileDownload)}`);
let ok = true;
for (const [name, pass, val] of checks) { console.log(`  ${pass ? '✓' : '✗'} ${name}：${val}`); ok &&= pass; }
console.log(ok ? '[WSU] 檔案大小驗收通過（載入時間與 fps 請用 web/demo.html 在手機上量）' : '[WSU] 有項目未通過，請看上方 ✗');
process.exitCode = ok ? 0 : 2;
