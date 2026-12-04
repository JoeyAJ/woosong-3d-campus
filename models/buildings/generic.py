"""西校區其他樓的建模腳本（第三步：把 W13 的標準套到其他樓）。

W13 有自己的 W13.py（招牌、正面玻璃帶）。其他樓用這支共用腳本，差別只寫在 SPECS 裡：
樓層數、外牆色、立面樣式、特殊造型。build_campus.py 遇到沒有 buildings/<樓號>.py 的樓號就用這裡。

資料來源與依據（不確定的地方都寫在 SPECS 的 note）：
- 輪廓：OpenStreetMap（models/data/west_geo.json，© OSM contributors, ODbL），與 v1 相同。
- 樓層數、外牆色：v1 index.html 的 RAW/OVR（官方樓層導覽與官方建築照片）。
- 立面樣式：對照 repo photos/<樓號>.webp（官網建築照片，v1 已使用）。
- 特殊造型（W7 柱廊、W11 拱頂、W19 回字形中庭、W3 + 청운2숙）沿用 v1 依照片做的配置。
- 招牌、樓號字、校徽：一律不做。官方圖檔只有校徽（models/data/woosong_mark.png），
  各樓的樓號字與招牌沒有官方圖，憑照片畫會違反「標誌一律照官方圖」的規則，所以先留白。
"""

import math

import numpy as np

import wsu_build as WB

TILE = 14.0          # 立面貼圖一張 = 14 m × 14 m（四層、四組 3.5 m 開間），與 W13 相同
PX = 1024
PARAPET = 0.9

# style：ribbon（水平帶窗）、brick（紅磚 + 單窗）、panel（素面 + 單窗，可加白色樓板帶）、
#        grid（密格方窗）、blank（大面素牆、零星小窗）
SPECS = {
    "W1": dict(floors=8, color="#eceeea", style="grid", note="照片：白色方格窗立面"),
    "W2": dict(floors=4, color="#f1f1ee", style="blank", note="照片：白色大面牆、零星窗"),
    "W3": dict(floors=12, color="#eeede8", style="panel", band="#ffffff", extra=[("W3b", 6)],
               note="照片：白色高樓；旁邊的청운2숙（OSM W3b，6 層）併入同一個 GLB，與 v1 相同"),
    "W4": dict(floors=5, color="#dcb3b7", style="panel", band="#f4f1ee", note="照片：粉色牆、白色樓板帶"),
    "W5": dict(floors=6, color="#e9b3b4", style="panel", band="#f4f1ee", note="照片：粉色牆、白色樓板帶"),
    "W6": dict(floors=5, color="#a85d45", style="brick", frame="#f1efe9", note="照片：紅褐磚、白框窗"),
    "W7": dict(floors=5, color="#f2f1ec", style="panel", special="colonnade",
               note="照片：白色、正面柱廊；柱廊朝向沿用 v1（朝西南），待現場確認"),
    "W8": dict(floors=2, color="#b65a43", style="brick", note="照片：紅磚低樓"),
    "W9": dict(floors=2, color="#b65a43", style="brick", note="照片：紅磚低樓"),
    "W10": dict(floors=5, color="#b65a43", style="ribbon", note="照片：紅磚、水平帶窗"),
    "W11": dict(floors=4, color="#efe9dc", style="panel", special="vault", note="照片：白色體育館、拱形屋頂"),
    "W12": dict(floors=5, color="#eceae4", style="panel", note="沒有照片，沿用 v1 顏色與預設樣式"),
    "W14": dict(floors=5, color="#d9c4a3", style="panel", band="#ece3d2", note="照片：米黃色牆、白框窗"),
    "W15": dict(floors=5, color="#b65a43", style="brick", note="照片：紅磚、整排單窗"),
    "W16": dict(floors=5, color="#f1f1ee", style="ribbon", note="照片：白色清水混凝土、水平帶窗"),
    "W17": dict(floors=5, color="#b65a43", style="brick", note="照片：紅磚；圓柱形樓梯間沒有做"),
    "W18": dict(floors=5, color="#b65a43", style="brick", note="照片：紅磚；弧形玻璃大廳沒有做"),
    "W19": dict(floors=2, color="#d9d7d1", style="panel", special="courtyard",
               note="照片：兩層回字形、中庭玻璃、一樓彩色面板（校徽三色色塊，不是 logo）"),
    "03": dict(floors=6, color="#eeede8", style="panel", band="#ffffff", note="照片只有入口；白色宿舍"),
    "04": dict(floors=5, color="#eeede8", style="panel", band="#ffffff", note="照片只有入口；白色宿舍"),
}

