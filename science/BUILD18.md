# Build 18 (13 December 2026): what changed, and the evidence for each change

Approved by Abhishek Choudhary in chat on 13 December 2026, 14:48 IST, decision D8 ("Send the Sgr A* work … to `main`
as Build 18": "Yes do it"). Build 18 is the `research` branch as of that day: the site changes made since Build 17
(`main` at cad9dde, 2 December 2026) under decisions D1-D5 and tasks W2-02, W3-04, W4-02, W4-04 to W4-08, plus the
black hole's own page. Every check named below is in `EVIDENCE.md` with its command, inputs, commit and numbers; failed
runs are kept there. Build 17 stays recoverable: `git checkout cad9dde`.

## What a visitor sees change

| Where | Change | Label | Evidence (latest verdict) | Decision or task |
|---|---|---|---|---|
| World 2, Laniakea | Every Cosmicflows-4 flow line is drawn: the 1,149 that start in one basin and end in another are grey and named as such | inferred (published reconstruction) | P2-CF4-MESH PASS, P2-CF4-FLOW PASS | D1, W2-02 |
| All worlds | One distance from the Sun to the Galactic centre, R0 = 8.277 kpc (GRAVITY 2022), from one constants file | observed | P2-R0 PASS (re-run on this build, 13 Dec) | D3, NUM-01 |
| World 4, Milky Way | The mass model refitted to the measured rotation curve at R0 = 8.277 kpc; its gas curves keep their sign; Oort B stays 5σ from Bovy (2017), as predicted before the fit and said in the Physics sheet | modelled | P2-MW-FIT FAIL on Oort B only (pre-registered expectation), P2-MW-FREQ PASS | D2, W4-02 |
| World 3, Local Group | The trails of 80 galaxies recomputed in the refitted Milky Way | modelled | P2-LG-POT PASS | W3-04 |
| World 4, Sgr A* | Light bends correctly beyond 80 gravitational radii (it went undeflected in Build 17) | simulated (general relativity) | P2-BH-RAY PASS | W4-04 |
| World 4, Sgr A* | Ray-traced in the Kerr metric (spin 0.94, inclination 150°) instead of Schwarzschild; the flow of Pu, Akiyama & Asada (2016), normalised to ALMA's 2.4 Jy, makes a 51.1 µas ring at the EHT's resolution (EHT: 51.8 ± 2.3) | modelled (time-averaged flow, not GRMHD) | P2-BH-KERR PASS, P2-BH-SUBK PASS, P2-BH-GPU PASS; the first, Keplerian flow failed (P2-BH-EHT FAIL) and is not used; W4-05-ENGINE INFO re-run on this build | W4-05, W4-06 |
| New page `sgr-a/` | Sgr A* on its own: up close, from Earth, at the EHT's resolution, the physics and every test; a thin disc that Sgr A* does not have, shown as "Thin disc (what if?)" in true colour with an inflow slider (Novikov-Thorne disc, Page-Thorne flux, CIE 1931 colour) | counterfactual (what if?), clearly labelled | P2-BH-DISC PASS (after one FAIL, kept), P2-BH-DISC-GPU PASS | W4-07, D8 |
| `sgr-a/` and World 4 | Stars behind the hole stay the old star field by default: the point-star method failed one pre-registered test by 0.13 px (S2). Point stars are available with `?pts=1` | modelled (statistical field), S-stars observed | P2-BH-STARS FAIL (S2), P2-BH-STARS-LEGACY INFO | W4-08, D7 (Abhishek's choice pending) |
| World 6, Solar System | The moon card says how accurate the moons are against JPL Horizons and that far from 24 Nov 2026 they drift (mean elements) | observed comparison | P2-MOON-24 INFO, P2-MOON-NEW INFO | D4, W6-02 |
| World 12, neurons | Every drawn cell names the NeuroMorpho.Org reconstruction it comes from (source id, archive, scale, mirroring) | observed (reconstructions) | P2-NEURON PASS | D5, BIO-01 |
| Milky Way Physics sheet | Points to the black hole's page; evidence "in the repository" (was "on the research branch") | - | - | D8 |
| Repository | `science/`: charter, checks, evidence, decisions, pre-registrations, plans | - | - | charter |

## Not in Build 18 (on purpose)

- The fitted moons (P2-MOON-FIT PASS): 48 MB of Chebyshev coefficients are too large for a page (W6-05 open). The
  engine keeps its mean elements and says how accurate they are.
- Point stars as the default, until Abhishek decides (D7).
- The thin disc inside the Milky Way engine: it is a counterfactual, so it lives on the black hole's own page.
- Pilot B, the CMB layer (FEAT-01), the Sun's corona from MHD (SUN-09): work in progress on `research`.

## How the build was made and checked

- The engine pages carry the source files verbatim, so the sheet change was written into the built files with
  `source/sgra/patch_engine.py` (each target holds the old text exactly once; SHA-256 before and after printed). The
  engines' own build still needs the old workspace: REP-01 is open.
- `sgr-a/index.html` is `python3 source/sgra/web/build.py sgr-a --site "Build 18"`: the research page byte for byte
  except its title, tag, a link back to The Web Within, the site's icons and one sentence about where the evidence is.
- The app's file table (sw.js and the "Save for offline" panel in index.html) was stale for milky-way/index.html since
  W4-05; `source/web-within/build/refresh_tables.py --version 18.0` recomputes it from the repository (604 files,
  387.3 MB), so installed copies fetch exactly the files that changed.
- Before the push: P2-R0 re-run (PASS); W4-05-ENGINE re-run on the built Milky Way page (six views, page errors
  recorded); the research-build smoke test (`source/web-within/test/research18.js`: Worlds 2, 3, 4 with its engine, 6
  with its engine, both stand-alone engines); and a smoke test of `sgr-a/` (default and thin-disc views, no page
  errors, links and icons resolve). Their outputs are listed below once run.

## Results of the pre-push tests

Run on 13 December 2026 between 15:10 and 15:26 IST (the evidence files' and commit 3fc3010's own times), headless Chromium with SwiftShader (no real GPU), on the built files:

| Test | Result |
|---|---|
| P2-R0 | PASS: R0 = 8.277 kpc in 11 consumers, all agree; 57 files scanned, 8 documented exceptions, 0 undocumented |
| W4-05-ENGINE | INFO: six views of the built Milky Way page (Sgr A*, the S-stars, the nuclear cluster, the Galactic centre, face-on, the bar), 0 page errors |
| `sgr-a/` smoke test | default and thin-disc views render, 0 page errors, 0 failed requests; the tag reads "Build 18"; the link back to The Web Within and the icons resolve (HTTP 200) |
| Research smoke test (`research18.js`) | World 2: 4,586 lines + the Local Group's, coded by basin, R0 8.277, the World 2 to 3 door at the Galactic centre; Worlds 2 and 3 render; World 4 hands over to the Milky Way engine and back; World 6 runs in the Solar System engine; both stand-alone engines load. Only failures: Google Fonts (403 from the test machine's network, not from the site) |
| Sheets (opened by the test) | Solar System: the "Moon accuracy" row is there; Milky Way Physics sheet: R0 8.277, the Kerr text and the link to `sgr-a/` are there; 0 page errors |

Not tested here: a real GPU, phones and iPads (the pages were tested at phone size on 4 December, W4-05-PHONE). After
the push: the live site is loaded once more from GitHub Pages (below).

**Live, 13 December 2026, checked before 15:28 IST** (commit 42dc3df at 15:28:04 IST records it; fetched from the IISc GPU workstation, outside the build machine): `sw.js`
reports version 18.0; `sgr-a/` is served with the title "Sgr A* · The Web Within II" and the tag "Build 18";
`milky-way/` holds the link "Sgr A* on its own"; the main page is served (HTTP 200 for all four).

*Times corrected on 2026-12-13 15:51 IST: the first version of this file gave 15:30 and 15:33 IST, typed from an estimate rather than read from a clock. The times above are the evidence files' and the commits' own.*
