# Findings of the first verification round (3 December 2026)

The Phase II checks asked for by the audit of Build 17, run independently on the Build 17 inputs (`baseline`) and,
where something was fixed, on the research branch (`research`). Numbers are from `EVIDENCE.md`; each line there names
the command, inputs and commit. Nothing below has been deployed to the live site.

## World 2: the Cosmicflows-4 basins and flow lines

**Verified.** The six basin surfaces (Laniakea, Apus, Hercules, Lepus, Perseus-Pisces, Shapley) are each one closed,
manifold surface of genus 0, and the shipped file reproduces the build to within its 0.05 Mpc packing. The basins'
voxel volumes reproduce the published table (Laniakea 1.95 vs 1.9 × 10⁶ (Mpc/h)³; Apus 9.52 vs 9.5; Shapley 7.91 vs
7.9). The flow-line file holds 3,437 lines plus the Local Group's line, 3,438 in all, and 37,004 vertices, as the
audit reported; the rebuild keeps exactly the same 3,437 lines. Step-size halving or doubling changes the end basin of
0.02-0.05% of lines: the integration has converged.

**Found.**
- The watershed basins are fragmented in the data (Laniakea in 21 face-connected pieces, the largest holding 99.3% of
  its cells). The smoothing keeps one envelope and drops the outlying fragments. The displayed envelopes hold 3-10.5%
  less volume than the basins' cells (Laniakea 0.895 of its voxel volume; Jaccard overlap 0.90-0.98) and sit a median
  1.2-3.1 Mpc inside the cell boundary, which is within the grid's half-cell resolution of 5.7 Mpc.
- The flow lines shown are a selection. A line is kept only if it ends in the basin it starts in, which hides 1,149 of
  the 4,586 lines that start in the six basins (25%). For Apus the field and the basin disagree outright: 852 of 962
  lines (89%) flow into Shapley. 19% of Laniakea's lines also leave it, mostly for Shapley. 132 kept lines leave their
  basin and come back.
- This is not an indexing error: the grid order the build uses agrees best (75% of lines end in their own basin,
  against 16% for the transposed order). The newer CF4++ mean field agrees about as well overall (73%) and even less
  for Apus. The basins (128³ grid) and the velocity field (64³ grid) are different products of the reconstruction.
  This fits the published finding that basin membership in the local Universe is uncertain and that Shapley's pull
  competes with Laniakea's (Valade et al. 2024, Nature Astronomy).

**Decision needed.** Show the hidden lines (in a neutral colour, labelled as lines that end in a different basin) so
World 2 shows the disagreement instead of hiding it.

## World 4: the Milky Way mass model

**Verified.** The model reproduces its shipped table exactly. The Oort constants and epicyclic frequency computed with
independent formulae (A = (v/R − dv/dR)/2, B = −(v/R + dv/dR)/2, κ² = −4B(A − B)) agree with the code's own
definitions to 0.11% from 0.5 to 30 kpc; halving the radial resolution changes A and B by less than 10⁻⁴ km/s/kpc.

**Found and fixed.** The gas discs have a central hole, so inside their rings they pull outward (v_c² < 0 for HI inside
4.5 kpc and H₂ inside 4.0 kpc). The exported component curves were clipped at zero, losing that sign; the total was
always computed correctly (rebuilding it from the clipped parts would have been 1.2 km/s too high at 2.5 kpc). The
table now keeps the sign and the rotation-curve plot shows −50 to 300 km/s.

**Found, open.**
- At the Sun the model's rotation curve is flat (dv/dR = 0.00 km/s/kpc), while measurements show a gentle decline
  (−1.7 ± 0.1 stat ± 0.46 syst km/s/kpc, Eilers et al. 2019; −1.83 ± 0.02 ± 0.07, Zhou et al. 2023). Its Oort
  constants are A = 14.20 and B = −14.20 km/s/kpc, 2.7σ and 5.8σ from Bovy (2017)'s 15.3 ± 0.4 and −11.9 ± 0.4
  (Horta et al. 2026 find B = −11.9 as well). The slope and B are the real tensions. v_c(R0) = 233.2 km/s is not one:
  it lies inside the 2-5% systematic uncertainty Eilers et al. give for their 229.0 km/s and matches Zhou et al.'s
  234.0 ± 1.4 km/s. (An earlier draft of this note compared it with the statistical error alone; corrected.) Refit, or
  label the model.
