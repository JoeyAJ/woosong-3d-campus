# WSU-3D 單棟樓升級 Checklist

每棟樓每次升級都照這一頁做，做完把最下面的 MC 登記欄位填好貼到 MC。
指令與腳本說明見 [README.md](README.md)。

## A. 建模前（Blender 場景規範）

- [ ] 單位：Metric、Unit Scale = 1.0（1 Blender unit = 1 公尺）
- [ ] 原點：世界原點 = 校區基準點，樓放在校區實際座標上，**匯出時不要搬到原點**
- [ ] Collection 結構：`W13` 底下有 `W13_visual` 和 `W13_collision`
- [ ] visual 物件命名 `W13_<部位>`（例：`W13_roof`、`W13_logo`），不可留 `.001`
- [ ] collision 物件命名 `W13_col_<部位>`（例：`W13_col_walls`），**不上材質**，盡量用方塊拼，三角面 < 5,000
- [ ] 材質一律 Principled BSDF；發光（窗戶、招牌）只用 Emission，日景會自動關掉
- [ ] UV：第 1 組 `UV0`（貼圖用）、第 2 組 `UV1`（lightmap 用，不重疊、在 0–1 內、島之間留間距）
- [ ] 看不到的面（貼地的底面、被擋住的面）先刪掉，省 lightmap 空間
- [ ] 燈光放 `LIGHT_day` / `LIGHT_night`，天空用 `WORLD_day` / `WORLD_night`（全校共用）
- [ ] visual 三角面手機建議 < 150,000

## B. 執行流程

- [ ] `bash pipeline/run.sh W13 campus.blend`（烘焙 → 匯出 → 壓縮，一行）
- [ ] 腳本開頭的場景檢查沒有 `[錯誤]`；`[警告]` 有看過並決定要不要修
- [ ] 正式烘焙：`--samples 256` 以上、`--size 2048`；只改模型沒改光影時可用 `SKIP_BAKE=1`
- [ ] 壓縮結果全部 ✓（腳本會自動檢查檔案大小、UV1、Draco）
- [ ] `dist/W13/` 上傳到官網「互動實踐」的靜態檔位置

## C. 驗收標準

| # | 項目 | 標準 | 怎麼量 |
|---|------|------|--------|
| 1 | 可重現 | 同一份 .blend 重跑，`dist/` 每個檔案 sha1 都一樣，不需手動修補 | 跑兩次後 `sha1sum dist/W13/*` 比對 |
| 2 | GLB 大小 | `W13.glb` 壓縮後 < 2 MB | `compress.sh` 輸出 |
| 3 | 貼圖總量 | 手機版（GLB 內貼圖 + 1K 日夜 lightmap）< 4 MB | `compress.sh` 輸出 |
| 4 | 首次載入 | 中階手機、4G、清快取 < 3 秒（3 次取中位數） | `web/demo.html` 左上「首次載入」 |
| 5 | 幀率 | 中階手機維持 ≥ 30 fps（繞樓轉一圈看最低值） | `web/demo.html` 左上 fps |
| 6 | 碰撞 | 沿外牆走一圈不穿牆；門口、台階不會被看不見的面卡住 | 第一人稱走一圈 |
| 7 | 烘焙品質 | 日景、夜景都沒有明顯接縫、漏光、黑斑 | `web/demo.html` 切換日夜目視 |
| 8 | 登記 | MC 已登記版本、檔案大小、載入時間 | 見下方 |

數字是建議值，要調整就改 `tools/finalize.mjs` 的 `BUDGET` 和這張表，並登記到 MC。

## D. MC 登記欄位範本

```
【WSU-3D 升級登記】
樓號：W13
版本：v1.1-W13-01            （格式 v<大版>-<樓號>-<流水號>）
日期：2026-12-__
負責人：
變更內容：（例：重做屋頂 logo、重烘夜景）
來源檔：campus.blend（sha1 前 8 碼：________）
工具版本：Blender 5.3 / gltf-transform 4.5.1 / three r187
烘焙參數：size 2048 / samples ___ / ao-strength 0.5
貼圖格式：WebP 或 KTX2（TEX_MAX=1024）

檔案大小（compress.sh 輸出）：
  W13.glb：____ KB（貼圖 ____ KB，三角面 ____）
  W13_collision.glb：____ KB（三角面 ____）
  lightmap 1K 日／夜：____ KB／____ KB
  手機貼圖總量：____ KB　手機首次下載合計：____ KB

量測（web/demo.html，3 次取中位數）：
  手機型號／網路：________／4G
  首次載入：____ ms　fps：____（最低 ____）
  桌機首次載入：____ ms

驗收：1 □ 2 □ 3 □ 4 □ 5 □ 6 □ 7 □
備註：
```
