"""WSU-3D 建模共用工具（bpy）：collection、材質、程式產生貼圖、多邊形擠出、方塊。

被 build_campus.py 與 buildings/<樓號>.py 匯入。所有東西都由程式產生、固定亂數種子，
同一份程式碼在任何電腦上建出來的 .blend 內容都一樣，所以 .blend 不進 git。
"""

import math
import os

import bpy
import numpy as np

FLOOR_H = 3.5          # 一層樓高（公尺），與 v1 的 FH=1.05 × (1/S=0.3) 相同


def geo_to_bl(p):
    """v1 校區座標 (x 東, z 南) → Blender (X 東, Y 北)。"""
    return (p[0], -p[1])


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


# ---------------------------------------------------------------- 貼圖
def save_image(name, rgba, tex_dir, colorspace="sRGB"):
    """rgba：H×W×4 float（0–1，第 0 列是圖片最上面）。存成 PNG 並回傳 bpy image。"""
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).astype(np.float32).ravel())
    os.makedirs(tex_dir, exist_ok=True)
    img.filepath_raw = os.path.join(tex_dir, f"{name}.png")
    img.file_format = "PNG"
    img.save()
    return img


def hex_rgb(h):
    h = h.lstrip("#")
    srgb = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)
    return srgb


def lin(c):
    """sRGB → linear（Principled BSDF 的顏色欄位是 linear）。"""
    c = np.asarray(c, dtype=np.float32)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