- Three different distances of the Sun from the Galactic centre are in use: 8.21 kpc (mass model), 8.15 kpc (map,
  particles and The Web Within's World 4) and 8.277 kpc (S-star orbits, GRAVITY 2022). Proposal: one declared value,
  GRAVITY's 8.277 ± 0.009 (stat) kpc, systematic about ±0.03 kpc, everywhere.

Both points were decided on 3 December (D2: refit; D3: R0 = 8.277 kpc everywhere); see the second round below.

## World 6: moons

**Reproduced.** The 24 existing comparisons with JPL Horizons (12 moons, a year before and six months after the scene):
median orbital-phase error 0.24°, worst 0.69° (Miranda). The large kilometre errors of Himalia and S/2004 S 31 (up to
222,000 km) are under 0.7° because their orbits are huge.
**Measured at independent epochs** (264 Horizons vectors, every 5 years 2000-2040 and every 5 days within ±30 days
of the scene, downloaded on the Mac by `get_everything.sh`). Inside the scene window every moon is within 0.8° of
Horizons except Enceladus, up to 1.8°, more than its own error over decades: cause not yet found. Over decades the
mean-element orbits drift: Mimas by up to 64° (in 2000), Himalia 53°, S/2004 S 31 14°, Phobos 12°, Triton 7°,
Hydra 5°; Titan, Iapetus, Charon and Nereid stay within 1.3° for the whole 40 years. Mimas's drift is what one
expects from the libration of its longitude in the Mimas-Tethys resonance (period 70.6 years, amplitude 43.6°;
Noyelles et al. 2011, arXiv:1109.4867), which fixed mean elements cannot follow: a likely cause, not yet tested. The engine runs time at up to a
year per second in either direction with no warning, so those errors are about 25 seconds away from the opening view.
No tolerance was declared in advance, so the verdict is INFO.

**Decided** (task W6-02; this note first called it W6-03, which is the texture-registration task). Abhishek chose a
tolerance, a valid date range, labels outside it and fits to Horizons (decision D4); see the second round below.

## Worlds 10-11: where stars land on the retina

**Verified.** A ray trace of the same wide-angle model eye the page renders (Escudero-Sanz & Navarro 1999) gives
0.2877 mm per degree near the axis; the build uses 0.2903 (+0.9%). The linear mapping drifts to +3.7% (0.47 mm) at 45°,
the widest field drawn. Pupil, aberration and resolution benchmarks are still open.

## World 12: neurons

**Found and fixed.** The 689 drawn cells could not be traced individually to the 183 NeuroMorpho.Org reconstructions
they come from. Each cell now carries its source id, name, archive, applied scale and mirroring (350 are mirrored);
the rendered data are byte-for-byte unchanged. Four passages of the page mention synapses or wiring; they describe
cited studies, not the drawn cells, and are listed in the evidence for a human check. No connectivity is modelled.

## Second round: decisions D1-D6 applied on the research branch (3 December 2026)

Abhishek answered yes to all six proposals (`DECISIONS.md`). What changed, and what the checks found afterwards:

**World 2 (D1): every flow line shown.** All 4,586 lines seeded in the six basins are drawn: 3,437 that end in their
own basin keep its colour, 1,149 that end in another basin are grey, plus the Local Group's line (57,535 vertices). The
check P2-CF4-FLOW confirms every shipped line carries the code the rebuild gives it; the basin file is byte-for-byte
Build 17's. The page says what grey means: where the published basins and the velocity field disagree. Still open:
the smoothing of the envelopes drops outlying fragments (Laniakea's envelope holds 10% less volume than its voxels).

**One distance to the Galactic centre (D3).** A single file, `source/constants/galactic.json`, holds R0 = 8.277 ±
0.009 (stat) ± 0.033 (sys) kpc (GRAVITY 2022), the Sun's height of 20.8 pc, its peculiar motion (11.1, 12.24, 7.25)
km/s (Schönrich et al. 2010), and Sgr A*'s proper motion and mass. The mass model, both engines, The Web Within's frame
and doors, World 3's data and the Local Group orbits read it. Check P2-R0 (PASS): eleven consumers agree, and a scan of
56 source files finds eight R0-like numbers, each documented (McMillan's own 8.21 kpc, used only to reproduce his
model; the scales of two input maps; Build 17's frame in the script that moved World 3; a stale test of the v1 engine).
The first run of the check failed on that stale test; the failed run stays in the register. Two inputs keep their own
scale and are stretched about the centre: ESA's map (by 1.0094) and Reid et al.'s spiral arms (by 1.0156). Distances
measured by parallax do not scale that way, so positions near the Sun can be off by up to 0.9% and 1.6% of their
distance (limitation). World 3 had put the Sun at 8.15 kpc in the plane; its 1,071 Sun-relative objects were moved by
(0, −0.127, +0.021) kpc. The Local Group orbits now start from the Sun's total motion measured through Sgr A*'s proper
motion: V = 4.74047 × 6.411 × 8.277 = 251.6 km/s.

**Mass model refitted (D2).** The halo was refitted at R0 = 8.277 kpc with targets fixed before the fit
(`prereg/W4-02_refit.json`); 25 of 25 starting points converge to the same halo (ρ0 = 2.72 × 10⁷ M☉/kpc³, r_h = 9.88
kpc). Check P2-MW-FIT:

| target (fixed before the fit) | model | measured | verdict |
|---|---|---|---|
| T1 v_c(R0) | 239.31 km/s | 239.31 ± 2.32 (Sgr A* proper motion − solar motion) | pass |
| T2 slope 5-25 kpc | −1.83 km/s/kpc | −1.83 ± 0.07 (Zhou 2023); −1.7 ± 0.47 (Eilers 2019) | pass |
| T3 Oort A | 15.03 km/s/kpc | 15.3 ± 0.4 (Bovy 2017) | pass (−0.7σ) |
| T4 Oort B | −13.88 km/s/kpc | −11.9 ± 0.4 (Bovy 2017) | **fail (−5.0σ)** |

T4 fails as the pre-registration predicted. B = −(v/R + dv/dR)/2 is fixed once v_c(R0) and the slope are: about
−(28.9 − 1.2)/2 = −13.9. Bovy's A − B = 27.2 ± 0.6 km/s/kpc is the local angular speed, below the 28.9 km/s/kpc that
Sgr A*'s proper motion gives after removing the Sun's own motion; no axisymmetric model can match both. Bovy also
measured non-zero C and K, which an axisymmetric model has as zero. The Physics sheet says this. Derived, not fitted:
local dark-matter density 0.365 GeV/cm³, r200 = 192 kpc, M200 = 7.4 × 10¹¹ M☉.

**Moons (D4).** Tolerance 5.7 × 10⁻⁴ of the orbit's size (one pixel when an orbit fills a 4K screen; 0.033° of
phase) and valid range 2000-2050 TDB, fixed in `prereg/W6-02_moons.json` before the new method. The 187 Horizons
requests for 35 moons (about 1.5 GB) are in the download list. Until the fits replace the mean elements, the Solar System
page's credits state the measured accuracy. Puck appears twice in the moon list with different elements and is drawn
twice; the Horizons comparison will decide which entry is right.

**World 12 (D5)** is approved as it stands. **Pilot B (D6)** is approved with its pass marks; its pre-registration,
`pilot_B/PREREGISTRATION.md`, was frozen at commit 914c092 before any data were fitted (check P2-PILOTB-FREEZE).

**Found while doing this.**
- World 3's orbit potential gives v_c(R0) = 232.6 km/s, the refitted mass model 239.3 (new task W3-04).
- `data/w3.json` has no generator in the workspace (REP-01). It was moved by `build/w3_frame.py`, which records the
  frame it moved from and does nothing on a second run.
- `deploy_app.sh` would have deleted `science/` from the repository at the next deployment. It now keeps it and refuses
  to run without `APPROVED_BY_ABHISHEK=yes`; `build_research.sh` builds the research branch and never publishes.
- `test/extinction.js` tests the v1 engine, not the shipped one (MW-TEST-01).

**Tested in a browser** (headless, SwiftShader): the twelve-world page and both stand-alone engines load; World 2 draws
4,587 lines; the doors sit at the new Sun; the Milky Way engine takes over World 4 in 13 s; no errors other than the
blocked web fonts of the test machine.

## Third round: work done while the downloads wait (3 December 2026, morning)

**Sgr A*'s light bending was wrong far from the hole (task W4-04, fixed).** The engine's ray tracer was re-implemented
step for step in single precision and compared with the exact deflection in Schwarzschild spacetime, with tolerances
fixed first (`prereg/W4-04_raytrace.json`). The shadow edge was right (5.188 M against 3√3 M = 5.196 M, −0.16%) and so
was the strong bending near the hole, but rays were left straight outside 80 M: the bending was 14% short at 60 M, 83%
short at 80 M and missing beyond. Seen from more than about 30 M, background stars were therefore not lensed into the
Einstein ring they should form. The fix integrates each ray from max(80, 3b) M and adds the small remaining bending in
closed form, (2 − 3c + c³)/b with c = √(1 − b²/R²), which follows from the first-order orbit in the coordinates the
engine draws in and was checked against a numerical integration. A first attempt used the flat-space formula and
overshot by 5%; the check caught it (that FAIL stays in the register). Now: bending within 0.6% at 5.5 M and within 0.1%
from 7 M outwards, all below a pixel except near the photon ring. Check P2-BH-RAY: PASS.

**World 3's orbits now use World 4's Milky Way (task W3-04).** The orbits had their own Galaxy (v_c(R0) = 232.6 km/s,
halo 10¹² M☉). They now use the refitted mass model: its halo exactly and its stars and gas approximated by
Miyamoto-Nagai discs and a Hernquist bulge. The pre-registered one-disc version failed (circular speed off by 2.9%); with
the total mass fixed, positive-mass discs put too much mass far out. Amended, before the re-run, to three discs whose
masses may be negative (as Smith et al. 2015 do for exponential discs): circular speed within 0.2% on 1-30 kpc, density
non-negative everywhere tested, enclosed mass within 0.2% at 50-200 kpc. An independent integrator (DOP853) reproduces
81 of 82 paths within 1 kpc or 1%; Tucana III, which dives to 2 kpc from the centre, differs by 3 kpc. Check P2-LG-POT:
PASS. The lighter halo (M200 = 6.7 × 10¹¹ against 10¹²) changes the outer orbits: the LMC was 294 kpc away 2 Gyr ago,
not 196. That outer mass is extrapolated (the fit only sees the rotation curve inside 25 kpc); the About page says so.

**The moon fitter is ready, and the download list changed before the download (task W6-02).** The fitter
(`source/solar-system/moon_fit.py`) chooses segment length and polynomial degree from held-out samples. On synthetic
orbits from Phobos-like to Nereid-like it stays within 10% of the tolerance (check P2-MOON-FITTER: PASS). The tests showed
that orbits with e > 0.1 sampled every 1/24 of an orbit cannot reach the tolerance, so the Horizons requests for Himalia,
Phoebe, S/2004 S 31 (P/96), Hyperion (P/48) and Nereid (P/2048, e = 0.75) were made denser before anything was
downloaded. Storage for the fast inner moons is large (about 8 MB for Phobos over 50 years); compression is open.

**Pilot B: the closest competitor read in full.** Buhler et al. (2025) calibrate a skyglow model on 139 French sites but
hold out no station or year, report no error metric beyond a reduced chi-squared, and map six-year composites rather than
nights. The gap H1 tests is open against it. Their public site data could become a second test set (it would need an
amendment before the primary test).

## Fourth round: the moons fitted to JPL Horizons (3 December 2026, midday)

**27 of 30 moons fitted; the three that were not taught us some physics (task W6-02).** The 1.3 GB of Horizons vectors
were fitted with the pre-registered method (piecewise Chebyshev polynomials, segment length and degree chosen so the
error on held-out samples stays below 10% of the tolerance 5.7e-4 a). Phobos, Iapetus and Hydra could not meet that rule.
For Iapetus and Hydra the reason is physical: a position measured from a planet's centre also carries the planet's own
wobble about its system's centre of mass. Saturn's centre circles by 289 km every 15.95 days because of Titan, Pluto's by
2,131 km every 6.39 days because of Charon, and samples every 3.3 days (Iapetus) or 1.6 days (Hydra) follow these
poorly. Phobos simply needs denser samples at this margin. The explanation was then checked on an independent case:
S/2004 S 31 is sampled every 9 days, so its fit cannot follow Saturn's wobble either, and its errors at the validation
epochs do follow the wobble predicted from the Titan fit (correlation 0.97; removing it lowers the error from 294 to 74
km rms). Amendment 1 (`prereg/W6-02_amendment_1.json`), written and pushed to GitHub before any validation epoch was
compared, asks for denser data for the three moons, records that JPL's ephemeris for Janus and Epimetheus ends on
9 January 2050 (their request for 2044-2051 had been refused), ends each moon's window at its last sample, and fits across
the joins between downloads so no instant is extrapolated (the self-test gained a case with epochs inside those joins:
P2-MOON-FITTER, PASS, 6 of 6).

**First validation: every fitted moon tested so far is within its tolerance.** On the 198 existing independent epochs of
the 9 fitted moons that have them, the largest errors are 4.8% of the tolerance (Nereid), 3.7% (S/2004 S 31) and 3.4%
(Himalia); Charon is within 27 m. The Build 17 engine, on the same epochs, misses by 1.2 (Charon) to 1,878 (Mimas,
199,000 km) times the tolerance. The check P2-MOON-FIT stays BLOCKED, as designed, until the 200 random epochs per moon
(280 requests) and the three denser downloads arrive; only then can it pass. A first run of this check, made minutes
earlier with the same numbers but without the wobble diagnostic, was deleted before it was committed. That broke the
rule that every run is kept; it is recorded here instead.

**The fits are far too big for a web page.** 48 MB in float32 for 27 moons, mostly the fast inner ones (Amalthea 5.8 MB,
Despina 5.5 MB, Portia 4.5 MB, Galatea 4.4 MB). A compact form for the engine, validated on the same epochs, is the next
task (W6-05).

**The download script had saved Horizons error messages as data.** Horizons answers a refused request with a normal web
reply holding a text message, so the script stored it as if it were the file. It now requires the data block, keeps the
message beside the file as `.err` and asks again next time. The failures of the earlier runs were Horizons refusing long
URLs and Zenodo's page-size limit for anonymous searches, not the Gaia archive; 267 of 576 files are on the Mac and the
309 missing ones are all from this round's corrected requests.

**Plans updated with Abhishek's instructions.** Gravitational waves: a true-scale view with a scale bar, magnification
buttons and a magnifying-glass inset that enlarges part of the scene by a stated factor. Lensing: only real, detected
lenses, and the Sgr A* model beside the Event Horizon Telescope's image. The Sun: the field and corona computed by our
own MHD solver, built in seven tested stages from the equations (`plans/SUN_PLAN.md`, section 7), with Prantika Bhowmik
approached only when stages M1 to M4 pass. The Planck 2018 maps in `data/CMB/` are the right ones for the CMB feature.

## Fifth round: the moons validated, pilot B's data, and two leads from Abhishek (3 December 2026, afternoon)

**Every fitted moon passes; Io does not, on Astronomy Engine (W6-02).** With the denser Phobos, Iapetus and Hydra files
and Janus and Epimetheus to 2050, all 30 fitted moons meet the method rule, and on their 200 random validation epochs
plus the 264 existing ones every one is within its tolerance: the worst are Miranda (7.7% of its tolerance), Nereid
(6.8%), Phoebe (6.5%) and Hydra (6.4%); Phobos is at 0.4%. The engine draws the Moon and the four Galilean moons with
Astronomy Engine instead, and on the same kind of test Io misses by up to 1.19 times its tolerance (285 km against
240 km): a FAIL, recorded. Europa (0.59), Ganymede (0.49), Callisto (0.64) and the Moon (0.065, on 150 of its 200 epochs
so far) pass. Amendment 2, pushed before any new data, gives the four Galilean moons Horizons fits like the others, to be
validated on the same epochs, which no fit has used. The first run of this comparison was wrong in a different way: the
check computed those five moons with the mean-element function, not with Astronomy Engine as the engine does, and so
reported errors of up to 3,500 times the tolerance. The record is kept, and the harness (`checks/moon_engine.py`) now
calls Astronomy Engine exactly as `02_bodies.js` does. The fits take 59.5 MB in float32, so a compact form (W6-05) is
still needed before they can go into the page.

**Pilot B's test years are not on Zenodo.** The STARS4ALL Zenodo community holds the TESS-W network's monthly files only
from October 2016 to July 2020. Later months, including the pre-registered test years 2022-2025, are served as monthly
files per photometer (IDA format, ODbL 1.0) from a server at UCM whose address the STARS4ALL team gives on request. Until
it is obtained, H1 is blocked on data (NOV-03). The Zenodo files (5.3 GB) are now kept gzipped, because the Mac has 18 GB
free, and `get_pilot_b.sh` asks once, hidden, for the Earthdata token and keeps it in `~/.earthdata_token`, readable only
by Abhishek. The first run of the script had stopped before downloading anything because of the disk-space guard.

**The video on the Great Attractor (Dr. Blitz, 28 November 2026) agrees with World 2.** It says that the Local Group moves
at over 600 km/s relative to the expansion, that the Great Attractor is where Laniakea's flows converge (Tully et al.
2014), that the flow continues beyond it toward the Shapley Supercluster, that a 2024 study (Valade et al., Nature
Astronomy) finds Laniakea may be part of a larger Shapley basin, and that the Dipole Repeller pushes as much as Shapley
pulls (Hoffman et al. 2017). World 2 already draws the Cosmicflows-4 basins (Dupuy & Courtois 2023), marks the Dipole
Repeller, cites Valade et al. 2024, and shows that 19% of the flow lines that start in Laniakea leave it, mostly for
Shapley. Two things to add: the published numbers in its text (W2-05) and the dipole check P2-CMB-DIPOLE.

**God's Eye View cannot give World 8 its IISc detail.** The repository (MIT licence) is a CesiumJS globe that streams
live public feeds; its photorealistic cities are Google's 3D Tiles, which Google's terms forbid caching, storing or
rehosting, and which a private Claude page could not fetch anyway (it may load only its own files). It holds nothing
specific to IISc. What it points to is useful: open building heights (Google Open Buildings 2.5D Temporal, CC BY 4.0
or ODbL, covering South Asia; W8-03) and satellites crossing the IISc sky computed offline (W8-04), both behind rule 7.

## Sixth round: the moons pass, pilot B's data checked, and a roadmap (3 December 2026, evening)

**All 34 fitted moons pass (W6-02, P2-MOON-FIT PASS).** The four Galilean moons, fitted from Horizons under amendment 2,
are within 5.0% (Io), 6.2% (Europa), 4.4% (Ganymede) and 3.8% (Callisto) of their tolerances on their 200 random epochs;
on Astronomy Engine, Io had failed at 118%. The Moon, which stays on Astronomy Engine (amendment 2), is within 6.5% on
all 200 of its epochs. Across the 34 fits, 6,796 random epochs and the 264 existing ones, the worst is Miranda at 7.7%.
The 30 earlier fits came out byte-identical. The first run of the final check (14:08:56 UTC) printed "30/30 fitted
moons" because its summary used a count fixed before amendment 2; its numbers were right, and the corrected run
(14:09:46 UTC) is the one to read. Both stay in the register. Still to do for the moons: the compact form for the page
(W6-05), the UTC-to-TDB step in the engine (W6-01), and Abhishek's review.

**Pilot B's data so far are intact, and the stations are placed (P2-PILOTB-DATA, BLOCKED).** All 42 TESS-W monthly
files on Zenodo (October 2016 to July 2020) are identical, after decompression, to the md5 Zenodo publishes; the other
seven Zenodo records are STARS4ALL software and are not needed. Seventy files are frozen by SHA-256. Thirty-four of the
42 files carry each reading's latitude and longitude, and they give 211 stations: 200 photometers, ten of which moved
more than 1 km and count as new stations from the move, as pre-registered. Eighteen names never carry coordinates (0.56%
of 78.3 million readings). Only 42 of the 111 months from October 2016 to December 2025 are present: August 2017, August
2018, May and June 2020 are not on Zenodo, and everything after July 2020 must come from UCM (NOV-03). Before the VIIRS
download, two changes: the tiles within a few hundred km of every station, not only the tile holding it, and only the
layers and area the model needs, because 46 tiles over ten years may not fit in the 16 GB free on the Mac.

**Manticore and Gaia DR4.** The folder `Manticore_Maser_Field_Run` is a separate package (27-28 November) that fits five
maser galaxies for H0; its README records HTTP 503 from the Manticore server, so it holds no velocity cubes and its
numbers are synthetic tests. The Web Within needs those cubes only for W2-04. Stiskalek et al. (2026, arXiv:2601.08524)
already traced the Local Group's streamline through Manticore-Local: the convergence point moves from Virgo to
Hydra-Centaurus to Shapley as the smoothing grows, and the Great Attractor is not dynamically dominant. That narrows what
a Cosmicflows-4 against Manticore comparison could add. Gaia DR4 was released on 2 December 2026; it waits behind World
5's tests (rule 7).

**A roadmap with honest prospects.** A private document, "The Web Within - roadmap and honest prospects", sets out the
foundations, the research lines, the features, the publication strategy, who does what, the order of work and the data,
with an elegance, novelty and venue verdict for every item. Only pilot B has a plausible path to a high-impact journal,
and only if both of its hypotheses pass.

## Seventh round: Sgr A* rebuilt in the Kerr metric (3 December 2026, night)

Abhishek, 21:50 IST: the black hole is "nothing near to a black hole". Reproduced first (W4-05-BEFORE): a hard white
ring at a fixed screen radius, a disc of flat background round the hole, the gas as one smooth crescent with no photon
ring, star streaks everywhere; underneath, a non-spinning hole and a glow made up by hand (emissivity ∝ r^-3.6 times a
noise texture, an arbitrary gain, no absorption, no units). Tolerances for the replacement were fixed before any run
(`prereg/BH-K_kerr.json`).

**The geometry passes.** `source/sgra/kerr.py` integrates light rays from the Hamiltonian in Kerr-Schild coordinates.
A ray traced backward from the camera approaches the past horizon, which the usual (ingoing) coordinates do not cover,
so the rays are integrated in outgoing coordinates; a first version in ingoing coordinates showed the problem (rays
piled up at the horizon). P2-BH-KERR: the shadow's edge agrees with Bardeen's exact curve to 7.4×10⁻⁴ at worst over
four spins and four inclinations (limit 2×10⁻³; the worst case is the near-extremal spin seen edge-on); an independent
code in Boyer-Lindquist coordinates (scipy DOP853) gives every ray the same fate and the same equatorial crossings to
3×10⁻⁹; energy, angular momentum and Carter's constant are kept to 3×10⁻⁹.

**The light: one free number, one failed test.** `source/sgra/riaf.py` adds the hot flow of Broderick et al. (2009),
thermal synchrotron (Leung et al. 2011, averaged over pitch angles) and Kirchhoff absorption, carried along each ray in
invariant form. Its density, the only number set by data, is 1.16×10⁷ cm⁻³ for 2.40 Jy at 230 GHz (ALMA 2017: 2.45 ±
0.25); the flux changes by 10⁻⁵ when the step is halved or doubled. Unblurred, the ring is 50.7 µas across, inside EHT's
51.8 ± 2.3. But the pre-registered test (E1) compares the image blurred to the EHT's 20 µas, and there it **fails**:
the Keplerian gas seen 30° from face-on is so lopsided (brightness asymmetry m ≈ 0.75) that the blurred ring measures
36.5 µas with the centre fixed at the hole and 39.2 µas with an m-ring fit. The first run's estimator was degenerate
(it returned 0.00 µas: centring on any bright point gives zero spread); a dated amendment written after that run
narrowed its windows, and it still returned the window's edge (30.0). Both runs stay in the register. The flux at 86
and 345 GHz (1.99 and 1.87 Jy) falls with frequency, while Sgr A*'s submillimetre spectrum rises: another sign that this
flow is too simple. Next (W4-06): a slower, magnetically arrested flow from published GRMHD fits, or GRMHD snapshots,
pre-registered before it is tested.

**The GPU code passes.** The same equations in WebGL2 (`source/sgra/web/kerr_glsl.js`), with the radiative transfer in
brightness-temperature units so that nothing leaves the range of 32-bit floats, reproduce the reference image: shadow
and ring 0.00%, flux +0.03%, correlation 1.0000 (P2-BH-GPU). The first run failed because the page's validation switch
showed the close-up camera instead of the distant one; it is kept.

**On screen.** A module page (artifact 1mwx6E1VxQAMTNRdiFLbiA) with three views (up close, from Earth at full
resolution, as the EHT sees it) and the Milky Way research build (ADch75YGTEyu6grWkB6KqG), where the old pass is
replaced. Labelled illustrative: the turbulence texture (a random field carried round by the flow, not a simulation) and
the sky behind the hole near it (the engine's Galactic-centre particles seen from Sgr A*, plus a statistical star
field). The engine's build still needs the old workspace, so the three built files were patched with
`source/sgra/patch_engine.py`, which checks that each holds the old text exactly once (REP-01 stays open).


## Eighth round: pilot B's night lights, trimmed to fit (4 December 2026, early morning)

**The VIIRS download is ready to run, and keeps only what the pre-registered tests need (VIIRS_PLAN.md).** Abhishek's
run of 3 December stopped before VIIRS because the station list did not exist yet; it does now (211 stations,
P2-PILOTB-DATA). The 300 km over which Duriscoe et al. (2018) sum VIIRS radiance for baseline B2 sets the area: 88
Black Marble tiles, of which 46 hold a station. Each yearly tile (2016-2025, about 100 MB) is downloaded, trimmed to
full resolution within 100 km of a station (baseline B0's widest ring, so B0 stays exact) and to 2-arc-minute block
sums out to 300 km, read back and compared bit for bit, and only then deleted; its SHA-256 stays in `viirs/index.csv`.
About 90 GB pass through, at most 7.6 GB stay. Collection 2 stores radiance as 32-bit floats, not the 16-bit integers
of Collection 1, which is why the trim, not the disk, decides. The masks were checked by brute force on every tile of
the real plan (no pixel within range left out), and the downloader against a stand-in archive (a wrong token, a size
mismatch, a cross-host redirect, a rerun, an added station). Not tested here: the real h5py and the real archive, which
the script checks itself on the Mac before the first download. The monthly and daily composites are not fetched
(0.5 to several TB as whole tiles); that narrows what our model may use, not the baselines, and is proposed to Abhishek
as amendment 1 to the pre-registration.

## Ninth round: the black hole on a phone (4 December 2026, 03:00 IST)

**Abhishek's phone showed something that was "not even a black hole" (W4-05-PHONE, INFO).** Reproduced headless at
412 × 915 pixels with a phone's user agent (build 0242b68): a fiery disc filling the screen, radial spokes, a small black
blot, sand-like stars, buttons on top of each other. None of it came from the ray tracing or the gas model; all of it
from how the page showed them. The field of view was 52° vertically, so a portrait phone saw 24° across and the ring
(19° across at 22 GM/c²) filled the width; the compressed brightness scale, the default up close, lifted the faint gas in
front of the shadow; the illustrative turbulence, on by default, drew radial spokes because its texture allowed high
azimuthal numbers at any radial pitch; a star layer finer than a pixel aliased into sand, and the chord of each ray's last
step, used as its direction, broke the lensed sky into rings. Fixed: 64° across the shorter side, the camera 30 GM/c² out,
linear brightness as in the EHT's images (a "Faint gas" switch for the compressed scale), turbulence off by default and
redrawn as trailing spirals, two layers of point-like stars, each escaped ray's direction from its tangent plus the
weak-field bending still to come, and two scrolling rows of buttons on phones. P2-BH-GPU passes again unchanged (shader
against reference: shadow 0.00%, ring 0.00%, flux +0.03%). What remains is physics: the Keplerian gas makes a lopsided
crescent, so "As the EHT sees it" does not look like the EHT's image (P2-BH-EHT FAIL); that is W4-06.

## Tenth round: a flow that passes the EHT ring test (4 December 2026, 03:20-04:00 IST)

**W4-06: the sub-Keplerian flow passes (P2-BH-SUBK PASS; P2-BH-GPU PASS).** Pre-registered first
(`science/prereg/W4-06_subkeplerian.json`, commit 866c8b6, before any code): the flow (ii) of Pu, Akiyama & Asada
(2016), whose radial velocity and angular velocity lie halfway (alpha = beta = 0.5, their values, not fitted) between the
W4-05 Keplerian flow and free fall from rest at infinity; everything else unchanged; the m-ring fit as the ring
estimator, with the 4.6 µas (2 sigma) limit of W4-05. The flow's code passes its own checks (normalization to 1.6e-12;
the Keplerian limit to 4e-16; the free-fall limit gives E = 1 and L = 0 to 6e-14). With n0 = 1.521e7 cm^-3 for 2.40 Jy,
the image blurred to 20 µas has an m-ring 51.08 µas across against the EHT's 51.8 ± 2.3, asymmetry m = 0.61 (the
Keplerian flow, measured the same way: 39.2 µas, m = 0.75). The other estimators agree (49.0 and 48.4 µas); unblurred
51.9 µas. Pure free fall (INFO): 56.9 µas, m = 0.42. 86 and 345 GHz: 2.09 and 1.78 Jy (INFO; the measured spectrum
rises, so the model's electrons are still too simple). The shader matches the new reference (ring 0.00%, flux +0.03%,
correlation 1.0000). As pre-registered, the Sgr A* page and the Milky Way engine now use this flow; the engine's
illustrative turbulence is off (the smooth flow is what the tests check). What this does not show: that Sgr A*'s gas
moves like this. Pu et al.'s halfway flow is one plausible sub-Keplerian flow, not a fit to the EHT's visibilities;
comparing with the EHT's public 2017 data (CyVerse) and with GRMHD flows are the next tests.

