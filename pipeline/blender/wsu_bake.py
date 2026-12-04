"""WSU-3D：把一棟樓的 AO 與 Lightmap（日景、夜景）烘到 UV1。

用法：
  blender -b campus.blend -P pipeline/blender/wsu_bake.py -- --building W13
  blender -b campus.blend -P pipeline/blender/wsu_bake.py -- --building W13 --modes night --samples 512 --gpu

輸出（build/W13/）：
  W13_lm_day.png、W13_lm_night.png   16-bit sRGB PNG，已乘上 AO、已正規化到 0–1
  W13_ao.png                         AO 本身（除錯與比對用）
  W13.lightmaps.json                 每個模式的 intensity（three.js 要用）

原理：
  - Lightmap = Cycles DIFFUSE bake，只取 DIRECT + INDIRECT（不含底色），所以
    最終顏色 = 底色貼圖 × lightmap。three.js 端 lightMapIntensity = intensity × π。
  - 每個模式只開 LIGHT_<mode> collection 與 WORLD_<mode>。
  - 日景烘焙時暫時把所有 Emission Strength 設成 0（窗戶、路燈只在夜景發光）。
  - 其他棟樓保持可見，所以鄰棟的陰影會正確烘進來；所有 *_collision 會被隱藏。
  - 固定 seed，同一份 .blend 重跑結果一致。
"""

import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wsu_common as W  # noqa: E402

TMP_NODE = "WSU_BAKE_TARGET"


def build_parser(p):
    p.add_argument("--modes", default="day,night", help="day,night 或其中一個")
    p.add_argument("--size", type=int, default=2048, help="lightmap 邊長（px），手機版會在壓縮時縮成 1K")
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--ao-samples", type=int, default=128)
    p.add_argument("--ao-strength", type=float, default=0.5, help="AO 乘進 lightmap 的強度 0–1")
    p.add_argument("--margin", type=int, default=16, help="UV 島外擴像素，避免 mipmap 接縫")
    p.add_argument("--percentile", type=float, default=99.5, help="正規化用的亮度百分位")
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--auto-uv1", action="store_true",
                   help="沒有 UV1 時自動用 Lightmap Pack 產生（只建議測試用，正式模型請手動展）")


def setup_cycles(a, samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU" if a.gpu else "CPU"
    s.cycles.samples = samples
    s.cycles.seed = 0
    s.cycles.use_animated_seed = False
    s.render.bake.margin = a.margin
    s.render.bake.margin_type = "EXTEND"
    s.render.bake.use_clear = True


def ensure_uv1(objs):
    missing = [o for o in objs if len(o.data.uv_layers) < 2]
    if not missing:
        return
    for o in missing:
        o.data.uv_layers.new(name=W.UV_LM)
    W.select_only(objs)
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers[W.UV_LM]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=True,
                             PREF_BOX_DIV=12, PREF_MARGIN_DIV=0.2)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers[W.UV_TEX]
    bpy.ops.wm.save_mainfile()  # 存回 .blend，之後匯出的 UV1 才會和 lightmap 對得上
    print(f"[WSU] 已自動產生 {W.UV_LM} 並存檔：{', '.join(o.name for o in missing)}")


def attach_target(objs, img):
    """在每個材質放一個 active Image Texture 節點當烘焙目標。"""
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    restore = {}
    for m in mats:
        nt = m.node_tree
        restore[m] = nt.nodes.active
        n = nt.nodes.get(TMP_NODE) or nt.nodes.new("ShaderNodeTexImage")
        n.name = TMP_NODE
        n.image = img
        nt.nodes.active = n
        n.select = True
    return restore


def detach_target(restore):
    for m, prev in restore.items():
        nt = m.node_tree
        n = nt.nodes.get(TMP_NODE)
        if n:
            nt.nodes.remove(n)
        if prev and prev.name in nt.nodes:
            nt.nodes.active = prev


def set_emission(mats, factor, saved=None):
    """factor=0 關掉發光；傳入 saved 則還原。"""
    out = {}
    for m in mats:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                inp = n.inputs.get("Emission Strength")
                if inp is None:
                    continue
                key = (m.name, n.name)
                out[key] = inp.default_value
                inp.default_value = saved[key] if saved else inp.default_value * factor
    return out


