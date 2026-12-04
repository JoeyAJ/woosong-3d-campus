"""W13 우송타워（Woosong Tower）建模腳本 v1.1-W13-01。

資料來源與依據（不確定的地方都寫在這裡，現場照片到了再修）：
- 輪廓：OpenStreetMap（models/data/west_geo.json，© OSM contributors, ODbL）；13 層 × 3.5 m，與 v1 相同。
  v1 是整個輪廓擠到 13 層，這版沿用，沒有另外分出低樓層裙樓（沒有資料）。
- 屋頂招牌：對照 Wikimedia Commons「Woosong University West Campus 20190608 A02 / A03」
  （YOUNGJIN KO, CC BY-SA 3.0，2019-06-08 拍攝）：
    * 不是 v1 的正方體，而是扁長的箱子：寬面約為高的 2.9 倍，窄面約略方形。
    * 寬面白底彩色校徽、窄面深藍底白色校徽。
- 校徽圖形：嚴格使用官方校徽（models/data/woosong_mark.png，조이 2026-12-04 提供的官方 logo 裁掉下方英文字），
  形狀、比例、顏色都直接取自這張圖，不另外手畫；照片上看起來偏粉紅是褪色或光線，以官方圖為準。
    * 寬面朝東北／西南、窄面朝西北／東南（兩張照片與官網小圖的視角推得的，方向待現場確認）。
    * 尺寸（15 × 6 × 5.2 m）是照片比例估的，不是實測。
- 正面玻璃帶與白色面板：沿用 v1 依官網照片做的配置。白色面板在照片上是會更換的布條，這裡只做白底。
- 窗戶：v1 的 ribbon 樣式，每 3.5 m 一組兩扇，中間石材柱；夜景亮燈的窗戶用固定亂數種子挑。
"""

import math
import os

import numpy as np

import wsu_build as WB

ID = "W13"
FLOORS = 13
H = FLOORS * WB.FLOOR_H          # 45.5 m
PARAPET = 1.0
TILE = 14.0                       # 立面貼圖一張 = 14 m × 14 m（四層樓、四組窗）
PX = 1024                         # 貼圖邊長
SIGN_W, SIGN_D, SIGN_H = 15.0, 6.0, 5.2
CORE_W, CORE_D, CORE_H = 15.0, 9.0, 4.5
SEED = 13

COL = {
    "stone": "#d6cdbf", "stone_dark": "#c9bfaf", "slab": "#cfcac2", "frame": "#8a8f94",
    "glass_top": "#55687a", "glass_bot": "#2b3846", "roof": "#8e9091", "cap": "#22262d",
    "glaze": "#27384d", "panel": "#f4f5f3", "panel_band": "#2e9e4f",
    "sign_white": "#f4f4f0", "sign_navy": "#3f4a8f",
    "lit": "#ffd9a0",
}