## Eleventh round: the black hole as a thin disc would show it, and stars that stay points (5 December 2026, night)

Abhishek, 4 Dec 23:57 IST: still not satisfied; his references (NASA's *Beyond the Brink*, Schnittman and Powell 2024;
*Interstellar*'s DNGR, James et al. 2015; Bruneton's shader, 2020) all draw a geometrically thin, optically thick disc.
Sgr A* has none today: its inflow, (5.2-9.5) x 10^-9 Msun a year (EHT 2022, Paper V), stays hot and too thin to cool,
which is why our default view is the RIAF at 230 GHz. So the disc was built as a counterfactual and labelled so
(pre-registered in `science/prereg/W4-07_thin_disc.json` before any code).

- **The disc (W4-07).** Novikov-Thorne disc with Page & Thorne's flux (transcription checked against three later
  papers), a black body at each radius, circular Kerr orbits, nothing inside the ISCO; rays and redshift from the same
  Kerr tracer. A shifted black body is a black body at g T, so true colour (CIE 1931) follows from T_obs = g T alone.
  At today's inflow the hottest ring is 9,970 K at r = 2.9 GM/c^2: white near the hole, orange and red further out. At a
  tenth of the Eddington rate it is 340,000 K, a blue-white glare: the orange of the famous pictures is a choice, and
  here it appears only because the inflow is low.
