"""產生 campus.blend：全校共用的燈光／天空／地面、鄰棟遮擋物，以及指定樓號的精細模型。

用法（Blender 5.x）：
  blender -b -P models/build_campus.py -- models/build/campus.blend W13
  bash pipeline/run.sh W13 models/build/campus.blend

.blend 與貼圖都由這支腳本產生，不進 git（models/build/ 已列在 .gitignore）。
還沒有精細模型的樓只做成 CONTEXT 方塊（樓層數 × 3.5 m），讓烘焙時鄰棟陰影正確。
"""

import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "buildings"))
import wsu_build as WB  # noqa: E402
import generic  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = os.path.abspath(argv[0] if argv else os.path.join(HERE, "build", "campus.blend"))
detailed = argv[1:] or ["W13"]
if detailed == ["WEST"]:                            # 西校區全部：W13 + generic.ORDER
    detailed = ["W13"] + generic.ORDER
CONTEXT_RADIUS = 110.0      # 公尺：這個範圍內的其他樓做成方塊

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
tex_dir = os.path.join(os.path.dirname(out), "textures")

geo = json.load(open(os.path.join(HERE, "data", "west_geo.json"), encoding="utf-8"))
ctx = WB.coll("CONTEXT")
info = {}
centers = []
for bid in detailed:
    root = WB.coll(bid)
    vis, col = WB.coll(f"{bid}_visual", root), WB.coll(f"{bid}_collision", root)
    if os.path.exists(os.path.join(HERE, "buildings", f"{bid}.py")):
        mod = importlib.import_module(bid)          # 有專屬腳本的樓（W13）
    else:
        mod = generic.Module(bid)                   # 其他樓：共用腳本 + SPECS
    info[bid] = mod.build(geo, (vis, col), tex_dir)
    fp = info[bid]["footprint"]
    centers.append((sum(p[0] for p in fp) / len(fp), sum(p[1] for p in fp) / len(fp)))

# ---- 鄰棟（CONTEXT，不匯出）
m_ctx = WB.principled("CTX_building", "#d9d6cf", roughness=0.9)
for b in geo["buildings"]:
    if b["id"] in detailed or not b.get("floors") or (b["id"] == "W3b" and "W3" in detailed):
        continue
    poly = WB.poly_ccw([WB.geo_to_bl(p) for p in b["poly"]])
    c = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    if min(math.dist(c, cc) for cc in centers) > CONTEXT_RADIUS:
        continue
    mb = WB.MeshBuilder()
    h = b["floors"] * WB.FLOOR_H
    mb.walls(poly, 0, h)
    mb.cap(poly, h)
    mb.build(f"CTX_{b['id']}", [m_ctx], ctx)

# ---- 地面
R = CONTEXT_RADIUS + 60
x0, x1 = min(c[0] for c in centers) - R, max(c[0] for c in centers) + R
y0, y1 = min(c[1] for c in centers) - R, max(c[1] for c in centers) + R
g = WB.MeshBuilder()
g.cap([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -0.02)
g.build("CTX_ground", [WB.principled("CTX_ground", "#9a9c92", roughness=1.0)], ctx)

# ---- 燈光與天空（全校共用）
lday, lnight = WB.coll("LIGHT_day"), WB.coll("LIGHT_night")
sun = bpy.data.lights.new("SUN_day", "SUN")
sun.energy = 4.0
sun.angle = math.radians(1.0)
so = bpy.data.objects.new("SUN_day", sun)
az, el = math.radians(135), math.radians(50)      # 上午 10 點左右：東南方、仰角 50°
to_sun = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
so.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
lday.objects.link(so)

for bid in detailed:
    fp = info[bid]["footprint"]
    for i, (a, b) in enumerate(zip(fp, fp[1:] + fp[:1])):
        L = math.dist(a, b)
        if L < 12:
            continue
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (u[1], -u[0])
        for k in range(max(1, int(L // 18))):
            t = (k + 0.5) / max(1, int(L // 18))
            p = (a[0] + (b[0] - a[0]) * t + n[0] * 6, a[1] + (b[1] - a[1]) * t + n[1] * 6, 4.5)
            lamp = bpy.data.lights.new(f"LAMP_{bid}_{i}_{k}", "POINT")
            lamp.energy = 1500
            lamp.color = (1.0, 0.82, 0.58)
            lamp.shadow_soft_size = 0.3
            lo = bpy.data.objects.new(f"LAMP_{bid}_{i}_{k}", lamp)
            lo.location = p
            lnight.objects.link(lo)


def world(name, color, strength):
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = WB.lin(WB.hex_rgb(color))
    bg.inputs["Strength"].default_value = strength
    w.use_fake_user = True
    return w


scene.world = world("WORLD_day", "#bcd3f0", 1.0)
world("WORLD_night", "#1a2340", 0.35)

os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)
print(f"[WSU] campus.blend 已存：{out}（精細模型：{', '.join(detailed)}）")
