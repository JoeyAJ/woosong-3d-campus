"""從 v1 的 index.html 取出建築輪廓（OpenStreetMap，公尺）與樓層數，存成 models/data/west_geo.json。

用法：python3 models/extract_geo.py
座標：v1 的校區座標（公尺，原點 = 校區基準點 36.3356N 127.4444E，x 向東、z 向南）。
建模腳本換成 Blender 座標時用 (x, -z)。
資料來源：© OpenStreetMap contributors（ODbL），樓層數取自 v1 的 RAW/OVR（官方樓層數）。
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
bs = [json.loads(m) for m in re.findall(
    r'\{"id":"[^"]+","n":"[^"]*","t":"[^"]*","lv":[^,]*,"p":\[[^\]]*\]\}', src)]
floors = {k: int(v) for k, v in re.findall(r"['\"]?(\w+)['\"]?:\{f:(\d+)", src)}
out = {
    "source": "JoeyAJ/woosong-3d-campus index.html (v1 GEO); © OpenStreetMap contributors, ODbL",
    "origin": [36.3356, 127.4444],
    "axes": "x east, z south (metres)",
    "buildings": [
        {"id": b["id"], "name": b["n"], "floors": floors.get(b["id"]),
         "poly": [[b["p"][i], b["p"][i + 1]] for i in range(0, len(b["p"]), 2)]}
        for b in bs
    ],
}
path = os.path.join(HERE, "data", "west_geo.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"{len(bs)} buildings -> {path}")