- **P2-BH-DISC.** First run FAIL, kept: the flux's approach to Newton's 3 M Mdot/(8 pi r^3) is O(r^-1/2), not O(1/r), so
  the "1e-3 at r = 1e5" clause was a wrong expectation (0.8-1.3% there); amended to r = 1e9 and re-run: PASS. The
  energy identity integral of 4 pi r F E dr = 1 - E_isco holds to 1e-8 for spins 0-0.998; every pixel's redshift
  matches the closed form 1/(u^t (1 - Omega lambda)) to 1e-11; illuminant A comes out at (0.44756, 0.40753) against
  (0.44758, 0.40745).
- **P2-BH-DISC-GPU PASS.** The page (single precision) against the double-precision reference at 80 deg: identical
  disc masks, hit radius within 8e-5 and temperature within 5e-5 (99th percentile).
- **Stars as points (W4-08).** Up to 4 December each star was a small round patch of the sky, which the lens sheared
  into an arc everywhere; a star is a point, and its image is a point whose flux is magnified. Now each star's flux is
  spread over its pixel's footprint on the sky (Bruneton's idea), the footprint from central differences of the
  escaped directions in a second pass. **P2-BH-STARS: S1 PASS** (a far star sums to 0.998; 5 deg outside the shadow the
  image carries +0.4% of the magnification measured from the ray map), **S2 FAIL by 0.13 px**: of 57 single-star
  images 56 are 2.0-2.6 px long, one 1 deg from the shadow's edge is 3.13 px (limit 3). The first three runs failed too
  and are kept; the changes between them (kernel 0.5 -> 0.6 px, central instead of one-sided differences, the
  single-star measurement of S2) are written in the prereg's amendments. For comparison the 4 Dec method scores +384%
  and 6.8 px. By the pre-registered decision rule the old star field stays the default; the point stars are behind
  `?pts=1`. **Abhishek decides.**
