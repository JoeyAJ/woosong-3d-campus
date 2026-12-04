# models/ — 3D 校園的 Blender 原始檔（以程式產生）

v1 的建築都是 `index.html` 裡即時用程式產生的，沒有 .blend。v1.1 起，要升級的樓改成用 Blender 建模，再用 `pipeline/` 的固定流程匯出成 GLB。
這裡的「原始檔」是 Python 腳本，不是 .blend：同一份腳本在任何電腦上建出來的模型都一樣，所以 git 只放腳本，不需要 Git LFS。

```
models/
├─ build_campus.py        產生 campus.blend：共用燈光／天空／地面、鄰棟遮擋方塊、指定的精細樓
├─ wsu_build.py           共用工具：材質、程式產生貼圖、牆面擠出、方塊、lightmap UV
├─ extract_geo.py         從 index.html 取出 OSM 輪廓與樓層數 → data/west_geo.json
├─ data/west_geo.json     建築輪廓（© OpenStreetMap contributors, ODbL）
├─ buildings/W13.py       W13 우송타워（依據與不確定處寫在檔案開頭）
└─ build/                 產生的 .blend、貼圖、build/、dist/（不進 git）
```

## 跑一棟樓

```bash
cd pipeline/tools && npm ci && cd ../..
blender -b -P models/build_campus.py -- models/build/campus.blend W13
bash pipeline/run.sh W13 models/build/campus.blend            # 正式：BAKE_ARGS="--samples 256 --size 2048"（預設）
cp models/build/dist/W13/* assets/3d/W13/                      # 上線檔放 assets/3d/<樓號>/，GitHub Pages 直接提供
```

量測：開 `pipeline/web/demo.html?b=W13&base=../../assets/3d/W13/`（在 GitHub Pages 上就是
`https://joeyaj.github.io/woosong-3d-campus/pipeline/web/demo.html?b=W13&base=../../assets/3d/W13/`），手機看左上角的數字。
雲端自動截圖與 4G 模擬：`node pipeline/test/shoot.mjs <demo 網址> <輸出資料夾> 4g`。

## 新增一棟樓

1. 複製 `buildings/W13.py` 成 `buildings/<樓號>.py`，改 `ID`、樓層、照片依據。
2. `build_campus.py -- campus.blend W13 <樓號>`：已做好的樓一起建，烘焙時互相遮擋才正確。
3. 照 `pipeline/CHECKLIST.md` 跑流程、驗收、登記 MC。

## 還沒接到網站

`index.html` 目前仍用 v1 的程式模型。`assets/3d/` 的 GLB 要等第三步（全部樓換標準）再一起接進去，
接的時候要注意：v1 是 three r0.170、場景比例 `S=0.3`、有地形高度 `lift()`；流程輸出是 three r187、1 單位 = 1 公尺、地面在 0。