def bake(objs, img, kind, pass_filter=None):
    W.select_only(objs)
    kw = dict(type=kind, uv_layer=W.UV_LM, use_clear=True)
    if pass_filter:
        kw["pass_filter"] = pass_filter
    bpy.ops.object.bake(**kw)
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(-1, 4)


def save_png(name, rgb, size, path):
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True)
    rgba = np.concatenate([rgb, np.ones((rgb.shape[0], 1), np.float32)], axis=1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()            # float → 16-bit PNG，自動轉成 sRGB 編碼
    bpy.data.images.remove(img)


def main():
    a = W.parse_args(build_parser)
    b = a.building
    modes = [m.strip() for m in a.modes.split(",") if m.strip()]
    for m in modes:
        if m not in W.MODES:
            sys.exit(f"[WSU] 不認得的模式：{m}")

    vis, _ = W.building_collections(b)
    objs = W.mesh_objects(vis)
    if a.auto_uv1 and objs:
        ensure_uv1(objs)
    errors, warns, _ = W.validate(b, modes=modes)
    W.report_or_die(errors, warns)
    os.makedirs(a.out, exist_ok=True)

    scene = bpy.context.scene
    orig_world = scene.world
    # 隱藏所有碰撞網格與所有燈光 collection
    hidden = {}
    for c in bpy.data.collections:
        if c.name.endswith("_collision") or c.name.startswith("LIGHT_"):
            hidden[c.name] = c.hide_render
            c.hide_render = True

    mats = {s.material for o in objs for s in o.material_slots if s.material}
    target = bpy.data.images.new(f"{b}_bake", a.size, a.size, alpha=True, float_buffer=True)
    restore = attach_target(objs, target)
    meta = {"building": b, "uv": W.UV_LM, "size": a.size, "samples": a.samples,
            "aoStrength": a.ao_strength, "blender": bpy.app.version_string, "modes": {}}
    try:
        setup_cycles(a, a.ao_samples)
        scene.world = bpy.data.worlds.get(W.WORLD_NAME.format(mode=modes[0]))
        ao = bake(objs, target, "AO")
        covered = ao[:, 3] > 0
        save_png(f"{b}_ao", ao[:, :3], a.size, os.path.join(a.out, f"{b}_ao.png"))
        ao_mix = (1.0 - a.ao_strength) + a.ao_strength * ao[:, :1]

        setup_cycles(a, a.samples)
        for m in modes:
            bpy.data.collections[W.LIGHT_COLL.format(mode=m)].hide_render = False
            scene.world = bpy.data.worlds[W.WORLD_NAME.format(mode=m)]
            saved = set_emission(mats, 0.0) if m == "day" else None
            try:
                lm = bake(objs, target, "DIFFUSE", {"DIRECT", "INDIRECT"})
            finally:
                if saved is not None:
                    set_emission(mats, 1.0, saved)
                bpy.data.collections[W.LIGHT_COLL.format(mode=m)].hide_render = True
            rgb = lm[:, :3] * ao_mix
            lum = rgb.max(axis=1)[covered]
            scale = float(np.percentile(lum, a.percentile)) if lum.size else 1.0
            scale = max(scale, 1e-4)
            rgb = np.clip(rgb / scale, 0.0, 1.0)
            fname = f"{b}_lm_{m}.png"
            save_png(f"{b}_lm_{m}", rgb, a.size, os.path.join(a.out, fname))
            meta["modes"][m] = {"file": fname, "intensity": round(scale, 6)}
            print(f"[WSU] {m} lightmap 完成，intensity={scale:.4f}")
    finally:
        detach_target(restore)
        bpy.data.images.remove(target)
        for name, v in hidden.items():
            bpy.data.collections[name].hide_render = v
        scene.world = orig_world

    with open(os.path.join(a.out, f"{b}.lightmaps.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"[WSU] 烘焙完成：{a.out}")


if __name__ == "__main__":
    main()