- **P2-BH-GPU** (the RIAF at 230 GHz) re-run: PASS, unchanged.
- **Display choices, stated on the page:** in the disc view brightness is compressed (square root) by default and the
  stars are brightened by the factor shown (about 500-1300x: with one exposure the disc's glare hides them); the
  streaks are an illustrative texture of unit mean (flux unchanged on average); star brightness everywhere is a square-
  root stretch of the fluxes their K magnitudes give at this distance.
- **Not shown and not claimed:** that Sgr A* ever had such a disc; limb darkening, colour correction, returning
  radiation; the true positions of the cluster's faint stars.

## Twelfth round: Build 18, and the CMB dipole against our frames (13 December 2026, afternoon)

Abhishek's decisions of 13 December are in `DECISIONS.md` (D7-D13): Build 18 approved, the CMB brought forward past
rule 7, the Sun's date left to Claude (12 Aug 2026 eclipse to validate, 24 Nov 2026 for the scene), point stars and
pilot B's amendment 1 explained and not yet decided.

**Build 18** (release notes in `BUILD18.md`). The black hole's research page is published as `sgr-a/`, byte for byte
except its tag, title, a link back and one sentence. The app's file table had gone stale for `milky-way/index.html`
since W4-05 (installed copies would have kept the old engine): `refresh_tables.py` recomputes it from the repository.
P2-R0 re-run: PASS. W4-05-ENGINE re-run on the built page: INFO, six views, no page errors.

**P2-CMB-DIPOLE** (pre-registered in `prereg/FEAT-01_cmb.json` before the code; not blind for D2, as disclosed there):

- **D1, frames: PASS, exactly.** The page's link between World 2 (supergalactic) and Worlds 3-4 (Galactic) agrees with
  the supergalactic definition to better than 10⁻⁵ degrees on every axis, and Planck's dipole carried through it lands
  where the definition puts it (SGL 116.41°, SGB -26.67°). The Sun lands on World 2's observer to 6×10⁻⁹ Mpc.
- **D2, our motion: FAIL (chi2 8.2 against a limit of 7.81).** The Cosmicflows-4 field World 2 draws gives the Local
  Group 550 km/s toward (l, b) = (298°, 39°) at the observer; adding the Milky Way's motion about the Local Group's
  barycentre in World 3's model (87 km/s) and the Sun's orbit (252 km/s) predicts 414 km/s toward (348°, 62°), 46°
  from Planck's 369.8 km/s toward (264.0°, 48.3°). The components miss by 1.99σ, 1.88σ and 0.85σ.
- **Where the miss is (looked at after the verdict; a hypothesis, not a finding).** The Local Group velocity that
  Planck's dipole requires, given our local motions, is 634 km/s toward (268.5°, 24.0°), 9° from the classic 627 km/s
  toward (276°, 30°). The CF4 field's value differs from it by 309 km/s, almost all of it toward the supergalactic south
  pole (SG components 21, -56, -303 km/s). That is 19° from the 259 km/s motion of the Local Sheet away from the Local
  Void that Tully et al. (2008, ApJ 676, 184) measured toward SGL 11°, SGB -72°. The likely reading: a 64³ grid with
  cells 15.6 Mpc/h across cannot carry the Local Sheet's motion away from the void, which begins at about 7 Mpc; the
  pre-registered allowance of 100 km/s for our motion relative to the smoothed flow was too small in that one direction.
  The allowance is not changed after the fact; the FAIL stays. A test of the hypothesis: the same check on the CF4++
  128³ grid (7.8 Mpc/h cells, INFO here: 522 km/s toward 289°, 44°) and on the grouped CF4gp field.
- **What it means for the pages.** Nothing in World 2's display changes: its flow lines show the published field as
  published. The CMB layer is not gated by D2 (the map is observed), but its text will say that the field's value at our
  position misses the motion away from the Local Void.

## Thirteenth round: the CMB map on the page (13 December 2026, 15:31-16:25 IST)

**The page** (`source/cmb/web`, research artifact "The cosmic microwave background · research build"): Planck's PR3
SMICA map of our own sky (observed), averaged on the Mac from N<sub>side</sub> 2048 to 512 (`downgrade_smica.py`),
shipped as lossless 16-bit PNGs that the page decodes itself (no browser colour management can touch the numbers),
sampled in the shader with the project's own HEALPix code. Three views: the sky around you, the whole sky, and the
last-scattering sphere seen from outside at its computed 13.87 Gpc (modelled), with World 1's 742 Mpc box to scale.
Planck's dipole can be added back from its measured amplitude and direction.

**P2-CMB-MAP: PASS** (record `20261213T105505`; all three map tests as pre-registered in `prereg/FEAT-01_cmb.json`):

- **M1, fidelity: PASS.** The map the page draws differs from Planck's, averaged the same way, by 0.029 µK rms,
  0.027% of the map's 105 µK (limit 1%). Every texel the shader reads is its own pixel's.
- **M2, orientation: PASS** (as amendment 1 states it, written before the page existed: the hottest point is not the
  dipole's direction, because CMB fluctuations move it by up to ~20°). A dipole fitted to the values the page renders
  over the whole sky: 3,362.1 µK toward (264.02°, 48.25°), 0.001° and -0.001% from Planck's. The Galactic centre lands
  at (0°, 0°) exactly.
- **M3, power spectrum: PASS** (as amendment 2 makes it exact, written before any transform or spectrum existed).
  healpy is not available (installs are off here; none of the GPU workstation's Python environments has it), so the
  spherical-harmonic transform is new numpy code (`source/cmb/sht.py`). Before it touched the map it had to pass four
  tests fixed in advance: Legendre functions against scipy to 2×10⁻¹² (T1); a pure dipole recovered to 1.5×10⁻⁵°
  (T2); band-limited synthetic maps recovered to 8×10⁻⁶ at N<sub>side</sub> 512 and 5×10⁻⁷ at 2048 (T3); and the whole
  statistic on a synthetic ΛCDM sky to 0.05% (T4). It also reproduces direct sums of scipy's Y<sub>lm</sub> over the
  pixel centres to machine precision (T0, INFO). On the data: in all 34 bands from l = 2 to 341, on the 84% of the sky
  inside Planck's mask, the shipped map's pseudo-spectrum divided by its pixel window matches that of the 2048 map read
  straight from the FITS file, divided by its own, to within 0.08% (largest in l = 332-341; limit 2%). The deviation
  rises slowly with l in the same way as on the synthetic sky, so it is probably the estimator's own, not the map's.
- **INFO.** The pixel windows computed from their definition (pairs of points inside a pixel) agree with HEALPix's
  tables to 1.0×10⁻⁴ (N<sub>side</sub> 512) and 5×10⁻⁶ (2048). The source's pseudo-spectrum peaks at 4,765 µK² near
  l ≈ 215; divided by the sky fraction 0.84 that is about 5,670 µK², the height of Planck's first acoustic peak
  (a sanity check, not a test).
- **What M3 does not show.** It compares pseudo-spectra on the same region, with no mode-coupling correction. It shows
  that the page's map carries the full-resolution map's power at every scale the page can show, not the sky's true
  spectrum.

**What it means.** By the pre-registered decision rule (D1, M1, M2 and M3 pass) the CMB layer may go to `main`; it
waits for Abhishek's review. Its place inside The Web Within's own zoom waits for REP-01.

**A correction to the records.** The clock times typed into `prereg/FEAT-01_cmb.json` (15:45 and 16:05 IST) and
`BUILD18.md` (15:30, 15:33 IST) were estimates, not read from a clock, and are wrong. The pre-registration keeps its
text and has an erratum appended with the repository's own times (created 15:14:30, amendment 1 committed 15:32:14
IST). The order it claims holds: every test was fixed before the run it governs.

## Fourteenth round: pilot B's data complete, T1 sealed, the scattering kernel exact (13 December 2026, evening)

**VIIRS.** Abhishek's download ran from 14:44 to about 17:38 IST: 485 tile-years fetched and trimmed (46.8 GB in, 1.07 GB
kept), none failed; with the 365 trimmed earlier, all 850 tile-years the archive holds for the stations' 88 tiles are in
(30 tile-years do not exist in the archive; 85 tiles have data). Every trimmed file is in `SHA256SUMS.txt`.

**P2-PILOTB-DATA: PASS** (`20261213T132221`). 42 of 42 Zenodo files identical to their published md5; 107 of the 111
months October 2016 to December 2025 present. The four gaps are in fitting years (2017-08, 2018-08, 2020-05, 2020-06,
months Zenodo lacks). All 48 test-year months are present through the GUAIX IDA files (at least 39 files in each month).
The check now counts the IDA files' months as well as Zenodo's; before, it looked only at Zenodo's monthly files, which end
before the test years.

**P2-PILOTB-SEAL: PASS** (procedure step 2). `source/datasets/pilot_b_seal.py`, run on the Mac, read only the IDA files'
headers and found 10 moves of more than 1 km after July 2020. Under the pre-registered rule each move starts a new name,
and so does a move back to an earlier site (stars382, stars383). The split by SHA-256 of the name: F 1,241 files
(102 names), T1 765 (26), T2 484 (43), T3 1,898 (69). The 765 T1 files (225 MB) were moved, by rename, into
`pilot_B/sealed/tess_ida/`, each listed with its SHA-256 in `sealed/SEALED.tsv` (sha256 `dec46f86…`), at 13:25:58 UTC.
The check recomputed every name's group and every file's set from the outputs: the sealed files are exactly T1, and none
is left outside. 235 IDA months have no usable position in their header and keep the station's current name (a move
first seen in such a month would be missed).

**P2-PILOTB-EA: PASS** (procedure step 3; pre-registered in `prereg/PB-EA_single_scattering.json` before the kernel
existed). The H1 model's single-scattering kernel (`source/pilot_b/skyglow.py`: line-of-sight integral in ln s,
exponential profiles, isotropic, Rayleigh and Henyey-Greenstein phase functions) reproduces four exact solutions
(isotropic and Rayleigh scattering, a Lambertian lamp, uniform extinction up to 0.5 per km; distances 0.5-300 km) to
1×10⁻¹⁴ against a limit of 10⁻³. Doubling the height grid changes nothing at the 10⁻¹⁵ level. Earth's curvature, aerosols,
a lamp's own pixel and multiple scattering are not tested by this; they need tests of their own, against published models.

**Next, still before any fit:** the F station-night table (Sun below −18°, Moon below −5°, sky 20 °C colder than the
enclosure, faulty readings out, at least 10 readings), and the inputs of baselines B0 (mean radiance within 1, 5, 25 and
100 km) and B2 (Duriscoe et al. 2018's weighted sum to 300 km). No fit, not even a baseline's zero-point, until Abhishek
decides amendment 1 (D11).

## Fifteenth round: the CMB page redone (13 December 2026, 19:43-21:35 IST, read from the clock)

Abhishek asked (D16) for a sharper sky, Planck's own look, a polarization layer and a physics panel, and to see the page
before it goes live. Every test was fixed beforehand in `prereg/FEAT-01_cmb.json`, amendments 3-8.

**The sky (L1, L2).** Planck's two SMICA maps, each whole and never mixed: the inpainted map (the default; Nside 512 and
1024) and the measured map (Nside 512, 1024 and 2048, Planck's 1.7' pixels). They are cut into 256 x 256 tiles with a border,
16-bit at 0.1 uK, and loaded only where one looks. Each PNG packs 2 x 2 tiles, because an artifact holds at most 512 files
and the single tiles were 1,248 (found when publishing; R1 and R2 re-run on the packed files). The colours are Planck's table.
- R1: every tile within 0.050 uK of its map.
- R2: at 2,000 pixel centres per map, the values the page reads back are within 0.061 uK (limit 0.1). Four failed runs
  are kept, each with its fix: the page's loading competed with the test, the GPU's atan was off, a tile-edge rounding,
  and the 512-file limit.
- R3 failed (the inpainted map differs everywhere, not only where it was filled). Amendment 4 replaced it; R3b PASS.
- R4: the colour table is exact.
- M2 again: the dipole fitted to what the page draws is 0.001 deg (measured) and 0.005 deg (inpainted) from Planck's.
- A first visit loads 15 files, 5.3 MB; zooming the whole sky 4x fetches 8 more, 3.1 MB.

**Polarization (L3).** Spin-2 transforms were added to the numpy SHT, in HEALPix's COSMO convention after Zaldarriaga &
Seljak (1997). The layer draws Planck's inpainted Q and U smoothed to 5 deg as line-integral-convolution streaks over T
smoothed to the same 5 deg, the way Planck pictured it in 2015. The polarization's rms at 5 deg is 0.42 uK.
- R5a: l = 2 E and B modes to 5e-13; hand-derived spin-weighted harmonics (m = 0-2) to 2e-13 (limits 1e-10, 1e-12).
- R5b: EE, BB and EB round trip to 6e-6 (limit 2e-3).
- R6: the harmonic 5-deg smoothing agrees with an independent smoothing on the sky (Gaussian weights, each neighbour's
  polarization tensor rotated along the great circle) to 0.03% (limit 3%). Its l = 2 gate came first: 7e-6 (limit 1e-3).
- R7: the direction the page's streaks follow matches two test fields within 0.020 deg at 200 points, 40 of them within
  5 deg of the poles (limit 1 deg).
- INFO: the smoothed measured and inpainted Q, U correlate at only 0.81 and 0.82 where PMASKINP = 1. Q_STOKES_INP keeps
  70-80% of the measured EE power at l = 30-150 and almost none above l of about 1000: it is strongly low-passed.

**R5c: FAIL twice, and what it found.** On Planck's measured T, Q and U (region TMASK x PMASK, f_sky 0.82), TE matches the
best fit (r = 0.9996, amplitude 0.972), so the transform's sign and its E/B labelling are right. But TB followed TE
(r = 0.71, limit 0.3), at A_TB = +0.021 of the TE model.
- Amendment 8, written after seeing this, tested one guess: that the mask leaks E into B. Three noiseless LambdaCDM
  simulations without B, run through the same mask and code, give A_TB = -0.0010, -0.0007 and +0.0004 (mean -0.0004).
