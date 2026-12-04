// WSU-3D：three.js 載入一棟樓（visual + collision + 日夜 lightmap）。
// 測試版本：three r187（0.187.0）。
//
//   import { createLoaders, loadBuilding } from './wsu-loader.js';
//   const loaders = createLoaders(renderer);
//   const w13 = await loadBuilding('W13', { baseUrl: '/campus/dist/W13/', loaders, mode: 'day' });
//   scene.add(w13.visual);           // 只把 visual 加進場景
//   w13.setMode('night');            // 切換夜景：換 lightmap、開窗戶發光
//   w13.colliders                    // 不渲染，只給 raycast / 移動用
//
// 規則：建築的光影已經烘在 lightmap 裡，場景裡不要再放照到建築的即時燈光，
// 否則會變成雙倍亮度。需要的話只用很弱的 environment 做反光。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';

// 正式上線請把 decoder 放到自己的伺服器，版本要跟 three 一致
const THREE_VERSION = '0.187.0';
const CDN = `https://cdn.jsdelivr.net/npm/three@${THREE_VERSION}/examples/jsm/libs/`;

export function isMobileTier() {
  return matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency || 8) <= 4;
}

/** 整個 app 建一次，所有樓共用。 */
export function createLoaders(renderer, { decoderBase = CDN } = {}) {
  const draco = new DRACOLoader().setDecoderPath(`${decoderBase}draco/gltf/`);
  const ktx2 = new KTX2Loader().setTranscoderPath(`${decoderBase}basis/`).detectSupport(renderer);
  const gltf = new GLTFLoader().setDRACOLoader(draco).setKTX2Loader(ktx2);
  const texture = new THREE.TextureLoader();
  return {
    gltf, ktx2, texture, draco,
    dispose() { draco.dispose(); ktx2.dispose(); },
  };
}

function loadLightmap(loaders, url) {
  const loader = url.endsWith('.ktx2') ? loaders.ktx2 : loaders.texture;
  return loader.loadAsync(url).then((tex) => {
    tex.channel = 1;                        // 用 UV1（glTF TEXCOORD_1 → geometry.attributes.uv1）
    tex.flipY = false;                      // 跟 glTF 貼圖相同的 UV 方向
    tex.colorSpace = THREE.SRGBColorSpace;  // 烘焙時存成 sRGB 編碼
    tex.needsUpdate = true;
    return tex;
  });
}

/**
 * @param {string} id 樓號，例如 'W13'
 * @param {object} o
 * @param {string} o.baseUrl  dist/<樓號>/ 的網址，結尾要有 /
 * @param {object} o.loaders  createLoaders() 的回傳值
 * @param {'day'|'night'} [o.mode]
 * @param {number} [o.lightmapSize] 預設手機 1024、桌機最大的那個尺寸
 */