# ---------------------------------------------------------------- 貼圖
def facade_textures():
    """回傳 (base RGBA, emission RGBA)。第 0 列在上面。"""
    ppm = PX / TILE
    yy, xx = np.mgrid[0:PX, 0:PX].astype(np.float32)
    xm = (xx + 0.5) / ppm                      # 水平公尺
    ym = TILE - (yy + 0.5) / ppm               # 由下往上的公尺
    h = np.mod(ym, WB.FLOOR_H)                 # 樓層內高度
    floor = (ym // WB.FLOOR_H).astype(int)
    mod = np.mod(xm, 3.5)                      # 3.5 m 一組窗
    module = (xm // 3.5).astype(int)
    rng = np.random.default_rng(SEED)

    def c(k):
        return WB.hex_rgb(COL[k])

    img = np.zeros((PX, PX, 3), np.float32)
    # 石材：0.6 × 1.2 m 磚，每塊一點點色差
    tile_r, tile_c = (ym // 0.6).astype(int), ((xm + (ym // 0.6) % 2 * 0.6) // 1.2).astype(int)
    tint = rng.uniform(-0.025, 0.025, size=(64, 64)).astype(np.float32)
    img[:] = c("stone")
    img += tint[tile_r % 64, tile_c % 64][..., None]
    joint = (np.mod(ym, 0.6) < 0.02) | (np.mod(xm + (ym // 0.6) % 2 * 0.6, 1.2) < 0.02)
    img[joint] = c("stone_dark")
    # 樓板線
    img[h < 0.25] = c("slab")
    # 窗：每層 1.0–2.55 m，每 3.5 m 兩扇（0.2–3.3 m），1.75 m 處一根豎框
    win = (h > 1.0) & (h < 2.55) & (mod > 0.2) & (mod < 3.3)
    t = ((h - 1.0) / 1.55)[..., None]
    glass = c("glass_bot") * (1 - t) + c("glass_top") * t
    img = np.where(win[..., None], glass, img)
    frame = win & ((np.abs(mod - 1.75) < 0.05) | (mod < 0.26) | (mod > 3.24) | (h < 1.06) | (h > 2.49))
    img[frame] = c("frame")

    # 夜景：每扇窗 55% 機率亮燈
    pane = (mod > 1.75).astype(int)
    lit_table = rng.random((4, 4, 2)) < 0.55
    lit = win & ~frame & lit_table[floor % 4, module % 4, pane]
    warm = c("lit") * rng.uniform(0.75, 1.0, size=(4, 4, 2))[floor % 4, module % 4, pane][..., None]
    emi = np.where(lit[..., None], warm, 0).astype(np.float32)
    a = np.ones((PX, PX, 1), np.float32)
    return np.concatenate([np.clip(img, 0, 1), a], -1), np.concatenate([emi, a], -1)




MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "woosong_mark.png")
MARK_FILL = 0.86          # 校徽寬度佔招牌面寬的比例（等比縮放，不變形）


def _load_mark():
    """官方校徽（RGBA，第 0 列在上）。用 bpy 讀，不另外依賴 PIL。"""
    import bpy
    img = bpy.data.images.load(MARK, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]


def _resample(src, w, h):
    """雙線性縮放到 w × h（numpy，固定結果）。"""
    sh, sw = src.shape[:2]
    ys = (np.arange(h) + 0.5) * sh / h - 0.5
    xs = (np.arange(w) + 0.5) * sw / w - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, sh - 1); y1 = np.clip(y0 + 1, 0, sh - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, sw - 1); x1 = np.clip(x0 + 1, 0, sw - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None]; fx = np.clip(xs - x0, 0, 1)[None, :, None]
    pre = src.copy(); pre[..., :3] *= pre[..., 3:4]          # 預乘 alpha，邊緣才不會發黑
    top = pre[y0][:, x0] * (1 - fx) + pre[y0][:, x1] * fx
    bot = pre[y1][:, x0] * (1 - fx) + pre[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def _face(w, h, bg, mark, mono=None):
    """一面招牌：底色 + 置中等比縮放的官方校徽。mono：單色（窄面用白色）。"""
    img = np.empty((h, w, 3), np.float32)
    img[:] = bg
    mw = round(w * MARK_FILL)
    mh = round(mw * mark.shape[0] / mark.shape[1])
    if mh > h * 0.8:                                          # 高度不夠時改用高度決定
        mh = round(h * 0.8); mw = round(mh * mark.shape[1] / mark.shape[0])
    m = _resample(mark, mw, mh)
    a = m[..., 3:4]
    fg = np.ones_like(m[..., :3]) * mono * a if mono is not None else m[..., :3]
    y, x = (h - mh) // 2, (w - mw) // 2
    img[y:y + mh, x:x + mw] = img[y:y + mh, x:x + mw] * (1 - a) + fg
    return img


# 招牌 atlas 區域（像素，左上原點）：寬面、窄面、頂蓋
WIDE = (0, 0, 1024, round(1024 * SIGN_H / SIGN_W))                       # 1024 × 355
NARROW = (0, 400, round(355 * SIGN_D / SIGN_H), 400 + 355)               # 410 × 355
CAP = (600, 400, 700, 500)


def sign_texture():
    c = lambda k: WB.hex_rgb(COL[k])  # noqa: E731
    mark = _load_mark()
    img = np.zeros((1024, 1024, 3), np.float32)
    img[:] = c("cap")
    x0, y0, x1, y1 = WIDE
    img[y0:y1, x0:x1] = _face(x1 - x0, y1 - y0, c("sign_white"), mark)
    x0, y0, x1, y1 = NARROW
    img[y0:y1, x0:x1] = _face(x1 - x0, y1 - y0, c("sign_navy"), mark, mono=np.float32(0.97))
    return np.concatenate([np.clip(img, 0, 1), np.ones((1024, 1024, 1), np.float32)], -1)


def uv_rect(r):
    """atlas 像素區域 → UV (u0, v0, u1, v1)，v 由下往上。內縮半像素避免取樣到隔壁區域。"""
    x0, y0, x1, y1 = r
    return ((x0 + 0.5) / 1024, 1 - (y1 - 0.5) / 1024, (x1 - 0.5) / 1024, 1 - (y0 + 0.5) / 1024)


# ---------------------------------------------------------------- 幾何
def front_edge(poly):
    """沿用 v1 longestEdgeFacing(poly, 南)：面向南、又夠長的那一邊。poly 是 Blender XY、逆時針。"""
    best = None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        L = math.dist(a, b)
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (u[1], -u[0])                                   # 逆時針多邊形的外側
        sc = (n[0] * 0 + n[1] * -1) * math.sqrt(L)          # 南 = -Y
        if best is None or sc > best[0]:
            best = (sc, a, b, L, u, n)
    return best[1:]


def build(geo, cols, tex_dir):
    import bpy  # noqa: F401  （只在 Blender 裡執行）
    vis, colc = cols
    rec = next(b for b in geo["buildings"] if b["id"] == ID)
    poly = WB.poly_ccw([WB.geo_to_bl(p) for p in rec["poly"]])
    inner = WB.inset(poly, 0.3)

    base, emi = facade_textures()
    t_base = WB.save_image(f"{ID}_facade", base, tex_dir)
    t_emi = WB.save_image(f"{ID}_facade_emit", emi, tex_dir)
    t_sign = WB.save_image(f"{ID}_sign", sign_texture(), tex_dir)

    m_facade = WB.principled(f"{ID}_facade", image=t_base, emission_image=t_emi, roughness=0.75)
    m_stone = WB.principled(f"{ID}_stone", COL["stone"], roughness=0.85)
    m_roof = WB.principled(f"{ID}_roof", COL["roof"], roughness=0.95)
    m_glaze = WB.principled(f"{ID}_glaze", COL["glaze"], roughness=0.2, metallic=0.3)
    m_panel = WB.principled(f"{ID}_panel", COL["panel"], roughness=0.7)
    m_band = WB.principled(f"{ID}_panel_band", COL["panel_band"], roughness=0.7)
    m_sign = WB.principled(f"{ID}_sign", image=t_sign, emission_image=t_sign, roughness=0.55)
    m_sign.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.6
    m_cap = WB.principled(f"{ID}_cap", COL["cap"], roughness=0.6)

    # 1. 主體：外牆（含女兒牆外側）
    body = WB.MeshBuilder()
    body.walls(poly, 0.0, H + PARAPET, TILE, mat=0)
    WB_body = body.build(f"{ID}_body", [m_facade], vis)

    # 2. 屋頂：女兒牆內側、壓頂、屋面
    roof = WB.MeshBuilder()
    roof.walls(inner, H, H + PARAPET, TILE, mat=1, outward=False)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        roof.quad([(*poly[i], H + PARAPET), (*poly[j], H + PARAPET), (*inner[j], H + PARAPET), (*inner[i], H + PARAPET)],
                  [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], 1)
    roof.cap(inner, H, TILE, mat=0)
    WB_roof = roof.build(f"{ID}_roof", [m_roof, m_stone], vis)

    # 3. 正面：玻璃帶 + 白色面板（v1 配置），沿南向長邊
    a, b, L, u, nrm = front_edge(poly)
    rot = math.atan2(u[1], u[0])
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    def at(s, out):
        return (mid[0] + u[0] * s + nrm[0] * out, mid[1] + u[1] * s + nrm[1] * out)

    gw, bw = min(L * 0.15, 7.6), min(L * 0.13, 6.6)
    front = WB.MeshBuilder()
    front.box((*at(gw / 2 + 0.15, 0.5), H * 0.475), (gw, 1.0, H * 0.95), rot, {}, {}, skip=("+y", "-z"))
    front.box((*at(-bw / 2 - 0.15, 0.55), H * 0.58), (bw, 1.1, H * 0.8), rot, {}, {k: 1 for k in ("+x", "-x", "-y", "+z", "-z")},
              skip=("+y",))
    front.box((*at(-bw / 2 - 0.15, 1.13), 4.0), (bw * 0.8, 0.06, 3.0), rot, {}, {"-y": 2, "+x": 2, "-x": 2, "+z": 2, "-z": 2},
              skip=("+y",))
    WB_front = front.build(f"{ID}_front", [m_glaze, m_panel, m_band], vis)

    # 4. 屋頂機房 + 招牌（寬面朝前後邊的切線方向，窄面朝南北）
    cx, cy = at(0, -(1.5 + CORE_W / 2))   # 機房前緣離正面 1.5 m
    top = WB.MeshBuilder()
    top.box((cx, cy, H + CORE_H / 2), (CORE_D, CORE_W, CORE_H), rot, {}, {}, skip=("-z",))
    z0 = H + CORE_H + 0.6
    uw, un, uc = uv_rect(WIDE), uv_rect(NARROW), uv_rect(CAP)
    # 寬面（±x，沿正面長邊方向）要讓字正著看：+x 面從外面看左到右是 +y，-x 面是 -y
    top.box((cx, cy, z0 + SIGN_H / 2), (SIGN_D, SIGN_W, SIGN_H), rot,
            {"+x": uw, "-x": uw, "+y": un, "-y": un, "+z": uc, "-z": uc}, {k: 1 for k in ("+x", "-x", "+y", "-y", "+z", "-z")})
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = sx * SIGN_D * 0.38, sy * SIGN_W * 0.42
            px = cx + lx * math.cos(rot) - ly * math.sin(rot)
            py = cy + lx * math.sin(rot) + ly * math.cos(rot)
            top.box((px, py, H + CORE_H + 0.3), (0.3, 0.3, 0.6), rot, {}, {k: 2 for k in ("+x", "-x", "+y", "-y")},
                    skip=("+z", "-z"))
    WB_top = top.build(f"{ID}_rooftop", [m_stone, m_sign, m_cap], vis)

    # 5. 碰撞：外牆 + 屋頂，簡單棱柱（three.js 端只用來擋人）
    col = WB.MeshBuilder()
    col.walls(poly, 0.0, H + PARAPET, TILE)
    col.cap(poly, H + PARAPET, TILE)
    col.build(f"{ID}_col_body", [], colc, collision=True)

    objs = [WB_body, WB_roof, WB_front, WB_top]
    for o in objs:
        o["floors"] = FLOORS
        o["source"] = "OSM footprint; roof sign per Wikimedia Commons 2019-06-08 A02/A03"
    WB.lightmap_uv(objs)
    return {"footprint": poly, "height": H + PARAPET, "front_rot": rot}