ORDER = ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W10", "W11", "W12",
         "W14", "W15", "W16", "W17", "W18", "W19", "03", "04"]


def _seed(bid):
    return sum(ord(c) * (i + 1) for i, c in enumerate(bid))


def _shade(rgb, k):
    return np.clip(np.asarray(rgb, np.float32) * k, 0, 1)


# ---------------------------------------------------------------- 立面貼圖
def facade_textures(bid, spec):
    """回傳 (base RGBA, emission RGBA)，第 0 列在上。所有樓共用同一套格線：每層 3.5 m、每開間 3.5 m。"""
    ppm = PX / TILE
    yy, xx = np.mgrid[0:PX, 0:PX].astype(np.float32)
    xm = (xx + 0.5) / ppm
    ym = TILE - (yy + 0.5) / ppm
    h = np.mod(ym, WB.FLOOR_H)
    floor = (ym // WB.FLOOR_H).astype(int)
    mod = np.mod(xm, 3.5)
    module = (xm // 3.5).astype(int)
    rng = np.random.default_rng(_seed(bid))
    wall = WB.hex_rgb(spec["color"])
    style = spec["style"]
    frame_c = WB.hex_rgb(spec.get("frame", "#8a8f94" if style != "brick" else "#f1efe9"))
    g_top, g_bot = WB.hex_rgb("#6f8396"), WB.hex_rgb("#2b3846")

    img = np.empty((PX, PX, 3), np.float32)
    img[:] = wall
    if style == "brick":
        course = (ym // 0.075).astype(int)                     # 7.5 cm 一皮
        tint = rng.uniform(-0.05, 0.05, size=(256, 64)).astype(np.float32)
        img += tint[course % 256, ((xm + (course % 2) * 0.12) // 0.24).astype(int) % 64][..., None]
        mortar = np.mod(ym, 0.075) < 0.012
        img[mortar] = _shade(wall, 1.25)
    else:                                                      # 面板：1.75 × 3.5 m，細縫
        tint = rng.uniform(-0.015, 0.015, size=(64, 64)).astype(np.float32)
        img += tint[floor % 64, (xm // 1.75).astype(int) % 64][..., None]
        joint = np.mod(xm, 1.75) < 0.02
        img[joint] = _shade(wall, 0.93)
    img[h < 0.22] = _shade(wall, 0.88)                         # 樓板線
    if "band" in spec:                                         # 白色樓板帶（W4、W5、W14、宿舍）
        img[(h < 0.55) | (h > 3.3)] = WB.hex_rgb(spec["band"])

    if style == "ribbon":
        win = (h > 1.0) & (h < 2.55) & (mod > 0.15) & (mod < 3.35)
        bars = (np.abs(mod - 1.75) < 0.05) | (mod < 0.21) | (mod > 3.29) | (h < 1.06) | (h > 2.49)
        pane = (mod > 1.75).astype(int)
    elif style == "grid":
        sub = np.mod(xm, 1.75)
        win = (h > 0.7) & (h < 3.0) & (sub > 0.2) & (sub < 1.55)
        bars = (np.abs(h - 1.85) < 0.04) | (sub < 0.26) | (sub > 1.49) | (h < 0.76) | (h > 2.94)
        pane = (mod > 1.75).astype(int)
    elif style == "blank":
        win = (h > 1.1) & (h < 2.5) & (mod > 1.1) & (mod < 2.4) & (((module + floor * 3) % 5) == 0)
        bars = win & ((np.abs(mod - 1.75) < 0.04) | (mod < 1.16) | (mod > 2.34) | (h < 1.16) | (h > 2.44))
        pane = np.zeros_like(module)
    else:                                                      # brick / panel：每開間一扇 2.4 × 1.6 m
        win = (h > 0.95) & (h < 2.55) & (mod > 0.55) & (mod < 2.95)
        fw = 0.12 if style == "brick" else 0.06
        bars = (np.abs(mod - 1.75) < 0.04) | (mod < 0.55 + fw) | (mod > 2.95 - fw) | (h < 0.95 + fw) | (h > 2.55 - fw)
        pane = (mod > 1.75).astype(int)
        if style == "brick":                                   # 窗台與過樑
            img[(mod > 0.45) & (mod < 3.05) & (((h > 0.83) & (h < 0.95)) | ((h > 2.55) & (h < 2.75)))] = _shade(wall, 1.12)
    bars &= win
    t = ((h - 1.0) / 1.6).clip(0, 1)[..., None]
    img = np.where(win[..., None], g_bot * (1 - t) + g_top * t, img)
    img[bars] = frame_c

    lit_table = rng.random((4, 4, 2)) < 0.55
    lit = win & ~bars & lit_table[floor % 4, module % 4, pane]
    warm = WB.hex_rgb("#ffd9a0") * rng.uniform(0.75, 1.0, size=(4, 4, 2))[floor % 4, module % 4, pane][..., None]
    emi = np.where(lit[..., None], warm, 0).astype(np.float32)
    a = np.ones((PX, PX, 1), np.float32)
    return np.concatenate([np.clip(img, 0, 1), a], -1), np.concatenate([emi, a], -1)


# ---------------------------------------------------------------- 幾何工具
def obb(poly):
    """最小面積外接矩形：回傳 (cx, cy, w, d, a)，w 沿角度 a 的方向。"""
    P = np.asarray(poly, np.float64)
    best = None
    for i in range(len(P)):
        e = P[(i + 1) % len(P)] - P[i]
        L = np.linalg.norm(e)
        if L < 1e-6:
            continue
        a = math.atan2(e[1], e[0])
        c, s = math.cos(a), math.sin(a)
        R = P @ np.array([[c, -s], [s, c]])
        lo, hi = R.min(0), R.max(0)
        area = (hi - lo).prod()
        if best is None or area < best[0] - 1e-6:
            m = (lo + hi) / 2
            best = (area, m[0] * c - m[1] * s, m[0] * s + m[1] * c, hi[0] - lo[0], hi[1] - lo[1], a)
    _, cx, cy, w, d, a = best
    if d > w:
        w, d, a = d, w, a + math.pi / 2
    return cx, cy, w, d, a


def rect(cx, cy, u0, v0, u1, v1, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def front_edge(poly, d):
    """沿用 v1 longestEdgeFacing：外法線最朝向 d、又夠長的那一邊。poly 逆時針。"""
    best = None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        L = math.dist(a, b)
        if L < 2:
            continue
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (u[1], -u[0])
        sc = (n[0] * d[0] + n[1] * d[1]) * math.sqrt(L)
        if best is None or sc > best[0]:
            best = (sc, a, b, L, u, n)
    return best[1:]


def block(vis_parts, col_parts, poly, z0, h, tile=TILE, parapet=PARAPET, roof_ok=True):
    """一個擠出量體：外牆（facade）、女兒牆內側＋壓頂＋屋面（roof），碰撞棱柱。"""
    body, roof = vis_parts
    body.walls(poly, z0, z0 + h + (parapet if roof_ok else 0), tile, mat=0)
    top = z0 + h
    if roof_ok and parapet:
        inner = WB.inset(poly, 0.3)
        roof.walls(inner, top, top + parapet, tile, mat=1, outward=False)
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            roof.quad([(*poly[i], top + parapet), (*poly[j], top + parapet), (*inner[j], top + parapet), (*inner[i], top + parapet)],
                      [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], 1)
        roof.cap(inner, top, tile, mat=0)
    else:
        roof.cap(poly, top, tile, mat=0)
    col_parts.walls(poly, z0, z0 + h + (parapet if roof_ok else 0), tile)
    col_parts.cap(poly, z0 + h + (parapet if roof_ok else 0), tile)


def rooftop_units(mb, poly, top, bid, n_max=3):
    """屋頂設備：v1 也有的小機箱，固定種子、只放在輪廓內。"""
    rng = np.random.default_rng(_seed(bid) + 7)
    cx, cy, w, d, a = obb(poly)
    n = min(n_max, int(w * d / 400) + 1)
    placed = 0
    for _ in range(40):
        if placed >= n:
            break
        u, v = (rng.random() - 0.5) * (w - 8), (rng.random() - 0.5) * (d - 8)
        x, y = cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)
        if not _inside((x, y), poly) or w < 10 or d < 8:
            continue
        sw, sd, sh = 2.5 + rng.random() * 3, 2 + rng.random() * 2, 1.4 + rng.random() * 0.8
        mb.box((x, y, top + sh / 2), (sw, sd, sh), a, {}, {}, skip=("-z",))
        placed += 1


def _inside(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


# ---------------------------------------------------------------- 一棟樓
def build(bid, geo, cols, tex_dir):
    vis, colc = cols
    spec = SPECS[bid]
    recs = {b["id"]: b for b in geo["buildings"]}
    poly = WB.poly_ccw([WB.geo_to_bl(p) for p in recs[bid]["poly"]])
    H = spec["floors"] * WB.FLOOR_H

    base, emi = facade_textures(bid, spec)
    t_base = WB.save_image(f"{bid}_facade", base, tex_dir)
    t_emi = WB.save_image(f"{bid}_facade_emit", emi, tex_dir)
    m_facade = WB.principled(f"{bid}_facade", image=t_base, emission_image=t_emi, roughness=0.8)
    wall = WB.hex_rgb(spec["color"])
    roof_hex = "#8e9091"                                    # 與 W13 相同的灰色平屋頂
    m_roof = WB.principled(f"{bid}_roof", roof_hex, roughness=0.95)
    m_coping = WB.principled(f"{bid}_coping", "#d9d7d1", roughness=0.85)
    m_unit = WB.principled(f"{bid}_unit", "#b4b8bd", roughness=0.6, metallic=0.2)

    body, roof, extra, col = WB.MeshBuilder(), WB.MeshBuilder(), WB.MeshBuilder(), WB.MeshBuilder()
    extra_mats = [m_unit]
    sp = spec.get("special")
    top = H + PARAPET

    if sp == "courtyard":                                      # W19：回字形，四邊各一條量體
        cx, cy, w, d, a = obb(poly)
        T = min(d * 0.32, 14.0)
        W2, D2 = w / 2, d / 2
        for r in [(-W2, D2 - T, W2, D2), (-W2, -D2, W2, -D2 + T), (-W2, -D2 + T, -W2 + T, D2 - T), (W2 - T, -D2 + T, W2, D2 - T)]:
            block((body, roof), col, WB.poly_ccw(rect(cx, cy, *r, a)), 0, H)
        m_glass = WB.principled(f"{bid}_atrium", "#a9b3bc", roughness=0.15, metallic=0.3)
        m_court = WB.principled(f"{bid}_court", "#cdbfa8", roughness=0.95)
        extra_mats += [m_glass, m_court]
        # 中庭玻璃量體（v1：寬 0.6w、深 10 m，高出 1.4 m）
        gx0, gx1 = -W2 * 0.45, W2 * 0.15
        g = rect(cx, cy, gx0, -D2 + T, gx1, -D2 + T + 10, a)
        gp = WB.poly_ccw(g)
        extra.walls(gp, 0, H + 1.4 + PARAPET, TILE, mat=1)
        extra.cap(gp, H + 1.4 + PARAPET, TILE, mat=1)
        extra.cap(WB.poly_ccw(rect(cx, cy, -W2 + T, -D2 + T, W2 - T, D2 - T, a)), 0.05, TILE, mat=2)
        # 一樓彩色面板（照片：校徽三色色塊）
        for i, hx in enumerate(("#2e9e4f", "#1f5fbf", "#c8102e")):
            m = WB.principled(f"{bid}_panel_{i}", hx, roughness=0.6)
            extra_mats.append(m)
            for z in (1.8, 5.3):
                u = W2 - 5 - i * 4
                px, py = cx + u * math.cos(a) - (D2 + 0.15) * math.sin(a), cy + u * math.sin(a) + (D2 + 0.15) * math.cos(a)
                extra.box((px, py, z), (3.6, 0.25, 3.0), a, {}, {k: 3 + i for k in ("+x", "-x", "+y", "-y", "+z", "-z")}, skip=("-y",))
    elif sp == "vault":                                        # W11：沿長邊的半圓拱頂
        block((body, roof), col, poly, 0, H, parapet=0.4)
        cx, cy, w, d, a = obb(poly)
        rise = min(5.3, d * 0.14)          # v1：min(1.6, 0.14 d) 場景單位 → 公尺
        m_vault = WB.principled(f"{bid}_vault", "#c9c6bd", roughness=0.7, metallic=0.1)
        extra_mats.append(m_vault)
        seg = 12
        hw, hd = w * 0.985 / 2, d * 0.985 / 2
        prof = [(-hd * math.cos(math.pi * k / seg), rise * math.sin(math.pi * k / seg)) for k in range(seg + 1)]

        def P(u, v, z):
            return (cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a), H + 0.4 + z)
        for k in range(seg):
            (v0, z0), (v1, z1) = prof[k], prof[k + 1]
            extra.quad([P(hw, v0, z0), P(hw, v1, z1), P(-hw, v1, z1), P(-hw, v0, z0)],
                       [(0, k / seg), (0, (k + 1) / seg), (1, (k + 1) / seg), (1, k / seg)], 1)
        for sgn in (1, -1):                                    # 兩端山牆
            pts = [P(sgn * hw, v, z) for v, z in prof]
            if sgn > 0:                                       # 外法線朝外（+u 端要反轉）
                pts = pts[::-1]
            extra.quad(pts, [(0, 0)] * len(pts), 1)
        col.walls([(P(hw, -hd, 0)[:2]), P(hw, hd, 0)[:2], P(-hw, hd, 0)[:2], P(-hw, -hd, 0)[:2]], H + 0.4, H + 0.4 + rise)
        top = H + 0.4 + rise
    else:
        block((body, roof), col, poly, 0, H)
        rooftop_units(extra, WB.inset(poly, 1.5), top - PARAPET, bid)
        for xid, floors in spec.get("extra", []):              # W3：청운2숙
            p2 = WB.poly_ccw([WB.geo_to_bl(p) for p in recs[xid]["poly"]])
            block((body, roof), col, p2, 0, floors * WB.FLOOR_H)
            rooftop_units(extra, WB.inset(p2, 1.5), floors * WB.FLOOR_H, xid)
        if sp == "colonnade":                                  # W7：正面柱廊 + 簷樑（v1 配置）
            m_col = WB.principled(f"{bid}_colonnade", "#f7f6f2", roughness=0.7)
            extra_mats.append(m_col)
            a_, b_, L, u, nrm = front_edge(poly, (-1, -1))      # v1 的 (-5,+5)：西南
            n = max(4, round(L / 7.3))
            rot = math.atan2(u[1], u[0])
            ch = H - 4.3
            for i in range(n):
                t = (i + 0.5) / n
                x = a_[0] + (b_[0] - a_[0]) * t + nrm[0] * 3.7
                y = a_[1] + (b_[1] - a_[1]) * t + nrm[1] * 3.7
                extra.box((x, y, ch / 2), (0.85, 0.85, ch), rot, {}, {k: 1 for k in ("+x", "-x", "+y", "-y")}, skip=("+z", "-z"))
            mx, my = (a_[0] + b_[0]) / 2 + nrm[0] * 3.0, (a_[1] + b_[1]) / 2 + nrm[1] * 3.0
            extra.box((mx, my, H - 3.5), (L, 7.3, 1.7), rot, {}, {k: 1 for k in ("+x", "-x", "+y", "-y", "+z", "-z")})
            col.walls(WB.poly_ccw(rect(mx, my, -L / 2, -3.65, L / 2, 3.65, rot)), H - 4.35, H - 2.65)

    objs = [body.build(f"{bid}_body", [m_facade], vis),
            roof.build(f"{bid}_roof", [m_roof, m_coping], vis)]
    if extra.faces:
        objs.append(extra.build(f"{bid}_details", extra_mats, vis))
    col.build(f"{bid}_col_body", [], colc, collision=True)
    for o in objs:
        o["floors"] = spec["floors"]
        o["source"] = "OSM footprint; style per official photo photos/%s.webp; %s" % (bid, spec["note"])
    WB.lightmap_uv(objs)
    return {"footprint": poly, "height": top, "front_rot": 0.0}


class Module:
    """讓 build_campus.py 用跟 W13.py 一樣的介面呼叫：mod.build(geo, cols, tex_dir)。"""

    def __init__(self, bid):
        self.ID = bid

    def build(self, geo, cols, tex_dir):
        return build(self.ID, geo, cols, tex_dir)
