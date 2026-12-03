# Development Plan

Project: WOOSONG_3D_CAMPUS
Status: V1_5_LIVE_PENDING_ACCEPTANCE

## Done

1. v1 (2026-11-16) — real-geometry scene, building cards, majors, floor guide, arrival route, Sol-i tour, seasons, night, GPS, bus tips, zh/ko/en. Frozen as the first version by Joey.
2. v1.1 (2026-11-16) — W13 sign corrected from the official photo, night lighting fixed, facade styles checked against official photos, Sol-i view in tour and route.

3. v1.2 (2026-11-16) — Sol-i clearance, west gate, W3 door, effects switch.
4. v1.3 (2026-12-03) — terrain and Kakao-checked positions, Woosong-colour liquid-glass UI, phone layout, pixel-art Sol-i, WebP photos.
5. v1.4 (2026-12-03) — resizable desktop layout with independent panel scroll, browser language, Sol-i tells you where you are.
6. v1.5 (2026-12-03) — ask Sol-i with walking directions, night by season, holiday scenes.
7. v1.6 (2026-12-03) — scene menu with collapsible lists, stronger holiday scenes, entrances facing campus, visible West Gate, East Gate main-gate name stone.
8. v1.7 (2026-12-03) — sports ground uncovered, day/night by clock with a toolbar switch, holiday-only list, decorations clear of buildings, Sol-i walks with you and reacts to taps.
9. v1.8 (2026-12-03) — holiday moods (Hangul Day, Chuseok, Halloween), two fixed routes in Sol-i's questions instead of Tour/Arrival buttons, phone layout.
10. v1.9 (2026-12-03) — routes walk around the name stone; route cards list bus, metro, taxi and walking options. Holidays: removed Samiljeol, Liberation Day and cherry blossoms; no top badge; Santa's sleigh at Christmas, pumpkins at Halloween, more fireworks.
11. v1.10 (2026-12-03) — Seollal without lanterns; carved jack-o'-lanterns and Christmas gift boxes that react when tapped; fireworks and sleigh appear in close views.
12. v1.11 (2026-12-03) — flickering jack-o'-lanterns, a surprise burst in the middle of the screen, Sol-i's tap hint, Halloween and Christmas switch on by date.

## Next (Joey decides order)

1. Real-phone test of v1.1 (frame rate, Sol-i view, GPS).
2. Calibrate W7, W13, W19 and the W13 core position with 6–10 on-site photos.
3. Link the floor guide to section views.
4. "Navigate from my location".
5. Live bus arrivals (Daejeon open API).
6. Split photos and map data into external files for caching.

Each upgrade: update docs/DEVELOPMENT_LOG.md and HANDOFF.md, push to `main`, then update the Mission Control catalog record (see docs/MC_SYNC.md).
