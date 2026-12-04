"""產生一個符合命名規範的合成測試場景（樓號 T00），用來驗證流程本身。

不是任何真實建築；W13 試跑是第二步。
用法：blender -b -P pipeline/test/make_test_scene.py -- /path/to/T00_test.blend
"""

import math
import os
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "T00_test.blend"
out = os.path.abspath(out)
os.makedirs(os.path.dirname(out), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


root = coll("T00")
vis = coll("T00_visual", root)
col = coll("T00_collision", root)
ctx = coll("CONTEXT")          # 地面：其他物件，不屬於 T00
lday = coll("LIGHT_day")
lnight = coll("LIGHT_night")

# 底色貼圖（PNG，2048px，用來測 resize）
tex_path = os.path.join(os.path.dirname(out), "T00_facade.png")
img = bpy.data.images.new("T00_facade", 2048, 2048)
import numpy as np  # noqa: E402
yy, xx = np.mgrid[0:2048, 0:2048]
chk = (((xx // 128) + (yy // 128)) % 2).astype(np.float32)
px = np.stack([0.55 + 0.25 * chk, 0.5 + 0.2 * chk, 0.45 + 0.1 * chk, np.ones_like(chk)], -1)
img.pixels.foreach_set(px.ravel())
img.filepath_raw = tex_path
img.file_format = "PNG"
img.save()


def principled(name, color=(0.8, 0.8, 0.8, 1), image=None, emission=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image)
        uv = m.node_tree.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UV0"
        m.node_tree.links.new(uv.outputs["UV"], t.inputs["Vector"])
        m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if emission:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = 5.0
    return m


def box(name, loc, size, mat, target):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = [s / 2 for s in size]
    bpy.ops.object.transform_apply(scale=True)
    o.data.uv_layers[0].name = "UV0"
    if mat:
        o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    target.objects.link(o)
    return o


facade = principled("T00_facade", image=tex_path)
roof = principled("T00_roof", (0.3, 0.32, 0.35, 1))
window = principled("T00_window", (0.1, 0.12, 0.15, 1), emission=(1.0, 0.85, 0.6, 1))
ground = principled("CTX_ground", (0.4, 0.4, 0.38, 1))

vis_objs = [
    box("T00_body", (0, 0, 6), (30, 14, 12), facade, vis),
    box("T00_roof", (0, 0, 12.25), (31, 15, 0.5), roof, vis),
    box("T00_windows", (0, -7.05, 6), (24, 0.1, 6), window, vis),
]
g = box("CTX_ground", (0, 0, -0.05), (120, 120, 0.1), ground, ctx)

# 碰撞網格：簡化外殼，無材質
box("T00_col_body", (0, 0, 6), (30, 14, 12), None, col)

# 測試用：先用 Lightmap Pack 產生 UV1 並存進 .blend（正式模型請手動展）
for o in vis_objs:
    o.data.uv_layers.new(name="UV1")
    o.data.uv_layers.active = o.data.uv_layers["UV1"]
bpy.ops.object.select_all(action="DESELECT")
for o in vis_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = vis_objs[0]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=True,
                         PREF_MARGIN_DIV=0.3)
bpy.ops.object.mode_set(mode="OBJECT")
for o in vis_objs:
    o.data.uv_layers.active = o.data.uv_layers["UV0"]

# 燈光
sun = bpy.data.lights.new("SUN_day", "SUN")
sun.energy = 4.0
so = bpy.data.objects.new("SUN_day", sun)
so.rotation_euler = (math.radians(50), 0, math.radians(35))
lday.objects.link(so)
for i, x in enumerate((-12, 0, 12)):
    pl = bpy.data.lights.new(f"LAMP_night_{i}", "POINT")
    pl.energy = 800
    pl.color = (1.0, 0.8, 0.55)
    po = bpy.data.objects.new(f"LAMP_night_{i}", pl)
    po.location = (x, -12, 4)
    lnight.objects.link(po)


def world(name, color, strength):
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    return w


scene.world = world("WORLD_day", (0.55, 0.7, 1.0, 1), 1.0)
world("WORLD_night", (0.02, 0.03, 0.08, 1), 0.3).use_fake_user = True

bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"[WSU] 測試場景已存：{out}")