export async function loadBuilding(id, { baseUrl, loaders, mode = 'day', lightmapSize } = {}) {
  const t0 = performance.now();
  const manifest = await (await fetch(`${baseUrl}${id}.manifest.json`)).json();
  const sizes = Object.keys(Object.values(manifest.lightmaps)[0]?.sizes || {}).map(Number).sort((a, b) => a - b);
  const size = lightmapSize ?? (isMobileTier() ? sizes[0] : sizes[sizes.length - 1]);

  const pickUrl = (m) => {
    const s = manifest.lightmaps[m]?.sizes[size];
    if (!s) return null;
    return baseUrl + (s.ktx2 ? s.ktx2.file : s.webp.file);
  };

  // 先載目前模式；另一個模式等 setMode 時才載（省手機流量）
  const [gltf, colGltf, firstLm] = await Promise.all([
    loaders.gltf.loadAsync(baseUrl + manifest.glb),
    loaders.gltf.loadAsync(baseUrl + manifest.collision),
    pickUrl(mode) ? loadLightmap(loaders, pickUrl(mode)) : null,
  ]);

  const visual = gltf.scene;
  visual.name = `${id}_visual`;
  const materials = new Set();
  visual.traverse((o) => {
    if (!o.isMesh) return;
    if (!o.geometry.attributes.uv1) console.warn(`[WSU] ${o.name} 沒有 uv1，lightmap 不會生效`);
    for (const m of [].concat(o.material)) materials.add(m);
  });

  const lightmaps = { [mode]: firstLm };
  let current = null;
  async function setMode(next) {
    if (!(next in manifest.lightmaps)) throw new Error(`[WSU] ${id} 沒有 ${next} lightmap`);
    if (!lightmaps[next]) lightmaps[next] = await loadLightmap(loaders, pickUrl(next));
    const intensity = manifest.lightmaps[next].intensity * Math.PI;
    for (const m of materials) {
      m.lightMap = lightmaps[next];
      m.lightMapIntensity = intensity;
      if ('emissiveIntensity' in m) {
        m.userData.baseEmissive ??= m.emissiveIntensity;
        m.emissiveIntensity = next === 'night' ? m.userData.baseEmissive : 0; // 窗戶只在夜景發光
      }
      m.needsUpdate = true;
    }
    current = next;
  }
  if (firstLm) await setMode(mode);

  // 碰撞：不加進場景，只用來 raycast
  const colliders = colGltf.scene;
  colliders.name = `${id}_collision`;
  colliders.updateMatrixWorld(true);
  const colliderMeshes = [];
  colliders.traverse((o) => {
    if (o.isMesh && o.userData.collider) {
      o.material = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }); // raycast 兩面都要能打到
      colliderMeshes.push(o);
    }
  });

  const ms = performance.now() - t0;
  const res = performance.getEntriesByType('resource').filter((e) => e.name.startsWith(new URL(baseUrl, location.href).href));
  const stats = {
    id, loadMs: Math.round(ms), lightmapSize: size,
    transferBytes: res.reduce((s, e) => s + (e.transferSize || e.encodedBodySize || 0), 0),
    files: res.length,
  };

  return {
    id, manifest, visual, colliders, colliderMeshes, stats,
    get mode() { return current; },
    setMode,
    dispose() {
      visual.traverse((o) => { if (o.isMesh) o.geometry.dispose(); });
      colliders.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
      for (const m of materials) m.dispose();
      for (const t of Object.values(lightmaps)) t?.dispose();
    },
  };
}

/**
 * 最簡單的走路碰撞：往前射一條線擋牆、往下射一條線貼地。
 * 碰撞網格多的時候建議改用 three-mesh-bvh 加速（手機上差很多）。
 */
export class Walker {
  constructor(colliderMeshes, { radius = 0.35, eyeHeight = 1.6, stepHeight = 0.4 } = {}) {
    this.meshes = colliderMeshes;
    Object.assign(this, { radius, eyeHeight, stepHeight });
    this.ray = new THREE.Raycaster();
  }
  /** 回傳移動後的位置（position 是眼睛位置）。 */
  move(position, delta) {
    const dist = delta.length();
    const next = position.clone();
    if (dist > 0) {
      const dir = delta.clone().normalize();
      const origin = position.clone();
      origin.y -= this.eyeHeight - this.stepHeight - 0.05;   // 從膝蓋高度往前射，矮台階不擋
      this.ray.set(origin, dir);
      this.ray.far = dist + this.radius;
      if (this.ray.intersectObjects(this.meshes, false).length === 0) next.add(delta);
    }
    this.ray.set(new THREE.Vector3(next.x, next.y + 0.5, next.z), new THREE.Vector3(0, -1, 0));
    this.ray.far = this.eyeHeight + 0.5 + this.stepHeight;
    const hit = this.ray.intersectObjects(this.meshes, false)[0];
    if (hit) next.y = hit.point.y + this.eyeHeight;
    return next;
  }
}