# ---------------------------------------------------------------- 材質
def principled(name, color="#cccccc", image=None, emission_image=None, roughness=0.8,
               metallic=0.0, emission_color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lin(hex_rgb(color))
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    uv = None
    if image or emission_image:
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UV0"
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image
        nt.links.new(uv.outputs["UV"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if emission_image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = emission_image
        nt.links.new(uv.outputs["UV"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    elif emission_color:
        bsdf.inputs["Emission Color"].default_value = lin(hex_rgb(emission_color))
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return m


# ---------------------------------------------------------------- mesh
class MeshBuilder:
    """收集頂點、面、每個 loop 的 UV0 與材質編號，最後一次建成 mesh 物件。"""

    def __init__(self):
        self.verts, self.faces, self.uvs, self.mats = [], [], [], []

    def quad(self, pts, uvs, mat=0):
        i = len(self.verts)
        self.verts += [tuple(p) for p in pts]
        self.faces.append(tuple(range(i, i + len(pts))))
        self.uvs.append([tuple(u) for u in uvs])
        self.mats.append(mat)

    def walls(self, poly, z0, z1, tile=7.0, mat=0, u0=0.0, outward=True):
        """沿多邊形 poly（Blender XY，逆時針）擠出牆面。UV0：u = 周長距離 / tile，v = 高度 / tile。"""
        u = u0
        n = len(poly)
        for k in range(n):
            a, b = poly[k], poly[(k + 1) % n]
            L = math.dist(a, b)
            if L < 1e-4:
                continue
            pts = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
            uv = [(u, z0 / tile), (u + L / tile, z0 / tile), (u + L / tile, z1 / tile), (u, z1 / tile)]
            if not outward:
                pts, uv = pts[::-1], uv[::-1]
            self.quad(pts, uv, mat)
            u += L / tile
        return u

    def cap(self, poly, z, tile=7.0, mat=0, up=True):
        pts = [(p[0], p[1], z) for p in poly]
        uv = [(p[0] / tile, p[1] / tile) for p in poly]
        if not up:
            pts, uv = pts[::-1], uv[::-1]
        self.quad(pts, uv, mat)

    def box(self, center, size, rot, face_uv, mats, skip=()):
        """有方向的方塊。face_uv/mats：dict，鍵為 +x -x +y -y +z -z（方塊自身座標）。
        face_uv[k] = (u0, v0, u1, v1) 貼圖區域；缺的面用 0–1。"""
        cx, cy, cz = center
        sx, sy, sz = (s / 2 for s in size)
        c, s = math.cos(rot), math.sin(rot)

        def P(x, y, z):
            return (cx + x * c - y * s, cy + x * s + y * c, cz + z)

        F = {  # 每個面四個角（從外面看逆時針，左下開始）
            "+x": [(sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)],
            "-x": [(-sx, sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz)],
            "+y": [(sx, sy, -sz), (-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz)],
            "-y": [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz)],
            "+z": [(-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)],
            "-z": [(-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz), (-sx, -sy, -sz)],
        }
        for k, corners in F.items():
            if k in skip:
                continue
            u0, v0, u1, v1 = face_uv.get(k, (0, 0, 1, 1))
            self.quad([P(*q) for q in corners], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mats.get(k, 0))

    def build(self, name, materials, target, collision=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        me.validate(clean_customdata=False)
        if not collision:
            uv = me.uv_layers.new(name="UV0")
            flat = [c for face in self.uvs for c in face]
            uv.data.foreach_set("uv", np.array(flat, dtype=np.float32).ravel())
            for m in materials:
                me.materials.append(m)
            me.polygons.foreach_set("material_index", self.mats)
        me.update()
        o = bpy.data.objects.new(name, me)
        target.objects.link(o)
        return o


def poly_ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def inset(poly, d):
    """把逆時針多邊形往內縮 d 公尺（簡單 miter，適用於凸角與一般凹角）。"""
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1 = np.subtract(p1, p0); e1 /= np.linalg.norm(e1)
        e2 = np.subtract(p2, p1); e2 /= np.linalg.norm(e2)
        n1 = np.array([-e1[1], e1[0]]); n2 = np.array([-e2[1], e2[0]])   # 左側 = 內側
        m = n1 + n2
        m /= np.linalg.norm(m)
        k = d / max(0.3, float(np.dot(m, n1)))
        out.append(tuple(np.add(p1, m * k)))
    return out


def lightmap_uv(objs, pad=0.012):
    """產生 UV1（lightmap，所有物件共用一張圖）。

    不用 Blender 的 Lightmap Pack：它每次結果不一樣，重建 .blend 後 lightmap 就對不上（驗收 C-1 不過）。
    這裡每個面各自一個島，依公尺大小等比例、用固定順序的 shelf packing 排進 0–1，同一份腳本結果永遠相同。
    pad：島與島、島與邊界的間距（佔整張圖的比例；2048 px 時 0.012 ≈ 25 px，夠烘焙 margin 16 px 用）。
    """
    islands = []                                   # (h, w, 物件序, 面序, 2D 座標)
    for oi, o in enumerate(objs):
        me = o.data
        for poly in me.polygons:
            co = [np.array(me.vertices[v].co, dtype=np.float64) for v in poly.vertices]
            nrm = np.array(poly.normal, dtype=np.float64)
            e1 = co[1] - co[0]
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(nrm, e1)
            pts = np.array([[np.dot(c - co[0], e1), np.dot(c - co[0], e2)] for c in co])
            pts -= pts.min(0)
            w, h = pts.max(0)
            islands.append((round(h, 6), round(w, 6), oi, poly.index, pts))
    islands.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))

    def pack(S):
        p = pad * S
        x = y = p
        row_h = 0.0
        place = []
        for h, w, *_ in islands:
            if x + w + p > S and x > p:
                x, y = p, y + row_h + p
                row_h = 0.0
            place.append((x, y))
            x += w + p
            row_h = max(row_h, h)
        return place, y + row_h + p

    area = sum(h * w for h, w, *_ in islands)
    lo, hi = max(max(w for _, w, *_ in islands), math.sqrt(area)), math.sqrt(area) * 4 + 1
    for _ in range(60):                            # 找最小的正方形邊長 S
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if pack(mid)[1] <= mid else (mid, hi)
    S = hi
    place, _ = pack(S)
    for o in objs:
        if "UV1" not in o.data.uv_layers:
            o.data.uv_layers.new(name="UV1")
    for (h, w, oi, fi, pts), (x, y) in zip(islands, place):
        me = objs[oi].data
        uv = me.uv_layers["UV1"].data
        poly = me.polygons[fi]
        for k, li in enumerate(poly.loop_indices):
            uv[li].uv = ((x + pts[k][0]) / S, (y + pts[k][1]) / S)
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers["UV0"]
        o.data.uv_layers["UV0"].active_render = True