- The difference, +0.0214, is over the limit of 0.017, which is what a 0.5-deg angle offset would give. So R5c fails
  again, and the mask is ruled out: the TB is in Planck's SMICA maps.
- Read as a rotation of the polarization angle, TB gives 0.61 deg. EB, checked afterwards and recorded as INFO only, gives
  A_EB = +0.0094, which reads as 0.27 deg.
- For comparison, Planck's own combined miscalibration and birefringence is 0.31 +- 0.05 (stat) +- 0.28 (syst) deg
  (Planck intermediate results XLIX, 2016). Minami & Komatsu (2020) found beta = 0.35 +- 0.14 deg.
- EB agrees with those; TB is twice as large. Without error bars and with no treatment of foregrounds (dust has its own TB
  and EB), we cannot tell whether one rotation explains both. This is a hypothesis to test, not a measurement.
- For the page, the streaks' direction would be off by a fraction of a degree, which is invisible.

**Physics panel (L4).** The panel draws Planck 2018's TT, TE and EE as released: the unbinned points for l = 2-29 with
their asymmetric errors, the binned points, and the best-fit LambdaCDM. It also shows the page's own TT spectrum, which is
approximate. That spectrum is within 3% of the fit up to l of about 1200 and 4-7% low above, because the inpainting smooths
the finest scales; D_2 = 198 uK2 is the low quadrupole. Six band-pass views are drawn with half-cosine tapers.
- R8: at least 99.9998% of each band map's power is inside its band (limit 97%).
- R9: 14,405 values are exactly equal to the released files, whose sha256 are as recorded.

**Decision rule.** Amendment 3 says the page is shown to Abhishek only if every test passes. 11 of 12 pass. R5c fails
because Planck's maps carry TB, not because of the page. The page is shown to him with this failure stated; Build 19
(cmb/) waits for his word.

## Sixteenth round: Saturn from data only (13-14 December 2026, 23:31-03:57 IST, read from the clock)

Abhishek (D18, 23:31 IST): build everything from an actual, available dataset, or leave the object out and say what is
missing; no toy models. Charter rule 13 records it. World 6 first, Saturn first, because he asked where the hexagon and
the real ring structure were. Tests fixed beforehand in `prereg/W6-SAT_saturn_data.json` (00:28 IST), amendments 1-5,
errata 1-4.

**Removed from the Solar System page (no data behind them).** Spokes, self-gravity wakes and the clumpy ring layer, the
ring-particle close-up; generated cloud streaks and wind advection on the giant planets, generated craters and
regolith on rocky bodies, Venus's generated cloud-deck texture, Earth's sub-resolution cumulus puffs (all through
`kind = 0` and `uCloudTex = 0`); the Sun's generated sunspot fine structure, granulation and supergranular network;
the corona's generated plume rays (14 Dec). `W6_DATA_AUDIT.md` lists what remains open in World 6.

**Saturn's rings: structure.** Optical depth every kilometre, 73,300-141,000 km, from the UVIS occultation of beta
Centauri on 20 July 2008 (PDS COUVIS_8001; 99.9% of bins from the 2008-202 ingress, 67 bins from 2008-290); 248 bins
(0.97% of the B ring) at the detection limit, drawn at it (R4, INFO).
- R1 FAIL: the Keeler gap's outer edge 8.5 km from the reference, which I had mistyped (erratum 1: 136,522 km in PDS's
  ring-moon table); against the right value the edge is 0.5 km off (post hoc, INFO). The FAIL stays.
- R2 FAIL: against Cassini's radio occultation (RSS X band, 2005) the C ring's ratio is 0.501: radio extinction counts
  diffraction too (efficiency ~2), which the tolerance ignored (erratum 2).
- R2b PASS (amendment 1, before running): against an independent stellar occultation (VIMS, R Carinae 2013), A ring
  r = 0.917, ratio 1.052; C ring r = 0.989, ratio 0.764.

**Saturn's rings: brightness and colour.** Particle albedo, colour and a power-law phase exponent per radius, solved
from calibrated Cassini ISS images at ~19 deg (6 Aug, 11 Sep 2016) and ~100-118 deg (25-26 Apr 2017).
- R3 FAIL: on held-out frames at 62 deg (28 Mar 2016) the model is 25-30% too bright in the A, B and C rings and 41-46%
  in the Cassini Division, in all three filters (median |pred/obs - 1|: A 0.24-0.29, B 0.29-0.33). By the decision rule the
  photometry is not shipped. The review page uses it with the failure in its note.
- Amendment 5 (01:30 IST, before any of its images was downloaded): R3b, an empirical phase curve per 500-km bin from
  fit sets at 0.7-118 deg, with three held-out tests. Amendment 6 (02:04 IST): the two 2013 low-phase sets had no usable
  ring pixels (the planet fills every frame), nor had 2013-01-07; 2005-05-20 (16 frames per filter, phase 0-2.5 deg at
  the opposition spot) gave the low-phase knots. Erratum 5: several frames per filter pooled bin by bin.
- R3b_i PASS: at 68 deg phase, between fit sets, within 1.7-2.8% in the A and B rings, all filters.
- R3b_ii FAIL: with Cassini 52 deg above the rings, the B ring comes out 17% too dark (A ring 7%): the optically thick B
  ring's multiple scattering is not in the single-scattering geometry factor.
- R3b_iii FAIL: the 2007 low-Sun, near-opposition view (south face): the A ring 21-22% too dark, the B ring within 3%: at a
  low Sun the A ring's self-gravity wakes hide their gaps, which one occultation's optical depth cannot know.
- By the decision rule the photometry does not go to main. The review page uses the R3b table (far closer than R3), with
  both failures in the ring card's note.

**The hexagon.** A polar mosaic of Cassini ISS wide-angle RED, GRN and BL1 frames of 26 April 2017 (01:31-05:41 UTC; 25
triplets), SPICE geometry, Minnaert-normalised, natural colour through the CIE observer.
- S1 FAIL: limb fits put SPICE's pointing 1.60 px off (median; 95th percentile 3.77 px). S1h (amendment 2): a haze-top
  limb height does not explain it (offsets with the height free: median 4.07 px). So every frame was re-navigated
  (amendment 4): registered to the SPICE-pointed mosaic, mean offset removed (residual scatter 0.48 px median).
- N1 PASS: measured again against the mosaic built with the new offsets (polar5), 0.16 px median, 0.41 px at the 95th
  percentile. Self-consistency only.
- S3 PASS on all three mosaics (polar2, polar4, polar5): the six-fold pattern is relatively strongest at 79.0 N
  planetographic (Fletcher et al. 2018: 78 N).
- S2: FAIL on polar2 (m = 2 strongest), PASS on polar4 (m = 6 1479 against m = 2 1471: by 0.6%), FAIL on polar5 (m = 2
  1660, m = 6 1426). Post hoc (INFO): along 77-79 N the mosaic's brightness varies by 5.2% at m = 1 and 2.0% at m = 2,
  the hexagon by 1.9% at m = 6; of m = 3-12 the hexagon is strongest, 4.4 x the next. The m = 1 and 2 are left over from
  the lighting correction over a third of a rotation; S2 as registered does not exclude them (erratum 3). By the decision
  rule polar5 does not ship until S2 passes or a new, pre-registered test replaces it.
- S4 INFO: the brightest vertices at 319.6, 259.6, 199.6, 139.6, 79.6, 19.6 W (System III) on 26 Apr 2017, the same to
  0.6 deg in polar2, polar4 and polar5.
- N2 INFO: the polar vortex's darkest point 0.397 deg (planetographic) from the pole, ~463 km, toward 69.4 W. The first
  N2 record called the map's planetocentric latitude planetographic (0.487 deg, 568 km); corrected in the next record.
- Minnaert k (amendment 3): from each frame's own spread along latitude circles, RED 0.893, GRN 0.899, BL1 0.843; the
  first, pairwise fit (0.634, 0.593, 0.442) left seams and was replaced before the S2-S4 runs on polar4.

**The globe.** Hubble OPAL, 14 Sep 2026 (four filters, F467M left out), with OPAL 2025 and 2024 for the band the rings
hid; Cassini 2017 north of 72 N, handed over from 66 N; the cap's coverage edge feathered (sigma 0.5 deg).
- S5 INFO: the two epochs differ by Delta E 5.4 (62 N) to 15.4 (71 N), median 9.8. Visible as a colour seam.
- Not fixed: OPAL's 2026 view of 62-72 N is near the limb, smeared radially; it shows in the hand-over zone. The
  mosaic's outer frames (62-72 N) differ in brightness from frame to frame.

**After Abhishek's review (03:30 IST): "This doesn't look like a Hexagon."** He asked for NASA's or ESA's actual
photographs and the published maps. NASA's PIA21611 (released 24 May 2017; NASA/JPL-Caltech/SSI/Hampton University) has
a natural-colour polar map of 25 April 2017, the day before our frames.
- Registered against our mosaic: correlation 0.76 (high-passed green, 1,000-14,000 km from the pole; the mirrored fit 0.08),
  31.5 km per pixel of the published panel, rotation 270 deg. The same hexagon, vortex, storms and the comma-shaped cloud
  sit in the same places (INFO, post hoc, P2-SAT-HEX).
- The difference is contrast. Hexagon interior against exterior: NASA's release 0.73-0.84, our calibrated I/F 0.91-0.94.
  NASA's map is a straight-line stretch of ours (per channel, linear light, radial profiles: slope 2.3-2.6, residual
  < 0.009). The release does not describe a stretch; Sromovsky et al. (2021) list the press colours without one.
- Along 77-79 N NASA's map passes S2's criterion (m = 6 strongest of 2-12, 44 x their median). Its m = 1 (6.0%) and m = 2
  (4.3%) are as large as ours in absolute terms; its m = 6 is 6.0% against our 1.9%.
- The page now has both: "As NASA published" (default; the button can turn it off) puts PIA21611 itself within 15,500 km
  of the pole and gives our mosaic NASA's colours and contrast out to ~72 N; off, the calibrated measurements. Each is
  labelled in the planet card. The hexagon view looks down on the pole from 115,000 km.
- Also: the globe is now 15,872 px wide (23 km per pixel along a meridian), and the saw-teeth at 66-72 N came from switching
  on OPAL's ragged limb; that switch is smoothed now (compose_globe.py). Hubble's own data at 62-72 N are still smeared
  along the meridians, and one patch near 70 N still shows it.

