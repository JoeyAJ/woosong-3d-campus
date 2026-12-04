"""WSU-3D：匯出一棟樓的 visual GLB 與 collision GLB（固定 preset）。

用法：
  blender -b campus.blend -P pipeline/blender/wsu_export.py -- --building W13
  （輸出到 .blend 旁的 build/W13/：W13.raw.glb、W13_collision.raw.glb、W13.export.json）

這一步「不壓縮」：Draco、貼圖縮圖與 WebP/KTX2 都交給 tools/compress.sh，
讓壓縮參數只存在一個地方，重跑結果一致。
"""

import hashlib
import json
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wsu_common as W  # noqa: E402

# ---- 固定 preset：改這裡等於改全校標準，請一併登記到 MC ----
COMMON = dict(
    export_format="GLB",
    use_selection=True,
    export_apply=True,          # 套用 modifiers
    export_yup=True,            # Blender Z-up → glTF Y-up
    export_extras=True,         # custom properties → three.js userData
    export_cameras=False,
    export_lights=False,        # 燈光已烘焙，不帶即時燈
    export_animations=False,
    export_draco_mesh_compression_enable=False,  # 統一由 gltf-transform 壓
)
VISUAL = dict(
    COMMON,
    export_materials="EXPORT",
    export_image_format="AUTO",  # 保留 PNG/JPEG，後面 resize 才能處理
    export_texcoords=True,       # UV0 + UV1 都會匯出（TEXCOORD_0 / TEXCOORD_1）
    export_normals=True,
    export_tangents=False,
)
COLLISION = dict(
    COMMON,
    export_materials="NONE",
    export_texcoords=False,
    export_normals=False,
)


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    a = W.parse_args(lambda p: None)
    b = a.building
    errors, warns, stats = W.validate(b)
    W.report_or_die(errors, warns)

    os.makedirs(a.out, exist_ok=True)
    vis, col = W.building_collections(b)
    vis_objs, col_objs = W.mesh_objects(vis), W.mesh_objects(col)

    # 碰撞物件加上 collider 標記 → three.js 端 userData.collider === true
    for o in col_objs:
        o["collider"] = True
    for o in vis_objs:
        o["building"] = b
    # mesh 資料名稱跟物件同名，three.js 除錯時比較好認（共用 mesh 的不改）
    for o in vis_objs + col_objs:
        if o.data.users == 1:
            o.data.name = o.name

    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    out_vis = os.path.join(a.out, f"{b}.raw.glb")
    out_col = os.path.join(a.out, f"{b}_collision.raw.glb")

    W.select_only(vis_objs)
    bpy.ops.export_scene.gltf(filepath=out_vis, **VISUAL)
    W.select_only(col_objs)
    bpy.ops.export_scene.gltf(filepath=out_col, **COLLISION)

    info = {
        "building": b,
        "blend_file": os.path.basename(bpy.data.filepath),
        "blender": bpy.app.version_string,
        "stats": stats,
        "outputs": {
            os.path.basename(p): {"bytes": os.path.getsize(p), "sha1": sha1(p)}
            for p in (out_vis, out_col)
        },
    }
    with open(os.path.join(a.out, f"{b}.export.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print(f"[WSU] 匯出完成：{out_vis}、{out_col}")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
