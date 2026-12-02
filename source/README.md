# Source of The Web Within II (build 17)

The code that builds the app in the folder above. The raw datasets are **not** in this repository (many are large and
carry their own licences); `datasets/DATASETS.md` lists every one with its source, `datasets/datasets.tsv` gives the
download addresses, `datasets/get_everything.sh` fetches them (it is written for a folder laid out like the project's
own `Cosmic_Web/`, with `data/`, `papers/` and `scripts/`), and `datasets/READING_LIST.md` lists the papers.

```
web-within/      the twelve-world zoom
  src/           engine.js (camera, worlds 1-12, hand-overs), shell, about sheet, manifest,
                 ssx.js / mwx.js (hosts for the two engines), ss_embed.js / mw_embed.js (generated, see below)
  build/         build4.py (src -> one page), app5.py (page -> installable app with service worker),
                 deploy_app.sh, and the data-preparation scripts of each world (cf4_*.py Laniakea flows,
                 blr4*.py Earth/Bengaluru, iisc4.py, person10.py, eye10.py, cells11.py, sky4.py, planets4.py, ...)
  test/          headless checks (Playwright + SwiftShader)
milky-way/       World 4 engine (also a page of its own: ../milky-way/)
  prep/          stage1-3.py: ESA/Gaia face-on map -> 3-D light, dust and birth maps (maps/mw_*.webp)
  src/           01_core ... 13_boot.js + shell.html + sheet.html; build.py -> out/, build_embed.py -> web-within/src/mw_embed.js
solar-system/    Worlds 6-7 engine (also a page of its own: ../solar-system/)
  fetch/, prep/  mission maps, ephemerides and catalogues -> textures, virtual-texture blocks, JSON
  src/           00-09_*.js + shell/sheet; build.py -> out/, build_embed.py -> web-within/src/ss_embed.js
```

**Build order.** `solar-system/build_embed.py` and `milky-way/build_embed.py` (engine modules), then
`web-within/build/build4.py` (the page), then `web-within/build/app5.py` (the app). The scripts were written for the
workspace they ran in and use its absolute paths (`/home/claude/zoom`, `/home/claude/galaxy`, `/home/claude/solar`);
change those at the top of each script to run them elsewhere.

**Requirements.** Python 3.11+ with numpy, scipy, Pillow, opencv-python (prep only); Node 18+ with Playwright for the tests.