**A bug in the evidence register, found and fixed.** `common.record` named records by the second, so a check writing
several records in one second kept only the last: R1, R2, R2b and three S-test records were overwritten. Fixed (suffix
__2, __3) and re-run with identical results. Earlier checks are unaffected: `cmb_redo.py` writes once per process (ten
records, distinct seconds), `moon_drift.py` to two folders.

**Not drawn, for want of data in hand.** The D, E and G rings. The F ring and the faint dusty rings are drawn with
main-ring photometry, so their forward scattering is missing.

## Seventeenth round: the comb and the fur around the hexagon (14 December 2026, 12:32-13:01 IST, read from the clock)

**What was wrong.** In the close view of the hexagon the page showed a comb of dark blue and orange teeth near the top
edge, and a hairy fringe around the bright collar. Reproduced in polar views of the globe (`saturn_gpu/hex/diag/`):
- Hubble's OPAL maps end in the north in saw-teeth, one per Hubble frame (each frame's limb lands at its own longitude).
  Toward the tips the values fall steeply (to ~25-36% of the value 3 deg further south, 2 deg north of the teeth's bases)
  and differently in each filter, whose teeth sit at slightly different longitudes, so in natural colour they turn blue and
  orange. The edge, measured per longitude: median 74.7 N planetographic in both rotations; the bases of the teeth at a
  median 74.1 N, and down to 69 N where 2026a's view dips (270-300 E). There 2026a's teeth also trail streaks of colour
  3-4 deg further south. The globe used these values: the comb is 2026a's dip (64-66 N planetocentric, ~288 E), the hair
  is the teeth where the Cassini cap takes over (~70-72 N).
- The "As NASA published" globe stretched the finished globe (contrast x2.3-2.6) out to ~72 N, Hubble's map in the
  hand-over included, so the teeth were stretched too.
- OPAL 2026b has a moon's colour-split streak at 85-95 E, 64-73 N planetocentric (found when a first fix mixed 2026b in
  more widely, `diag/streak95.png`).

**The fix (`compose_globe.py`, `LIMB=teeth`; `pub_cap.py`).** North of 40 N, each OPAL rotation is used only south of the
bases of its own teeth, rising to full weight over 3 deg; 2026b fills in 2026a's dip, where its view reaches further
north, and nowhere else; the Cassini cap takes over near the teeth. No value is changed, only which source a pixel comes
from. In the "As NASA published" globe only the Cassini cap is put in NASA's colours, never Hubble's map.
- Colour fringes in 60-78 N (INFO, post hoc, P2-SAT-HEX FRINGE: colour-only high-pass, sigma 0.5 deg): the measured
  globe's 99.9th percentile 0.052 before, 0.012 after; pixels above 0.04: 0.165%, then 0.001%; at the comb (270-300 E)
  0.104, then 0.012. The "As NASA published" globe: 0.055, then 0.034 (its stretched cap and NASA's map have real
  coloured storms).
- The page's close view no longer shows the comb or the hair (renders on the review page, 14 Dec).

**Still there.** The Cassini mosaic's outer frames (62-72 N) still differ in brightness from frame to frame; their
straight edges show faintly around the collar, more in "As NASA published" (stretched). The fix is the photometric
self-calibration planned for S2 (a new amendment). The band behind the rings (0-16 N; OPAL 2025 and 2024) still switches
sources without blending; not yet checked.

## Eighteenth round: the Sun's data inventory, the black-hole library, pilot B's night table (30 December 2026 19:38 IST to 31 December 05:25 IST, read from the clock)

**The Sun: what exists and what we would download.** A Claude Doc, *The Sun: every observatory, every dataset, and what
our Sun needs* (claude.ai/artifact/4doncdGtBTFYCbuqhJJV6M), lists 22 space missions and the main ground observatories as
they stand in December 2026, matches each of the 18 data needs to a primary dataset and an independent check, and
proposes about 1 GB of downloads in four tiers for our two moments (12 Aug 2026 18:27 UT, the eclipse; 24 Nov 2026
14:30 UT). Viewpoints from JPL Horizons and the STEREO Science Center, both queried on 30 Dec: on 12 Aug Solar Orbiter was
at 0.327 AU and 16.3 deg south, its view centred 95 deg east of Earth's; STEREO-A was 67 deg west. Earth's Carrington
rotation numbers 2314.376 and 2318.183 (Horizons' central longitudes 224.565 and 294.258 deg agree with the STEREO tool;
the simple formula used in round 0 was 0.004 rotation, 1.4 deg, off because it ignores Earth's orbital eccentricity).
Sizes were read from the archives' folder listings where they exist (HMI synoptic maps 20.7 MB, polar-filled 4.5 MB;
GONG hourly maps 238 KB; ADAPT 3.0 MB per 12 realizations; PHI low-latency maps 4.6-5.1 MB; AIA 1k synoptic sets 8.8 MB).
Nothing has been downloaded; the decisions (Tier 1, a JSOC e-mail registration, how to use PSI's model) are Abhishek's.

**Black-hole library (BH-01 inputs).** Every 10th dump (5000-6000) of the Illinois v3 MAD a=+0.94 and a=+0.5 runs
(Dhruv et al. 2025, CC BY 4.0), 202 files of 151,038,200 bytes, downloading to the Elements disk on the GPU workstation
with a SHA256SUMS line per file. One transfer stalled at 84 MB for 4 minutes (19:48 IST); the fetch script now aborts any
transfer that stays below 200 kB/s for 60 s and resumes it (`--speed-limit`, `--retry-all-errors`, `-C -`). After the
restart (19:52) no transfer needed a retry; the last file arrived at 20:34:33 IST: 202 of 202 files, 29 GB, each with the
published size and the HDF5 signature at its start, one checksum line each. The archive publishes no checksums, so the
files' content is tested only when the ray tracer reads them (BH-01, to be pre-registered first).

**P2-PILOTB-EPH: PASS** (`20261230T144039`; pre-registered in `prereg/PB-EPH_sun_moon_altitudes.json` at 20:05 IST,
before the code and before any fetch). The night selection's Sun and Moon altitudes come from Astronomy Engine (the
library of our Solar System engine, `ae.js`, sha256 `d1b3ab4b…`): geocentric apparent vectors in the true equator of
date and the apparent sidereal time on a 30-minute grid (`source/pilot_b/ephem_grid.js`), interpolated and turned into
topocentric geometric altitudes on the WGS84 ellipsoid (`source/pilot_b/ephem.py`). Against JPL Horizons (apparent,
airless) at 120 random instants on 12 fitting stations, 2016-2021: Sun median |difference| 0.00033 deg, largest 0.00125;
Moon 0.00021 and 0.00183; tolerance 0.05 deg; no disagreement about the -18 deg or -5 deg cuts. (The largest difference,
0.0018 deg, is the size expected from using UTC for UT1.) At five points the grid also agrees with Astronomy Engine's own
Horizon() to 1e-5 deg (consistency, not validation).

**The F table builder** (`source/pilot_b/ftable.py`) applies the pre-registered selection (Sun below -18 deg, Moon below
-5 deg, ambient minus sky at least 20 C, faulty readings out, at least 10 readings per night, F = fitting names x
2016-2021, entry at 30 nights). Choices fixed before any brightness value was read, none depending on one: nights from
local noon to local noon in mean solar time, named by the evening date; a brightness of 0 (Zenodo `mag`, IDA `MSAS`) or
an IDA frequency of 0 marks a faulty reading; an ambient and a sky temperature both exactly 0 mark a missing infrared
reading (a sky temperature of exactly 0 alone occurs where the series crosses zero and is kept: checked on fitting rows of
October 2017); Zenodo rows without a position are kept only inside a station's known first/last-seen dates. The Zenodo
files of October 2016 to May 2017 carry no positions at all, so their rows are dropped: photometers were often run
elsewhere before they were installed. Held-out names are dropped on the name (and, for a station that moved, its
position) before any other field is converted; nothing under `sealed/` and no non-F IDA file can be opened. Tested end to
end on synthetic files (parts and merge), and on a quick subset of the real data (2 Zenodo months, 20 IDA files: 929
station-nights, a test of the code, not a result). The Mac's shell ends background jobs with the call, so the build runs
in parts that each fit in one call (three of 14 Zenodo months, two of IDA files: 54-84 s each) and a merge that checks
that the parts cover every input exactly once (`--part`, `--merge`; run 31 Dec, 05:19-05:24 IST).

**P2-PILOTB-FTABLE: PASS** (`20261230T235430`, UTC). F holds **30,127 station-nights at 129 fitting stations; 115
stations have at least 30 nights** and so enter F. By year: 2017 1,433; 2018 3,461; 2019 6,189; 2020 10,485; 2021 8,559;
17,282 nights from Zenodo and 12,845 from IDA; a median night has 198 readings. Of 75,223,291 fitting readings,
7,367,076 pass every cut (each reading can fail several: Sun above -18 deg 43.2 M, Moon above -5 deg 40.1 M, cloudy
33.4 M, faulty 29.7 M, infrared missing 2.0 M); 2,103 nights had fewer than 10 passing readings. Zenodo rows dropped before
any value was read: 26.4 M of held-out names, 1.9 M without a placeable position (most from the position-less months),
0.44 M of names that never carry a position, 0.15 M malformed lines. The check recomputed from the outputs every
station's group, every night's year and reading count, uniqueness, that each night's first and last readings fall inside
that night, the quantiles' order and the 30-night entry, and read from the build report that nothing sealed and no non-F
IDA file was opened (none) and that the outputs are the files the report hashes. Limitation: stations.csv dates each
position to the month (first/last seen are month ends), so a row without a position in a station's first or last month
can be dropped; rows with positions are placed by position. Next for pilot B: the B0 and B2 inputs at these stations,
then the zero-point fits on F.

## Changed on the research branch

1. `source/milky-way/physics.py`, `src/08_ui.js`: component curves keep their sign.
2. `source/web-within/build/v1ctx.py`, `data/w12_ctx.json`: per-cell provenance.
3. `source/datasets/`: the downloader probes byte-range support, fetches MeerKAT through hips2fits correctly, and
   adds the Horizons validation vectors.
