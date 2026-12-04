# Development log (v1)

Built in one long Claude session, 2026-11 (Mon 16 Nov = v1 freeze).

1. **Concept** – studied Homescape; decided to keep only the 3D click-to-explore idea. Source material: official site, Korean and English campus maps.
2. **First build** – illustrated-map based scene (Three.js, single HTML file), building cards, majors/offices/amenities lists, floor guide, dorm room preview, trilingual UI.
3. **11 upgrades** – arrival route, amenities, dorm room preview, majors search, Sol-i guide, landmark shapes, seasons, East Campus + W2-1, zh/ko/en, QR/embed, my location.
4. **Path-finding fix** – the route and Sol-i crossed buildings. Added a cost grid, A*, line-of-sight smoothing and a reachability flood so everything walks around buildings.
5. **Quality pass** – official photos (35, embedded), logo, floor guide; docked caption so narration no longer covers the route; refined season effects.
6. **Precision rebuild (this version)** – the illustrated map was not to scale (Daedong Station is about 680 m south of W13). Rebuilt the scene from real OpenStreetMap footprints in metres (0.3 units/m, 3.5 m per storey) with official floor counts:
   - 0 building overlaps (checked by polygon intersection); buildings missing from OSM (JCFS, S1–S5, 05, E6–E11) are placed in free space near their official position and marked approximate
   - W13 rooftop university-mark sign; W7 colonnade and front garden (shrubs, seasonal beds) on the OSM garden area
   - GPS "my location" in the same metric frame (accuracy ring, live watch; HTTPS only)
   - Bus & subway card per gate with lines, nearest stop, walking minutes from the path network, and tips
   - Seasons: instanced trees by species (cherry, ginkgo, maple, zelkova, pine), bare branches, snow caps, leaf litter, falling petals/leaves/snow, coats and umbrellas, snow on cars
7. **Test** – Playwright + SwiftShader: overlap check, route steps, four seasons, views; screenshots reviewed. Mobile and GPS were not tested on a real device.

## Problems met
- Artifact sandbox blocks geolocation → location only works when self-hosted over HTTPS.
- Network proxy blocked Overpass → map data fetched from the OSM API through the browser.
- Early particles invisible/noisy → resized, thinned by camera distance.
- Tree count first too high (7.4k, oversized) → smaller trees, wider spacing.

## v1.1 (2026-11-16, same day as v1)

Requested by Joey after reviewing v1.

- **W13 sign corrected** against the official building photo: a box on top of the core with two navy faces (white ㅇㅅㄷ mark) and two white faces (green/blue/red ㅇㅅㄷ mark). The v1 sign used a wrong crop of the logo and a red pillar that does not exist. The tower also got ribbon windows, the dark glazed strip and the white banner panel.
- **Night scene fixed**: lamp light pools were drawn as opaque white squares (no texture). They now use a soft radial texture; ambient light is darker and bluish, ground and roads are darker, the sign is lit.
- **Facade styles checked against the 35 official photos**: ribbon windows for W1, W6, W10, W13, 05 and SolBridge (dark tower with a white core strip), nearly windowless wall for W2, barrel roof for W11.
- **Sol-i view**: in the Sol-i tour and the arrival route the camera now follows behind Sol-i at street level. Dragging the scene frees the camera until the next stop. The tour waits for Sol-i to arrive before moving on (it used a fixed 5.6 s timer).
- Tests: Playwright + SwiftShader screenshots of the W13 sign (day and night), night view and the route in Sol-i view. SwiftShader runs at about 1 fps, so motion was checked with a test-only time step, not at real speed. Not tested on a real phone.

## v1.2 (2026-11-16)

Joey's feedback on v1.1: Sol-i clips through things, is too dark at night, and the animation is crude; the west gate has a vehicle entrance; the W3 dorm door faces into the campus; add a switch for the falling effects.

- **Clipping**: walking cost now rises near walls, trees, lamps and parked cars (lamps and parked cars are blocked), so Sol-i keeps to the middle of paths. Building stop points moved from 2.2 to 3.2 units in front of the entrance. Sol-i is drawn at 0.5 scale in Sol-i view (0.75 otherwise). The camera tests the line behind Sol-i against building footprints and trees and pulls in / lifts instead of entering them.
- **Sol-i animation**: eased start and stop, step-driven hop, alternating legs, body sway and forward lean, squash and stretch, smoother turning.
- **Night**: Sol-i's materials glow, with a warm point light and halo.
- **West gate**: driveway from the street between W4 and W5 to the campus service road, gate pillars, raised barrier arm, guard booth; gate text updated (zh/ko/en).
- **W3**: entrance is chosen on a facade facing the campus interior.
- **Falling effects switch** in the toolbar (petals, leaves, snow); remembered per browser when storage is available.
- Tests: SwiftShader screenshots of the day and night route in Sol-i view; no page errors. Motion quality was not judged at real frame rate, and the west gate model was not seen in a close-up (it sits behind W4 from the default angle).

