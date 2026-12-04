#!/usr/bin/env bash
# WSU-3D：一棟樓的完整流程（烘焙 → 匯出 → 壓縮）。
#
#   bash pipeline/run.sh W13 /path/to/campus.blend
#   SKIP_BAKE=1 bash pipeline/run.sh W13 campus.blend      # 只改模型、不重烘光影時
#   BAKE_ARGS="--samples 512 --gpu" bash pipeline/run.sh W13 campus.blend
#
# 需要：Blender 5.x（BLENDER 環境變數可指定路徑）、Node.js 20+（tools/ 先 npm install）
# 輸出：<blend 所在資料夾>/build/<樓號>/（中間檔）與 dist/<樓號>/（上線檔）
set -euo pipefail
B=${1:?用法：run.sh <樓號> <campus.blend>}
BLEND=$(cd "$(dirname "${2:?缺少 .blend 路徑}")" && pwd)/$(basename "$2")
HERE=$(cd "$(dirname "$0")" && pwd)
BLENDER=${BLENDER:-blender}
ROOT=$(dirname "$BLEND")

if [ -z "${SKIP_BAKE:-}" ]; then
  "$BLENDER" -b "$BLEND" -P "$HERE/blender/wsu_bake.py" -- --building "$B" ${BAKE_ARGS:-}
fi
"$BLENDER" -b "$BLEND" -P "$HERE/blender/wsu_export.py" -- --building "$B"
bash "$HERE/tools/compress.sh" "$ROOT/build/$B" "$ROOT/dist/$B"
echo "[WSU] 完成。用 web/demo.html?b=$B&base=<dist/$B 的網址> 量載入時間與 fps，再登記到 MC。"
