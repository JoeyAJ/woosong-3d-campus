# WSU-3D Blender → three.js 固定流程

又松大學西校區 3D 校園 v1.1 的第一步：每棟樓都用同一套腳本，從 .blend 產出上線用的 GLB、碰撞網格和日夜 lightmap。
每棟樓要做的事列在 [CHECKLIST.md](CHECKLIST.md)，包括驗收標準和 MC 登記範本。

## 檔案

```
pipeline/
├─ run.sh                     一行跑完：烘焙 → 匯出 → 壓縮
├─ CHECKLIST.md               單棟 checklist + 驗收標準 + MC 登記範本
├─ blender/
│  ├─ wsu_common.py           命名規範與場景檢查（被其他腳本匯入）
│  ├─ wsu_bake.py             AO + 日景／夜景 Lightmap 烘到 UV1
│  └─ wsu_export.py           visual GLB + collision GLB 的固定匯出 preset
├─ tools/
│  ├─ package.json            gltf-transform 4.5.1、sharp 0.35.6（版本鎖死）
│  ├─ compress.sh             dedup → prune → weld → resize → WebP/KTX2 → Draco
│  └─ finalize.mjs            lightmap 縮圖壓縮、manifest、檔案大小驗收
├─ web/
│  ├─ wsu-loader.js           three.js 載入模組（GLTFLoader + DRACOLoader + KTX2Loader + lightMap + 碰撞）
│  └─ demo.html               載入測試頁，顯示載入時間、下載量、fps
└─ test/
   └─ make_test_scene.py      合成測試場景 T00（驗證流程用，不是真實建築）
```

## 需要的工具

- Blender 5.x（在 5.3 測過）。指令列找不到 `blender` 時設 `BLENDER=/Applications/Blender.app/Contents/MacOS/Blender`
- Node.js 20 以上，第一次在 `pipeline/tools/` 執行 `npm install`
- 選用：KTX-Software 的 `toktx`。有裝就自動輸出 KTX2（手機 GPU 記憶體省很多），沒裝就用 WebP

## 流程

```bash
bash pipeline/run.sh W13 /path/to/campus.blend
```

輸出在 .blend 旁邊：`build/W13/` 是中間檔，`dist/W13/` 是上線檔。

| 步驟 | 腳本 | 做什麼 |
|------|------|--------|
| 1 場景檢查 | `wsu_common.validate` | 單位、命名、UV0/UV1、碰撞無材質、燈光與 World 是否齊全。有錯誤就停 |
| 2 烘焙 | `wsu_bake.py` | Cycles 烘 AO，再分別用 `LIGHT_day`+`WORLD_day`、`LIGHT_night`+`WORLD_night` 烘 Diffuse（Direct+Indirect，不含底色）。AO 以 50% 乘進 lightmap，正規化到 0–1 存成 sRGB PNG，倍率寫進 `W13.lightmaps.json`。日景時暫時關掉 Emission。鄰棟可見，所以鄰棟的陰影也會烘進來 |
| 3 匯出 | `wsu_export.py` | 套用 modifiers、Y-up、extras→userData、不帶燈光與相機。visual 帶 UV0+UV1；collision 只帶 position，物件加上 `collider: true` |
| 4 壓縮 | `compress.sh` | 貼圖縮到 1K → WebP（或 KTX2）→ 最後 Draco。lightmap 另外輸出 1K（手機）與 2K（桌機） |
| 5 驗收 | `finalize.mjs` | 檢查 GLB < 2 MB、手機貼圖 < 4 MB、UV1 存在、Draco 有套用，寫出 `W13.manifest.json` |

## three.js 端

```js
import { createLoaders, loadBuilding, Walker } from './wsu-loader.js';

const loaders = createLoaders(renderer);                 // 整個 app 建一次
const w13 = await loadBuilding('W13', { baseUrl: '/campus/dist/W13/', loaders, mode: 'day' });
scene.add(w13.visual);                                   // collision 不加進場景
await w13.setMode('night');                              // 換夜景 lightmap、開窗戶發光
const walker = new Walker(w13.colliderMeshes);           // 簡易走路碰撞
console.log(w13.stats);                                  // { loadMs, transferBytes, ... } → MC
```

- lightmap 用 `texture.channel = 1`（UV1）、`flipY = false`、`SRGBColorSpace`，`lightMapIntensity = manifest 的 intensity × π`
- 手機自動用 1K lightmap，桌機用 2K。另一個模式的 lightmap 等切換時才下載
- 光影都烘在 lightmap 裡，**場景不要再放照到建築的即時燈光**，否則亮度會加倍
- Draco／Basis decoder 預設從 jsDelivr 抓 three 0.187.0 的版本，正式上線請放到自己的伺服器：`createLoaders(renderer, { decoderBase: '/libs/' })`
- 碰撞網格變多時，建議改用 `three-mesh-bvh` 加速 raycast

## 幾個容易踩的坑（已經寫進腳本）

- `gltf-transform prune` 預設會刪掉沒被材質用到的 UV，lightmap 的 UV1 會不見。要加 `--keep-attributes true`
- Draco 要放最後一步，之後再改檔會被解壓並失去壓縮
- `resize` 只能處理 PNG/JPEG，所以 Blender 匯出時不先轉 WebP
- Blender 存 float 圖成 PNG 時會自動轉成 sRGB 16-bit，所以 three.js 端要設 `SRGBColorSpace`
- Blender 的 Lightmap Pack（`--auto-uv1` 也是用它）每次排出來的 UV1 都不一樣：用腳本重建 .blend 後 lightmap 就對不上。程式建模的樓請用 `models/wsu_build.py` 的 `lightmap_uv()`（固定排法），手動建模的樓則是把 UV1 存在 .blend 裡（2026-12-04 W13 試跑時發現）

## 用合成場景驗證過的結果（2026-12-04）

在雲端環境用 bpy 5.3.0、gltf-transform 4.5.1、three r187 跑合成測試樓 T00（3 個 visual mesh、1 個碰撞方塊、2K 貼圖），這不是 W13 試跑：

- 場景檢查、烘焙（日／夜）、匯出、壓縮全部通過
- **可重現**：烘焙與壓縮各跑兩次，所有輸出檔 sha1 完全相同
- 壓縮後 visual GLB 10.9 KB、collision 0.8 KB，三角面與 UV1 都保留，`KHR_draco_mesh_compression` 有套用
- Chromium（手機尺寸 390×760）載入 demo.html：日夜切換正常、`uv1` 存在、lightMap channel = 1、碰撞 raycast 能擋牆
- 沒測到：KTX2 路徑（環境沒有 `toktx`），以及真實手機 4G 的載入時間與 fps（第二步用 W13 量）

自己重跑測試：

```bash
blender -b -P pipeline/test/make_test_scene.py -- /tmp/wsu/T00_test.blend
bash pipeline/run.sh T00 /tmp/wsu/T00_test.blend
```
