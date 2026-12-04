# 又松大學 3D 校園預覽 — handoff

Project: WOOSONG_3D_CAMPUS
Task: v1.13 — Sol-i routes on the new models
Status: LIVE_PENDING_OWNER_ACCEPTANCE
PreparedAt: 2026-12-03T15:45:00+09:00
Last Developer: Claude (claude.ai session)
Executed by: Claude
Actual Model: see DEVELOPMENT_LOG; v1.3 in a Claude Code project session
Baseline: main

## Current stage

v1.13 (2026-12-04) is live: Sol-i's camera obstacles follow the new models (`glbFit`, `b.camPoly`, model-top `b.h`); routes unchanged. See docs/DEVELOPMENT_LOG.md v1.13.

v1.12 (2026-12-04) is live: the 21 West Campus buildings load from `assets/3d/` (GLB + baked lightmaps) and replace the v1 procedural models; failures fall back to v1. Joey approved going live directly; acceptance and real-phone fps pending. See docs/DEVELOPMENT_LOG.md v1.12 and docs/WEB_v1.12.md. New code: `GLB_IDS`, `bakedMat`, `glbLoad`, `glbMode`, `glbLook`, `glbStart`.

v1.1-W13-01 (2026-12-04, branch `w13-pipeline-test`, not live): first building built with the Blender → three.js pipeline (`pipeline/`, `models/`, output in `assets/3d/W13/`). `index.html` is unchanged; the GLBs get wired in when every building moves to the standard (step 3). Registration record: docs/W13_v1.1-W13-01.md.

