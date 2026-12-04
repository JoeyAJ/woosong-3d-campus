"""WSU-3D Blender 共用工具：命名規範、場景檢查、參數解析。

由 wsu_bake.py / wsu_export.py 匯入，不需要單獨執行。
測試環境：Blender 5.3（bpy 5.3.0）。4.2 LTS 以上應可用，但以 5.x 為準。

命名規範（每棟樓 B，例如 W13）：
  Collection  B                 ← 這棟樓的根 collection
    ├─ B_visual                 ← 會渲染的模型；物件名 B_<部位>，例如 W13_roof、W13_logo
    └─ B_collision              ← 碰撞用低模；物件名 B_col_<部位>，例如 W13_col_walls
  Collection  LIGHT_day / LIGHT_night   ← 烘焙用燈光（全校共用）
  World       WORLD_day / WORLD_night   ← 烘焙用天空（全校共用）
  UV map      第 1 組 UV0（貼圖用）、第 2 組 UV1（lightmap 用，不可重疊、在 0–1 內）
"""

import argparse
import sys

import bpy

UV_TEX = "UV0"
UV_LM = "UV1"
LIGHT_COLL = "LIGHT_{mode}"
WORLD_NAME = "WORLD_{mode}"
MODES = ("day", "night")

# 建議上限（超過只警告，不中斷）
MAX_VISUAL_TRIS = 150_000
MAX_COLLISION_TRIS = 5_000


def parse_args(build_parser):
    """解析 `blender -b x.blend -P script.py -- <args>` 中 `--` 之後的參數。"""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--building", required=True, help="樓號，例如 W13")
    p.add_argument("--out", default=None, help="輸出資料夾，預設 build/<樓號>")
    build_parser(p)
    a = p.parse_args(argv)
    if a.out is None:
        a.out = bpy.path.abspath(f"//build/{a.building}")
    return a


def building_collections(b):
    vis = bpy.data.collections.get(f"{b}_visual")
    col = bpy.data.collections.get(f"{b}_collision")
    return vis, col


def mesh_objects(coll):
    return [o for o in coll.all_objects if o.type == "MESH"] if coll else []


def tri_count(obj, depsgraph):
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    ev.to_mesh_clear()
    return n


def _uses_principled(mat):
    if not mat or not mat.use_nodes:
        return False
    return any(n.type == "BSDF_PRINCIPLED" for n in mat.node_tree.nodes)


def validate(b, need_lightmap_uv=True, modes=()):
    """回傳 (errors, warnings, stats)。errors 不為空時流程應中止。"""
    errors, warns = [], []
    scene = bpy.context.scene
    us = scene.unit_settings
    if us.system != "METRIC" or abs(us.scale_length - 1.0) > 1e-6:
        errors.append(f"單位必須是公尺：unit system={us.system}, scale_length={us.scale_length}")

    vis, col = building_collections(b)
    if vis is None:
        errors.append(f"找不到 collection「{b}_visual」")
    if col is None:
        errors.append(f"找不到 collection「{b}_collision」")

    dg = bpy.context.evaluated_depsgraph_get()
    stats = {"visual_objects": 0, "visual_tris": 0, "collision_objects": 0, "collision_tris": 0}

    for o in mesh_objects(vis):
        stats["visual_objects"] += 1
        stats["visual_tris"] += tri_count(o, dg)
        if not o.name.startswith(f"{b}_") or o.name.startswith(f"{b}_col_"):
            errors.append(f"{o.name}：visual 物件要命名為 {b}_<部位>")
        if "." in o.name:
            warns.append(f"{o.name}：名稱含「.」（像是複製後的 .001），請改成有意義的名字")
        uvs = o.data.uv_layers
        if len(uvs) < 1 or uvs[0].name != UV_TEX:
            errors.append(f"{o.name}：第 1 組 UV 要命名為 {UV_TEX}")
        if need_lightmap_uv:
            if len(uvs) < 2 or uvs[1].name != UV_LM:
                errors.append(f"{o.name}：第 2 組 UV 要命名為 {UV_LM}（lightmap 用）")
            else:
                import numpy as np
                co = np.empty(len(uvs[1].data) * 2, dtype=np.float32)
                uvs[1].data.foreach_get("uv", co)
                if co.size and (co.min() < -1e-4 or co.max() > 1 + 1e-4):
                    errors.append(f"{o.name}：{UV_LM} 超出 0–1 範圍")
        if not o.material_slots or any(s.material is None for s in o.material_slots):
            errors.append(f"{o.name}：有空的材質欄位")
        for s in o.material_slots:
            if s.material and not _uses_principled(s.material):
                warns.append(f"{o.name}：材質 {s.material.name} 沒有 Principled BSDF，glTF 可能匯出不正確")
        if any(abs(v) < 1e-6 for v in o.scale) or any(v < 0 for v in o.scale):
            errors.append(f"{o.name}：scale 為 0 或負值，請 Apply Scale")

    for o in mesh_objects(col):
        stats["collision_objects"] += 1
        stats["collision_tris"] += tri_count(o, dg)
        if not o.name.startswith(f"{b}_col_"):
            errors.append(f"{o.name}：collision 物件要命名為 {b}_col_<部位>")
        if any(s.material for s in o.material_slots):
            errors.append(f"{o.name}：collision 物件不可以有材質")
        if any(v < 0 for v in o.scale):
            errors.append(f"{o.name}：負的 scale 會讓碰撞法線反向，請 Apply Scale")

    if vis is not None and stats["visual_objects"] == 0:
        errors.append(f"{b}_visual 裡沒有 mesh")
    if col is not None and stats["collision_objects"] == 0:
        errors.append(f"{b}_collision 裡沒有 mesh（每棟樓都要有碰撞網格）")
    if stats["visual_tris"] > MAX_VISUAL_TRIS:
        warns.append(f"visual 三角面 {stats['visual_tris']:,} 超過建議上限 {MAX_VISUAL_TRIS:,}（手機優先）")
    if stats["collision_tris"] > MAX_COLLISION_TRIS:
        warns.append(f"collision 三角面 {stats['collision_tris']:,} 超過建議上限 {MAX_COLLISION_TRIS:,}")

    for m in modes:
        if bpy.data.collections.get(LIGHT_COLL.format(mode=m)) is None:
            errors.append(f"找不到燈光 collection「{LIGHT_COLL.format(mode=m)}」")
        if bpy.data.worlds.get(WORLD_NAME.format(mode=m)) is None:
            errors.append(f"找不到 world「{WORLD_NAME.format(mode=m)}」")

    return errors, warns, stats


def report_or_die(errors, warns):
    for w in warns:
        print(f"[WSU][警告] {w}")
    for e in errors:
        print(f"[WSU][錯誤] {e}")
    if errors:
        print(f"[WSU] 檢查未通過：{len(errors)} 個錯誤，已中止。")
        sys.exit(1)
    print("[WSU] 場景檢查通過。")


def select_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