## v1.3 (2026-12-03)

Joey asked for an assessment, agreed with all points, and added two: align buildings and terrain with the real campus, and redo Sol-i in pixel-art style.

Released 2026-12-03 15:37 KST: PR #2 merged to `main` (87a4eb1) at Joey's request; GitHub Pages serves it. Pending: real-phone check, admissions team text check.

- **Terrain**: Copernicus 90 m DEM (through Open-Meteo, fetched in the browser because the build proxy blocks it), resampled to a 100 m grid. The DEM is a surface model, so buildings and trees were removed with a min/max filter and the grid was smoothed. `DEM`, `demM()`, `terr()`, `lift()` and `drapeGeo()` in index.html. The ground is a 2.4 km mesh on the terrain; roads, areas and parking lots are draped (long edges split to ≤7 units). Each campus is a levelled platform at its mean terrain height (West Campus = 0) with a retaining wall; buildings outside the campuses stand on their lowest corner. Relief: West ≈ 66–73 m, East ≈ 77–95 m, hill east of the East Campus to ≈ 115 m.
- **Positions**: OSM was re-checked (Overpass, 2026-12-03); it still lacks JCFS, S1–S5, 05 and E6–E11. S1–S5 and E6–E11 are now placed from Kakao Map place points (e.g. SolGeo dorms on the east side of the East Campus, S3–S5 south-east of W18). JCFS and 05 stay at their official-map position. Check: Daedong Station from Kakao lands within 17 m of the OSM point.
- **Brand**: Woosong logo colours (green #0b7a3e, blue #0f4c9c, red #c8102e) replace the crimson/orange/purple scheme. Categories: teaching blue, dorms green, admin & life red, off-campus slate, gates navy. Liquid-glass surfaces (backdrop blur) for header, chips, toolbar, card and dialogs; light and dark themes; colour logo in light theme, white logo in dark. Footer links joeyai.vercel.app as "Joey · Personal AI Lab".
- **Phone**: compact header, stats hidden under 600 px, stage fills the screen; toolbar keeps Tour / Route / View and folds the rest into "More" (under 1600 px); the building card becomes a bottom sheet (collapse / close) on screens under 900 px; overlapping labels are hidden, nearest and most important first.
- **Sol-i**: a 24×32 pixel sprite drawn on a canvas — front, back and side (mirrored for the other side), stand, two step frames and a blink; spring flower, summer sunglasses, autumn leaf, winter snow caps. The same sprite is the caption icon. `soliFrame()`, `drawSoli()`, `soliPose()`.
- **Performance**: 35 photos moved to `photos/*.webp` (398 KB JPEG → 225 KB WebP, loaded only when a card opens); index.html 850 KB → about 315 KB. Phones/low-core devices: pixel ratio ≤ 1.5 and plain PCF shadows. Rendering pauses when the stage is off screen or the tab is hidden. Font weights trimmed.
- **Other**: toggles keep their name and show on/off by the pressed state; language from `?lang=`, then the saved choice, then the browser; meta description, Open Graph image (`og.jpg`), favicon; share/embed default to the public URL. English names fixed: W2 Industry-Academia Hall, W15 Food & Architecture Hall, E3 Academic Information Center.
- **Still open**: building descriptions need the admissions team's check (OSM names W2 "국제교육센터 / 학군단", which differs from the official list); W14 Korean name; JCFS and 05 positions; real-phone test.
- Tests: Playwright + SwiftShader screenshots, desktop 1440×900 and iPhone 13 emulation, zh/ko/en, light/dark, night, route, bottom sheet; no console errors. Not tested on a real phone.

## v1.4 (2026-12-03)

Joey's feedback on the live v1.3: the info panel and the 3D view should be resizable, scrolling the info panel must not move the 3D view, the language should follow the browser, and tapping Sol-i should tell you where you are.

- **Desktop layout** (≥900 px wide and ≥620 px tall): the page no longer scrolls; the 3D view fills the height and the info panel scrolls on its own. A drag handle (`#split`, role separator) between them sets `--side-w` (300 px to 55% of the window, max 760 px), with arrow keys, Home/End, double-click to reset; the width is kept in localStorage `wsu3d-side`. Choosing a building scrolls the panel back to the card. Lower windows keep the old sticky panel; phones are unchanged.
- **Language**: the browser language decides (zh/ko/en, anything else English). A language picked by hand is kept only for the current visit (sessionStorage); the old permanent setting is removed on load. `?lang=` still overrides.
- **Sol-i**: tapping Sol-i asks for location once (`soliWhere`, `soliTell`) and says which campus you are on, the building you are in or the nearest one with distance and direction, two more nearby buildings, the nearest gate, and the accuracy if worse than 40 m, with a button to open that building. The camera flies to you and Sol-i walks to you on campus. Off campus over 4 km it gives the distance; without permission it says how to allow it.
- Tests: Playwright (SwiftShader) at 1440×900 (ko), 1280×720 (zh-TW → 中文), iPhone 13 (fr → English) with a simulated location on the West Campus; drag handle, independent panel scroll and Sol-i answer checked. No page errors.

## v1.5 (2026-12-03)

Joey asked for Sol-i campus directions (Sol-i stays beside you, you ask "where do I go for …" or "how do I get to W…"), night scenes that change with the season like the day, and a holiday scene for each month.

- **Ask Sol-i** (`openAsk`, `askRun`, `askFind`): tapping Sol-i opens a panel with a text box and quick questions (where am I, walk with me, visa, cafeteria, library, dorm, ATM). Matching is keywords only, no AI and no server: building numbers (W13, E3, 06, JCFS), building names in three languages, a synonym table (`SYN`) that maps common tasks to the office names already in the floor guide, and a search over the floor guide, offices, majors and amenities (`IDX`). Nothing is added that is not already in the page data; unknown questions get "I don't know yet".
- **Directions** (`navTo`, `drawNav`, `onNavPos`): a green dashed line on the walking grid from your location (if you are on or near campus) or from Sol-i, with distance and walking minutes (75 m/min) and the floor when known. "Walk with me" keeps location on; Sol-i stays beside you, leads along the route, the route updates as you move, and Sol-i says when you arrive (within about 15 m).
- **Night by season** (`NS`): sky, ground, light colours and moon tint differ per season (moonlit snow in winter, warm autumn, lilac spring, deep blue summer with fireflies). A moon sprite shows at night.
- **Holidays** (`FESTS`, `festOn`, `festBuild`, `festStep`, button `#bFest`, `?fest=`): New Year (fireworks), Lunar New Year (red lanterns, fireworks), March 1 / Aug 15 / Oct 3 / Oct 9 (red-white-blue banners on campus lamp posts; the national flag itself is not drawn), cherry blossoms (more petals, pink lights), Buddha's Birthday (lotus lanterns), Chuseok (big moon, warm lanterns), Halloween (pumpkin lanterns), Christmas (trees on both campuses, string lights), year's end (fireworks). Lunar dates 2025–2028 from the KASI calendar (via kholidayz.com). June, July and November have no fixed holiday scene. Auto by date; the button cycles auto → each holiday → off. Sol-i greets you on the day.
- Tests: Playwright (SwiftShader) with a simulated location: visa, W13, "where can I eat", unknown term; holiday scenes at night (Christmas, Buddha's Birthday, Halloween, Chuseok, New Year) and a national-day banner by day; iPhone 13 panel. No page errors.

## v1.6 (2026-12-03)

Joey said the holiday scenes were hard to notice, wanted season/view/holiday switches as collapsible lists showing every option and the current one, asked to check every building's entrance direction (W3's main door faces into campus), said the West Gate was hidden behind buildings, and asked to mark the East Gate as the main gate with the school name.

- **Scene menu** (`#scene`, `renderScene`, button `#bScene`): one glass panel with collapsible groups for view (West / East / Full), season, time (day / night), holiday (auto with today's holiday, each holiday with its date, off) and falling effects. The selected option is highlighted and shown on each group's summary line. The View button opens the same panel with the view group open. The old cycle buttons are kept hidden.
- **Holidays made more visible**: string lights hang between neighbouring campus lamp posts (`GARL`), with lanterns along them and a soft glow layer; a large sign above each campus shows the holiday name and greeting (`signTex`); Christmas always has snow; Halloween has a purple night sky; fireworks are more frequent and bigger.
- **Entrances** (`stopPt`): each building's door now prefers the side that faces the rest of its campus (average direction to the other buildings of the same campus), so doors no longer face the outer street. W3's door now faces into campus (south, toward the car park). Positions still come from OSM footprints; a door that is still wrong can be fixed per building.
- **West Gate visible** (`focus`): gates are viewed from above and outside the campus, so the gate is no longer behind buildings.
- **East Gate = main gate**: renamed 东门（正门）/ 동문(정문) / East Gate (Main Gate) with label 正门 / 정문 / Main. A name stone beside the gate shows 우송대학교 and WOOSONG UNIVERSITY with the logo-colour bar. The design is generic (official name and colours); the real stone's shape was not checked against a photo.
- Tests: Playwright (SwiftShader): scene menu on desktop and iPhone 13, view switch from the menu, Christmas by day and night, Buddha's Birthday at night, West Gate and W3 views, East Gate name stone in Korean. No page errors.

## v1.7 (2026-12-03)

Joey's feedback on v1.6: the sports ground looked gone, day/night should follow the clock with an easy manual switch, only the holiday choice should be a collapsible list, the Christmas tree cut into buildings, and Sol-i should walk with you by default like a friend and react when tapped instead of opening the question box at once.

- **Sports ground**: the floating holiday sign from v1.6 sat right over the West Campus field. The 3D sign is removed; the holiday name and greeting now show as a coloured badge at the top of the 3D view (`#festTag`), so nothing covers the map.
- **Day and night** (`SUN`, `isDark`): night is chosen from the visitor's clock using approximate Daejeon sunrise and sunset for each month, and rechecked every minute. The ☀ Day / ☾ Night button is back on the toolbar; tapping it switches by hand (then the clock no longer overrides it).
- **Buttons**: View cycles West / East / Full again, Season and Effects are back under More, and only the Holiday button opens a list (`#scene`, holiday only).
- **No overlaps** (`clearAt`, `SPORTP`): the Christmas tree is placed at the nearest spot on campus at least 5.5 units from any building and off the sports grounds; string lights only hang between lamps when the line between them does not pass through or next to a building.
- **Sol-i as a walking friend**: "walk with me" is on by default. If the visitor already allowed location for the site, location starts by itself and Sol-i follows beside them; otherwise it starts when they turn location on. Tapping Sol-i makes it hop or spin and say a short line (`soliTap`, `TAPL`); tapping again within 4 seconds opens the ask panel.
- Tests: Playwright (SwiftShader): Christmas by day and night on both campuses, holiday list on desktop and iPhone 13, day/night button, simulated location on campus (Sol-i follows), single and double tap on Sol-i. No page errors.

## v1.8 (2026-12-03)

Joey's feedback on v1.7: drop Buddha's Birthday and National Foundation Day; make Hangul Day, Chuseok and Halloween feel like the holiday across the whole scene; remove the Tour and Arrival-route buttons (Sol-i moved too fast and the camera had to be moved by hand) and instead give two fixed routes in Sol-i's questions, from the bus terminal and from Daejeon Station; make the phone layout easier to use.

- **Holidays**: Buddha's Birthday and National Foundation Day removed. Holiday mood (`FTINT`) shifts the sky, light and fog toward the holiday colours by day and night: Halloween violet with orange sun, Chuseok golden, Hangul Day clear blue. New decorations: floating Hangul letters in the logo colours (Hangul Day), bats circling both campuses and bigger pumpkins (Halloween), rising sky lanterns and the moon showing by day (Chuseok).
- **Routes** (`startRoute(k)`, `ROUTE_ST`, `routeTerminal()`): the Tour and Arrival-route buttons are gone. Sol-i's question panel has two fixed routes, also found by typing (客运站 / 터미널 / terminal, 大田站 / 대전역 / Daejeon Station):
  - From Daejeon Complex Terminal: bus 102 to the Woosong Univ. West Campus stop (East Gate entrance), East Gate (main gate), W7, W16, W3.
  - From Daejeon Station: Line 1 one stop to Daedong Station, South Gate, W16, W7, W1, W3 (the earlier arrival route).
  - Sol-i starts at the first stop, walks at about a third of the old speed, and the camera follows from above by itself. A few seconds after Sol-i arrives the next step starts (paused while you move the camera); Previous, Next and Exit buttons stay in the card.
  - The bus 102 and stop name come from the page's existing transit card; Rome2Rio suggests bus 201 plus Line 1 as another option. Stop names should be checked by the admissions team.
- **Phone layout**: shorter header (subtitle hidden), larger 3D view (nearly full screen height), smaller holiday badge that hides during a route, larger buttons in the question and holiday panels, and the route camera sits higher so Sol-i stays above the bottom sheet.
- Tests: Playwright (SwiftShader): both routes on desktop and iPhone 13, Hangul Day / Chuseok / Halloween by day, Halloween close-up with bats and pumpkins. No page errors.

## v1.11 (2026-12-03)

Joey's feedback on v1.10: jack-o'-lanterns should flicker; tapping a pumpkin or a gift should burst open in front of the visitor before the wish (the caption in the top-left was easy to miss); visitors don't know they can tap, so Sol-i should hint; holidays should switch on by date (all of December is Christmas, Halloween from the day after Hangeul Day to 1 November).

- **Flicker**: jack-o'-lantern faces glow by day too and flicker like candles (mixed sine waves with an occasional dip); steady with reduced motion.
- **Surprise in the middle of the screen**: a light ring, the line's emoji popping up large, and 34 confetti pieces, then a glass card with Sol-i and the line, and an OK button. Closes on tap or after 6.5 s.
- **Sol-i's hint**: while Halloween or Christmas is on and nothing has been tapped, a pulsing pill above the toolbar invites the visitor (in their language). Tapping it flies the camera to the nearest pumpkin or gift from a spot with a clear line of sight, the prop hops, and Sol-i says "This one! Tap it". The nearest prop also hops every ~4 s until the first tap.
- **Dates**: Halloween 10 Oct to 1 Nov, Christmas 1 to 31 Dec. Year-end (fireworks) is still in the holiday list but no longer switches on by itself.
- Code: `surprise`, `festHint`, `propSet`, `nearestProp`, `#surp`, `#fhint`, `userData.flick`.
- Tests: Playwright (SwiftShader), desktop and iPhone 13: hint pill, fly to a gift and to a pumpkin, surprise card centred on phone, automatic dates (30 Dec and 1 Dec: Christmas; 10 Oct and 1 Nov: Halloween; 2 Nov: none; 9 Oct: Hangeul Day). No page errors.

## v1.10 (2026-12-03)

Joey's feedback on v1.9: Korea doesn't hang lanterns for Seollal, and the lantern sentence should go; nicer jack-o'-lanterns that do something when tapped; gift boxes at Christmas; fireworks and Santa's sleigh should be visible without zooming out.

- **Seollal**: no lanterns. The greeting no longer mentions them (zh 春节快乐！新的一年万事如意！, ko 새해 복 많이 받으세요!, en Happy Lunar New Year!). Warm string lights and fireworks stay.
- **Jack-o'-lanterns**: ribbed pumpkin shape with a stem and a carved face (eyes, nose, jagged mouth) that glows at night. Lamp-side and scattered pumpkins are one tappable set.
- **Tap a pumpkin or a gift**: it hops and spins, sparkles burst out, and Sol-i says a random line in the caption (8 Halloween lines, 8 Christmas wishes, in three languages; never the same line twice in a row). Holiday greetings now tell visitors to tap.
- **Gift boxes at Christmas**: 9 around each tree plus about 34 across both campuses, in six colours with ribbons and a bow.
- **Fireworks and sleigh follow the view**: bursts are placed in the upper part of the current view at a depth that follows the zoom; the sleigh crosses the current view every ~12 s. Both draw over buildings so they are not hidden. Daytime fireworks use normal blending so colours show on snow and bright sky.
- Code: `FLINES`, `tapSet`, `festTap`, `festPop`, `pumpMats`, `giftGeo`; picking checks holiday props before buildings.
- Tests: Playwright (SwiftShader), desktop and iPhone 13: close-up pumpkin at night and day, tap line in caption, gifts at night and day, sleigh in a close view, New Year fireworks in a close view at night, Seollal fireworks by day. No page errors.

## v1.9 (2026-12-03)

Joey's feedback on v1.8 (iPad screenshot): the route line and Sol-i went straight through the East Gate name stone, and the ways to arrive were incomplete (Daedong Station Exit 7 has buses; taxis from the terminal).

- **Name stone is solid**: its footprint (plus a margin) is added to the building outlines and the walking grid is rebuilt, so routes, Sol-i and "walk with me" go around it. Checked: neither route's line enters any building outline or the stone.
- **Ways to arrive** (`opts` on the first step, `.ways` in the route card):
  - From Daejeon Station: Line 1 one stop to Daedong (Woosong Univ.), Exit 7; walk to the South Gate (minutes computed on the path grid, about 10); bus 102 or 311 from the "대동역7번출구" stop (stop list from Namuwiki, stop 11210 serves 102, 311, 605, 608) to the Woosong Univ. West Campus stop; taxi from the East Plaza stand.
  - From Daejeon Complex Terminal: bus 102; taxi (about 3 km, around 10 min depending on traffic); bus + Line 1 via Daejeon Station (about 40 min, Rome2Rio); walk (about 3 km, around 35 min, Rome2Rio).
  - Bus numbers and the get-off stop are marked "to be checked by Admissions".
- Tests: Playwright (SwiftShader): both routes' cards, route-line check against building outlines and the stone. No page errors.

Joey's second round on v1.9 (holidays):

- Removed Samiljeol (삼일절), Liberation Day (광복절) and the cherry-blossom season from the holiday list. The list is now: Auto, New Year, Seollal, Chuseok, Hangeul Day, Halloween, Christmas, Year-end, None.
- Removed the floating holiday badge at the top of the view (`#festTag` stays hidden).
- Christmas: Santa on a sleigh with two reindeer flies a slow circle over each campus (canvas-drawn sprite, faces its direction of travel, sparkle trail).
- Halloween: up to 120 pumpkins scattered on open campus ground (`pumpField`, instanced, kept off buildings and paths with `clearAt`).
- Fireworks: about twice as many (buffer 3200 particles, 180 per burst, shorter interval, 40% double bursts).
- Tests: screenshots of Christmas at night, Halloween, New Year and the holiday menu. No page errors.

## v1.12 (2026-12-04) — West Campus on the new models

Joey approved putting the new models live directly (2026-12-04, project thread). Registration: docs/WEB_v1.12.md.

- **21 West Campus buildings now come from the Blender pipeline**: W1–W19 (W3 includes 청운2숙), 03, 04, loaded from `assets/3d/<id>/` (Draco GLB + WebP baked day/night lightmaps). The page first shows the v1 scene as before, then swaps each building when its files arrive; if a file fails, that building keeps its v1 model.
- Placement: model space is campus metres (same origin as `GEO`), so each model goes into the building's group with scale `S` on the pad height `b.base`.
- Light: materials become `MeshBasicMaterial` with the lightmap, so the live sun and sky do not light them twice; they still cast live shadows. Window glow uses the GLB emissive map and follows v1's night fade. A faint moonlight floor (`GLB_AMB`) keeps roofs from going pure black at night. Day/night swaps the lightmap; the other one loads only when first needed.
- Phones and ≤4-core devices load the 1024 px lightmaps, others 2048 px. Collision meshes are not loaded; routes still use the v1 walking grid.
- Picking, hover, filter dimming and labels work on the new models (`pick`, `sides`).
- Not carried over from v1: snow on roofs in winter for these 21 buildings; the W7 colonnade, W19 courtyard and other details are whatever the GLBs contain.
- Code: `GLB_IDS`, `bakedMat`, `glbLoad`, `glbMode`, `glbLook`, `glbStart`; stats in `window.__wsuGLB` and the console.
- Tests (Playwright, SwiftShader): desktop 1280×800 and Pixel 7 emulation, day and night, W13 and W7 close-ups against v1; all 21 loaded, no page errors. Real-phone fps not measured.

## v1.13 (2026-12-04) — Sol-i routes on the new models

Joey chose to keep the two existing arrival routes (Daejeon Station, Daejeon Complex Terminal) and only fix clipping on the new models. No route text changed.

- Checked both routes step by step on the new models (Pixel 7 emulation, with and without reduced motion): the walking line and Sol-i stay clear of the 21 new buildings, which use the same OSM footprints as v1.
- Sol-i camera obstacles now follow the loaded model: building top = model top (most new models are 0.1–0.25 units taller than v1, W13 and W19 lower), and where the model stands out of the footprint (W7 colonnade 2.0 units, W13 core 0.35) the obstacle is the convex hull of the model's plan (`glbFit`, `b.camPoly`). Labels use the new height too.
- Not changed: Sol-i's walking grid still uses footprints, so Sol-i may brush the W7 colonnade columns as in v1; the route camera (30 units up on phones) is above every building.
- Tests: Playwright (SwiftShader), both routes, no page errors. Street-level motion not judged at real frame rate.
