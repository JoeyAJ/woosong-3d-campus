"""W13 우송타워（Woosong Tower）建模腳本 v1.1-W13-01。

資料來源與依據（不確定的地方都寫在這裡，現場照片到了再修）：
- 輪廓：OpenStreetMap（models/data/west_geo.json，© OSM contributors, ODbL）；13 層 × 3.5 m，與 v1 相同。
  v1 是整個輪廓擠到 13 層，這版沿用，沒有另外分出低樓層裙樓（沒有資料）。
- 屋頂招牌：對照 Wikimedia Commons「Woosong University West Campus 20190608 A02 / A03」
  （YOUNGJIN KO, CC BY-SA 3.0，2019-06-08 拍攝）：
    * 不是 v1 的正方體，而是扁長的箱子：寬面約為高的 2.9 倍，窄面約略方形。
    * 寬面白底彩色校徽：綠色圓環、藍色「^」（沒有橫槓）、粉紅色「ㄷ」形（v1 是深紅，照片是粉紅）。
    * 窄面深藍底白色校徽。
    * 寬面朝東北／西南、窄面朝西北／東南（兩張照片與官網小圖的視角推得的，方向待現場確認）。
    * 尺寸（15 × 6 × 5.2 m）是照片比例估的，不是實測。
- 正面玻璃帶與白色面板：沿用 v1 依官網照片做的配置。白色面板在照片上是會更換的布條，這裡只做白底。
- 窗戶：v1 的 ribbon 樣式，每 3.5 m 一組兩扇，中間石材柱；夜景亮燈的窗戶用固定亂數種子挑。
"""

import math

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
    "logo_o": "#2e9b6b", "logo_a": "#2c5fbe", "logo_c": "#ef9fb4", "lit": "#ffd9a0",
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


# 招牌 atlas 區域（像素，左上原點）：寬面、窄面、頂蓋
WIDE = (0, 0, 1024, round(1024 * SIGN_H / SIGN_W))                       # 1024 × 355
NARROW = (0, 400, round(355 * SIGN_D / SIGN_H), 400 + 355)               # 410 × 355
CAP = (600, 400, 700, 500)


def _cover(d, half, aa=1.0):
    return np.clip(half + aa / 2 - d, 0, aa) / aa


def _seg(px, py, a, b, ext=0.0):
    """到線段的距離，平頭（照片上的筆畫端點是切平的）。ext：兩端延長的距離，用來補轉角。"""
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    t = ((px - ax) * dx + (py - ay) * dy) / (L * L)
    d = np.abs((px - ax) * dy - (py - ay) * dx) / L
    e = ext / L
    return np.where((t >= -e) & (t <= 1 + e), d, 1e9)


def _logo(w, h, bg, fg_o, fg_a, fg_c, narrow):
    """畫一面校徽：綠圓環、藍 ^（無橫槓）、粉紅 ㄷ。
    版面以寬面（寬:高 = 15:5.2）為準；窄面用同一個版面水平壓縮，跟照片上窄面的字一樣是擠的。"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    wv = h * SIGN_W / SIGN_H                      # 虛擬版面寬
    xx = xx * (wv / w)
    img = np.empty((h, w, 3), np.float32)
    img[:] = bg
    s = 0.13 * h                                  # 筆畫粗
    aa = max(1.0, wv / w)                         # 壓縮後的反鋸齒寬度
    paint = []
    # O：圓環
    d = np.abs(np.hypot(xx - 0.20 * wv, yy - 0.52 * h) - 0.30 * h)
    paint.append((d, fg_o))
    # ^：兩筆斜線，在頂點延長一點補成尖角
    apex = (0.50 * wv, 0.14 * h)
    d = np.minimum(_seg(xx, yy, apex, (0.50 * wv - 0.40 * h, 0.90 * h), s * 0.35),
                   _seg(xx, yy, apex, (0.50 * wv + 0.40 * h, 0.90 * h), s * 0.35))
    d = np.where(yy < apex[1] - s * 0.45, 1e9, d)     # 尖角上方切平，不留延長線的毛邊
    paint.append((d, fg_a))
    # ㄷ：上、左、下三筆，直角
    x0, x1, y0, y1 = 0.69 * wv, 0.69 * wv + 0.62 * h, 0.20 * h, 0.84 * h
    d = np.minimum.reduce([_seg(xx, yy, (x0, y0), (x1, y0), s / 2), _seg(xx, yy, (x0, y0), (x0, y1), s / 2),
                           _seg(xx, yy, (x0, y1), (x1, y1), s / 2)])
    paint.append((d, fg_c))
    for d, fg in paint:
        m = _cover(d, s / 2, aa)[..., None]
        img = img * (1 - m) + fg * m
    return img


def sign_texture():
    c = lambda k: WB.hex_rgb(COL[k])  # noqa: E731
    img = np.zeros((1024, 1024, 3), np.float32)
    img[:] = c("cap")
    x0, y0, x1, y1 = WIDE
    img[y0:y1, x0:x1] = _logo(x1 - x0, y1 - y0, c("sign_white"), c("logo_o"), c("logo_a"), c("logo_c"), False)
    x0, y0, x1, y1 = NARROW
    white = np.ones(3, np.float32) * 0.97
    img[y0:y1, x0:x1] = _logo(x1 - x0, y1 - y0, c("sign_navy"), white, white, white, True)
    return np.concatenate([img, np.ones((1024, 1024, 1), np.float32)], -1)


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
