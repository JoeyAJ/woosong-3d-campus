#!/usr/bin/env bash
# WSU-3D：把 Blender 匯出的 raw GLB 與 lightmap 壓成上線用檔案。
#
# 用法（第一次先在 tools/ 底下 npm ci 或 npm install）：
#   bash pipeline/tools/compress.sh build/W13 dist/W13
#
# 可用環境變數（改了請登記到 MC）：
#   TEX_MAX=1024        GLB 內貼圖最長邊（手機優先，預設 1K）
#   LM_SIZES="1024 2048" 產出的 lightmap 尺寸（1024 = 手機，2048 = 桌機）
#   TEX_FORMAT=auto     auto | webp | ktx2。auto：有安裝 toktx 就用 KTX2，否則 WebP
#   WEBP_QUALITY=80
#
# 輸出 dist/W13/：
#   W13.glb                    visual（Draco + 貼圖壓縮）
#   W13_collision.glb          collision（Draco，無材質）
#   W13_lm_day_1024.webp ...   lightmap（有 toktx 時另有 .ktx2）
#   W13.manifest.json          three.js 載入用 + MC 登記用的數字
set -euo pipefail

IN=${1:?用法：compress.sh build/<樓號> dist/<樓號>}
OUT=${2:?用法：compress.sh build/<樓號> dist/<樓號>}
B=$(basename "$IN")
HERE=$(cd "$(dirname "$0")" && pwd)
GT="$HERE/node_modules/.bin/gltf-transform"
[ -x "$GT" ] || { echo "[WSU] 請先在 $HERE 執行 npm install"; exit 1; }

TEX_MAX=${TEX_MAX:-1024}
LM_SIZES=${LM_SIZES:-"1024 2048"}
TEX_FORMAT=${TEX_FORMAT:-auto}
WEBP_QUALITY=${WEBP_QUALITY:-80}
if [ "$TEX_FORMAT" = auto ]; then
  if command -v toktx >/dev/null; then TEX_FORMAT=ktx2; else TEX_FORMAT=webp; fi
fi
if [ "$TEX_FORMAT" = ktx2 ] && ! command -v toktx >/dev/null; then
  echo "[WSU] TEX_FORMAT=ktx2 需要 KTX-Software 的 toktx（https://github.com/KhronosGroup/KTX-Software/releases）"; exit 1
fi

mkdir -p "$OUT"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
echo "[WSU] $B：TEX_MAX=$TEX_MAX TEX_FORMAT=$TEX_FORMAT LM_SIZES=\"$LM_SIZES\""

# ---- visual ----
# 順序很重要：貼圖先處理、Draco 放最後（Draco 之後再改檔會被解壓、失去壓縮）
# prune 一定要 --keep-attributes true，否則沒被材質用到的 UV1（lightmap）會被刪掉
"$GT" dedup  "$IN/$B.raw.glb" "$TMP/a.glb"
"$GT" prune  "$TMP/a.glb"     "$TMP/b.glb" --keep-attributes true
"$GT" weld   "$TMP/b.glb"     "$TMP/c.glb"
"$GT" resize "$TMP/c.glb"     "$TMP/d.glb" --width "$TEX_MAX" --height "$TEX_MAX"
if [ "$TEX_FORMAT" = ktx2 ]; then
  # 資料類貼圖（normal、AO、金屬粗糙）用 UASTC 避免色塊；顏色類用 ETC1S（最小）
  "$GT" uastc "$TMP/d.glb" "$TMP/d2.glb" --level 2 --zstd 18 \
        --slots "{normalTexture,occlusionTexture,metallicRoughnessTexture}"
  "$GT" etc1s "$TMP/d2.glb" "$TMP/e.glb" --slots "{baseColorTexture,emissiveTexture}"
else
  "$GT" webp  "$TMP/d.glb" "$TMP/e.glb" --quality "$WEBP_QUALITY"
fi
# Draco：position 14 bit（百米級建築約 6 mm 誤差）、texcoord 12 bit（2K lightmap 夠用）
"$GT" draco  "$TMP/e.glb" "$OUT/$B.glb" --method edgebreaker \
      --quantize-position 14 --quantize-normal 10 --quantize-texcoord 12

# ---- collision ----
"$GT" weld  "$IN/${B}_collision.raw.glb" "$TMP/c1.glb"
"$GT" prune "$TMP/c1.glb" "$TMP/c2.glb" --keep-attributes false
"$GT" draco "$TMP/c2.glb" "$OUT/${B}_collision.glb" --method edgebreaker --quantize-position 14

# ---- lightmap + manifest + 驗收數字 ----
node "$HERE/finalize.mjs" "$IN" "$OUT" "$B" "$LM_SIZES" "$TEX_FORMAT"