v1.11 is live on the public URL (PR #11 merged to `main` on 2026-12-03 at Joey's request), waiting for Joey's acceptance. See docs/DEVELOPMENT_LOG.md v1.11. New code: `surprise`, `festHint`, `propSet`, `nearestProp`, `#surp`, `#fhint`; Halloween and Christmas dates in `FESTS`.

v1.10 is live on the public URL (PR #10 merged to `main` on 2026-12-03 at Joey's request), waiting for Joey's acceptance. See docs/DEVELOPMENT_LOG.md v1.10. New code: `FLINES`, `tapSet`, `festTap`, `festPop`, `pumpMats`, `giftGeo`; fireworks and the sleigh are placed relative to the camera.

v1.9 is live on the public URL (PR #9 merged to `main` on 2026-12-03 at Joey's request), waiting for Joey's acceptance. See docs/DEVELOPMENT_LOG.md v1.9. New code: stone footprint in `BPOLYS` with `buildNav()` rerun, `walkAB`, route step `opts` and `.ways`, `pumpField` and `santa` in `festBuild`/`festStep`. Removed holidays: samil, cherry, liberation. Bus numbers and stop names in the route cards need the admissions team's check.

v1.8 is live on the public URL (PR #8 merged to `main` on 2026-12-03 at Joey's request). See docs/DEVELOPMENT_LOG.md v1.8. New code: `FTINT`, `glyphTex`, `batTex`, `startRoute(k)`, `routeTerminal()`, `buildRouteMesh()`. The terminal route's bus 102 and stop name need the admissions team's check.

v1.7 is live on the public URL (PR #7 merged to `main` on 2026-12-03 at Joey's request). See docs/DEVELOPMENT_LOG.md v1.7. New code: `#festTag`, `SUN`/`isDark`, `clearAt`/`SPORTP`, `soliTap`/`TAPL`; `walkWith` defaults to true.

v1.6 is live on the public URL (PR #6 merged to `main` on 2026-12-03 at Joey's request). See docs/DEVELOPMENT_LOG.md v1.6. New code: scene menu `#scene`/`renderScene`, garlands `GARL` and `signTex`, door direction in `stopPt` (`inD`), gate camera in `focus`, East Gate name stone. The name stone design is generic, not checked against a photo.

v1.5 is live on the public URL (PR #5 merged to `main` on 2026-12-03 at Joey's request). See docs/DEVELOPMENT_LOG.md v1.5. New code: `openAsk`/`askRun`/`askFind`/`SYN`/`IDX`, `navTo`/`drawNav`/`onNavPos`, night palette `NS` and `moon`, holidays `FESTS`/`festBuild`/`festStep`. Sol-i's answers are keyword matching only; a real AI chat would need a server and an API key.

v1.4 is live on the public URL (PR #4 merged to `main` on 2026-12-03 at Joey's request). See docs/DEVELOPMENT_LOG.md v1.4. New code: `#split` drag handle and `--side-w`, `soliWhere`/`soliTell`.

v1.3 is live at https://joeyaj.github.io/woosong-3d-campus/ (PR #2 merged to `main` as 87a4eb1 on 2026-12-03, Joey approved). Changes are listed in docs/DEVELOPMENT_LOG.md under v1.3. New code: terrain (`DEM`, `terr`, `lift`, `drapeGeo`), pixel Sol-i (`soliFrame`, `drawSoli`, `soliPose`), phone sheet (`openSheet`, `closeSheet`), label de-clutter (`declutter`). Photos are files in `photos/` (WebP); logos in `brand/`.

Earlier:

v1.2 was the previous live version (GitHub Pages, root of `main`). Entry documents: PRD.md, docs/PRODUCT_CHARTER.md, docs/PHASE_PLAN.md, docs/DEVELOPMENT_LOG.md.

Note for Mission Control: this repository is public because the public URL is served by GitHub Pages from it. It holds no private data.

## Next action

Joey checks v1.3 on the public URL and on a real phone. Admissions team checks building descriptions and translated names (OSM calls W2 「국제교육센터 / 학군단」, which differs from the official list), the W14 Korean name, and the JCFS/05 positions (marked approximate). Then Joey picks the next upgrade from docs/PHASE_PLAN.md.

## Acceptance

Joey: PENDING
Independent verification: PENDING

## State
Working, single file `index.html` (~890 lines + embedded data: GEO, photos, logo). Public URL: https://joeyaj.github.io/woosong-3d-campus/ . Version label: v1.

## Where things are in index.html
- `L` – UI strings (zh/ko/en). `RAW`, `OVR`, `TXT` – building list, corrections, descriptions.
- `M` majors, `O` offices, `FA` amenities, `FL`/`FT` floor guide + translations, `DORM`, `ROUTE`, `TOUR`.
- `PHOTO_SRC` – list of ids; images are `photos/<id>.webp`. Logos: `brand/woosong-logo-color.svg` (light), `brand/woosong-logo-white.svg` (dark).
- `GEO` – OpenStreetMap data in metres: buildings, roads, areas, bus stops, subway exits.
- Scene: `special{}` per-building models (W13, W19, W7, 06, JCFS), `MAN` manual placements, nav grid + `astar`, trees, cars, people, Sol-i, season effects, `GATE_BUS` bus lines and tips.

## How to update
- Text, majors, offices, floors: edit the data arrays; no build needed.
- Bus lines/tips: `GATE_BUS` (source: wsu.ac.kr "찾아오시는 길 / 대중교통"). Re-check every semester.
- New photo: save `photos/<id>.webp` (≤960 px wide) and add the id to `PHOTO_SRC`.
- Re-fetch map data if buildings change (OSM API, local metres around 36.3356, 127.4444).
- Deploy: push to `main`; GitHub Pages serves the root.

## Known gaps
- Not in OSM: JCFS and 05 are approximate (official map); S1–S5 and E6–E11 placed from Kakao Map place points (2026-12-03), footprint sizes are estimates. W2-1 has label only.
- Facade colours/windows are generic; only W13, W19, W7 have custom details. Needs on-site photos.
- Western/northern gates and some bus stops were placed from map data without a field check.
- Mobile layout and GPS not verified on a real phone.
- Bus lines are from the web page at build time; no live arrivals.
- Photos/logo belong to the university; get permission before wider reuse. No code license set.

## Next ideas (ordered)
1) calibrate W7/W13/W19 with 6–10 site photos; 2) link floor guide to section views; 3) real-device test + "navigate from my location"; 4) live bus arrivals (Daejeon open API); 5) split photos/data into external files for caching.

## Rules for AI continuing this work
Keep three languages in sync. Never invent building data; mark unknowns. Do not put tokens, admin URLs or personal data in the repo. Keep the OSM attribution.

## v1.1 addendum (2026-11-16)

- `STYLE` (next to `sides`/`roofs`) sets the window pattern per building: `ribbon`, `blank`, or default (`brick`/`mod` by colour). Add a building id there after checking its photo.
- `special.W13` builds the tower core, banner, glazed strip and the rooftop sign (`signTex`). `special.W11` adds the barrel roof.
- Sol-i view: `followOn()`, `followStart()`, `tourTick()` and the `if(fol){…}` block in `loop()`. `followHold` is set when the user drags.
- Night: `radTex`, `glowMat`, `poolMat`, and the night branch of `applyLook()`.
- Not yet verified: frame rate and feel of the Sol-i view on a real phone; the exact position of the W13 core along the facade (placed at the middle of the south-facing edge).