4. `science/`: charter, backlog, checks and evidence registers.
5. `source/constants/galactic.json` and every consumer of R0, the Sun's height and motion (D3).
6. `source/milky-way/fit_halo.py`, `halo_fit.json`, `model.json`, `physics.py`, `sheet.html`: the refitted halo (D2).
7. `source/web-within/build/cf4_w2.py`, `src/engine.js`, `data/w2_*`: all World 2 lines, grey where they leave (D1).
8. `source/web-within/build/w3_frame.py`, `lg_orbits.py`, `data/w3*`: World 3 in the new frame (D3).
9. `source/solar-system/src/07_ui.js`: the moons' measured accuracy on the credits sheet (D4).
10. `science/checks/mw_refit.py`, `r0_consistency.py`; `build/build_research.sh`; `deploy_app.sh` guarded.
11. `source/milky-way/src/11_gc.js`: Sgr A*'s ray tracing bends rays correctly far from the hole (W4-04).
12. `source/web-within/build/lg_orbits.py`, `data/w3_orbits.*`, `src/about.html`: World 3's orbits in the refitted Milky Way (W3-04).
13. `source/solar-system/moon_fit.py`; `source/datasets/datasets.tsv` denser for eccentric moons (W6-02).
14. `science/checks/bh_raytrace.py`, `lg_potential.py`, `moon_fitter.py`; `prereg/W4-04_raytrace.json`, `W3-04_lg_potential.json`.
15. `science/prereg/W6-02_amendment_1.json`; `source/solar-system/moon_fit.py`: fits span the joins between downloads, error replies are skipped and reported (W6-02).
16. `source/datasets/datasets.tsv`: denser Phobos, Iapetus and Hydra, Janus and Epimetheus end in 2050, validation requests in parts of 25 epochs, each epoch quoted on its own as the Horizons API documents (the first version put all 25 in one pair of quotes); `get_everything.sh` detects Horizons error replies; `pilot_b_fetch.py` uses Zenodo's page size and keeps cookies for LAADS.
17. `science/checks/moon_fits.py` (P2-MOON-FIT, new), `moon_engine.py` (the engine's moon positions, now shared by `moon_drift.py` and `moon_fits.py`), `common.py`, `run_all.py`.
18. `science/plans/NEW_FEATURES.md`, `SUN_PLAN.md`, `backlog.json` (W6-05, SUN-09, FEAT-02, FEAT-03); `source/datasets/DATASETS.md` (Planck, pilot B, moons).
19. `science/prereg/W6-02_amendment_2.json`; `science/checks/moon_fits.py` (requires every requested epoch; fits replace Astronomy Engine once they exist) and `moon_engine.py` (the Moon and Galilean moons through Astronomy Engine, as the engine does).
20. `source/datasets/datasets.tsv` (8 Galilean fit requests), `get_pilot_b.sh` (token prompt), `pilot_b_fetch.py` (gzipped TESS-W files, smaller space reserve); `backlog.json` (NOV-03, W2-05, W8-03, W8-04).
21. `science/checks/moon_fits.py`: the summary counts the fits from the fit report (the run of 14:08:56 UTC printed "30/30").
22. `source/datasets/pilot_b_manifest.sh`, `pilot_b_stations.py` (new): checksums, the Zenodo md5 check and the station list; `science/checks/pilot_b_data.py` (P2-PILOTB-DATA, new), `common.py`, `run_all.py`.
23. `source/datasets/DATASETS.md`: Gaia DR4 released; the Manticore folder explained; the TESS-W months Zenodo lacks.
24. `source/sgra/` (new): `kerr.py`, `riaf.py`, `web/` (the Sgr A* module page and its shader), `patch_engine.py`; `science/prereg/BH-K_kerr.json` with amendment 1; `science/checks/bh_before.py`, `bh_kerr.py`, `bh_eht.py`, `bh_gpu.py`, `bh_engine.py` (W4-05).
25. `source/milky-way/src/11_gc.js`, `sheet.html`; the built `milky-way/index.html`, `index.html`, `source/web-within/src/mw_embed.js` (patched): Sgr A* in the Kerr metric (W4-05).
26. `source/datasets/viirs_trim.py` (new), `pilot_b_fetch.py` (`viirs`: trimmed yearly tiles; on a redirect the token goes only to nasa.gov hosts), `get_pilot_b.sh` (finds a Python with h5py, keeps the Mac awake, runs the manifest), `pilot_b_manifest.sh` (hashes the trimmed tiles), `tests/test_viirs.py` and `tests/fake_h5py/` (new); `science/pilot_B/VIIRS_PLAN.md` (new); `science/checks/pilot_b_data.py` (reads `viirs/index.csv`); `DATASETS.md`.
27. `source/sgra/web/page.html`, `kerr_glsl.js`: field of view, defaults, star field, escape direction, turbulence texture, phone layout; `science/checks/bh_phone.py` (W4-05-PHONE, new).
28. `science/prereg/W4-06_subkeplerian.json`, `science/checks/bh_subk.py` (P2-BH-SUBK, new), `bh_gpu.py` (FLOW), `bh_engine.py` (stamped screenshots); `source/sgra/kerr.py`, `riaf.py` (the sub-Keplerian flow), `web/kerr_glsl.js`, `page.html`, `build.py`; `source/milky-way/src/11_gc.js`, `sheet.html` and the patched built pages (W4-06).
29. `science/DECISIONS.md` (D7-D13); `science/BUILD18.md` (new); `sgr-a/index.html` (new, `source/sgra/web/build.py --site`);
    `source/milky-way/src/sheet.html` and the built pages (patched): a pointer to the black hole's page; `sw.js`,
    `index.html`: the file table refreshed and version 18.0 (`source/web-within/build/refresh_tables.py`, new); `README.md`.
30. `science/prereg/FEAT-01_cmb.json`, `science/checks/cmb_dipole.py` (P2-CMB-DIPOLE, new).
31. `source/cmb/` (new): `healpix_nest.py`, `sht.py` (spherical-harmonic transform), `downgrade_smica.py`,
    `build_assets.py`, `web/page.html`, `web/build.py`, `web/data/`; `science/checks/cmb_map.py` (P2-CMB-MAP, new);
    `science/prereg/FEAT-01_cmb.json` (amendments 1-2, erratum 1). On the Mac: `data/CMB/downgrade_smica.py`,
    `data/CMB/extract_smica_2048.py` (new).
32. `science/BUILD18.md`, `science/checks/cmb_dipole.py`: clock times corrected.
33. `science/checks/pilot_b_data.py` (counts the IDA months); `source/datasets/pilot_b_seal.py` and
    `science/checks/pilot_b_seal.py` (P2-PILOTB-SEAL, new); `science/prereg/PB-EA_single_scattering.json`,
    `source/pilot_b/skyglow.py` and `science/checks/pilot_b_ea.py` (P2-PILOTB-EA, new). On the Mac:
    `scripts/pilot_b_seal.py`, `data/pilot_B/split_ida.tsv`, `data/pilot_B/sealed/` (new).
34. `source/cmb/`: `build_tiles.py` (2 x 2 tiles per PNG, `read_map`), `sht.py` (spin-2 transforms, point and row
    synthesis, Gaussian beams, both pixel-window columns), `build_pol.py`, `build_bands.py`, `page_spectrum.py` (new);
    `web/page.html` (polarization layer, physics panel, band views, test hooks), `web/build.py`,
    `web/data/planck/` (Planck's spectrum files and SHA256SUMS), `web/data/pol5.png` and the polarization masks (new);
    `science/checks/cmb_redo.py` (parts 3, 4, 5, 5b and the final run); `science/prereg/FEAT-01_cmb.json`
    (amendments 6-8).
35. `science/CHARTER.md` (rule 13), `DECISIONS.md` (D18), `W6_DATA_AUDIT.md`; `science/prereg/W6-SAT_saturn_data.json`
    (amendments 1-5, errata 1-4); `science/checks/sat_rings.py`, `sat_hex.py` (P2-SAT-RINGS, P2-SAT-HEX, new),
    `common.py` (records in the same second kept); `source/solar-system/prep/saturn_vt.py`, `rings_obs.py` (new),
    `giants_vt.py` (Saturn removed); `src/04_shaders.js`, `05_render.js`, `06_frame.js`, `07_ui.js`, `08_embed.js`
    (D18: generated layers removed; the rings' photometry from data), `05f_ringp.js` (deleted);
    `tools/review_build.py` (new); `ss/data/rings_saturn*.json/txt`, `vt/699_albedo/`, `textures.json`.
36. `source/solar-system/prep/saturn_pia/` (new: registration against NASA's PIA21611, the published-look cap),
    `prep/saturn_vt.py` (layer `albedo_pub`), `src/03b_vt.js`, `05_render.js`, `07_ui.js`, `shell.html` ("As NASA
    published"), `tools/review_build.py` (DEFAULTQ); `prep/saturn_gpu/hex/code/compose_globe.py` (OPAL's limb switch
    smoothed; 15,872 px); `science/checks/sat_hex.py` (nasa), `sat_rings.py` (r3b); `ss/data/vt/699_albedo*`,
    `rings_saturn.json`, `rings_saturn_phase.b64.txt`, `textures.json`.
37. `source/solar-system/prep/saturn_gpu/hex/code/compose_globe.py` (OPAL's northern teeth kept out, `LIMB=teeth`; `PUB=`),
    `pub_cap.py`, `fringe_metric.py`, `diag/`, `qa/`; `../saturn_vt.py` (note); `science/checks/sat_hex.py` (mode fringe);
    `ss/data/vt/699_albedo*`, `textures.json` (the globes of 14 Dec, 12:52-12:53 IST).
38. `science/prereg/PB-EPH_sun_moon_altitudes.json`, `source/pilot_b/ephem_grid.js`, `ephem.py`, `horizons_fetch.py`
    (new), `science/checks/pilot_b_eph.py` (P2-PILOTB-EPH, new); `source/pilot_b/ftable.py` and
    `science/checks/pilot_b_ftable.py` (P2-PILOTB-FTABLE, new). On the Mac: `scripts/pilot_b/ftable.py`, `ephem.py`;
    `data/pilot_B/derived/` (new): `ephem_2016_2021_30min.*`, `eph_sample.tsv`, `horizons_eph_ref.tsv`, `F_parts/`,
    `F_station_nights.csv`, `F_stations.csv`, `F_report.json` (and `quick/`, the test run). On the GPU
    workstation: `Elements/web_within/grmhd_v3/fetch_v3.sh` (stall guard), `pilot_b_eph/`.
