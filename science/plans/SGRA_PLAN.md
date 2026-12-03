# Sagittarius A*: research plan for the best black hole we can show (3 December 2026)

Abhishek's brief: model Sgr A* as precisely as possible, with GPU hours or days if needed, using published data, papers
and simulations. This plan is research, not code. It builds on W4-04 (ray tracing checked against analytic Schwarzschild
results) and adds BH-01 to BH-04. Rule 7 holds: the analytic checks come first.

## 1. What is measured (the anchors no picture may contradict)

| Quantity | Value | Source |
| --- | --- | --- |
| Mass | 4.297 × 10⁶ M☉ | GRAVITY 2022 (our constants file) |
| Distance | 8.277 kpc | GRAVITY 2022 |
| Gravitational radius and time | r_g = 6.35 × 10⁹ m (0.042 AU); t_g = 21.2 s | computed from the two above |
| Angular gravitational radius | 5.12 μas; a non-spinning hole's shadow would be 53.3 μas across | computed |
| Ring at 1.3 mm | about 52 μas across, consistent with the shadow of a 4 × 10⁶ M☉ hole | EHT 2022, Sgr A* Paper I |
| Models allowed by EHT and other data | of the simulated models, every one fails at least one of 11 constraints; the most promising cluster is MAD with inclination ≤ 30°, accretion rate (5.2-9.5) × 10⁻⁹ M☉/yr; with variability set aside, two models remain, both MAD, prograde spin, 30°, R_high = 160 | EHT Paper V (2022); Paper I |
| Polarization | resolved linear polarization 24-28%, peaking near 40%, in a spiral pattern; with the mean rotation measure put in an external screen, one model passes every applied constraint: MAD, spin 0.94, inclination 150° | EHT Paper VIII (2024) |
| Near-infrared flares | clockwise motion of the centroid, period about an hour, radius about 9 r_g, poloidal field | GRAVITY 2018, 2023 |

## 2. What is public

- **GRMHD:** the Illinois v3 library (Dhruv, Prather, Wong & Gammie 2025, ApJS 277:16): ten KHARMA runs, MAD and SANE
  at spins −0.94, −0.5, 0, +0.5, +0.94, grid 288 × 128 × 128, outer radius 1,000 r_g, 30,000 t_g (7.3 days for Sgr
  A*); snapshots from 25,000 to 30,000 t_g (29 hours of Sgr A* time) at thz.astro.illinois.edu, site CC BY 4.0; the
  full data on request. The file list is built in the browser, so names and sizes are still to be read; one snapshot of
  eight double-precision variables is about 0.3 GB, so the 5,000 t_g of one run may be hundreds of GB.
- **Ray tracing:** ipole (Mościbrodzka & Gammie 2018), polarized, public on GitHub, checked against grtrans; GYOTO 2.0
  (Aimar et al. 2023) agrees with ipole and is public too: two independent codes for our own cross-check.
- **EHT data:** the calibrated 2017 Sgr A* visibilities (Stokes I) and the polarized data set, and the multi-wavelength
  campaign (spectrum, X-ray light curves), on CyVerse; the multi-wavelength set is public domain (PDDL).

## 3. The black hole we would show

1. **Science images (BH-01):** ipole images at 230 GHz of the KHARMA MAD +0.94 run at inclination 150° and 30°, R_high
   = 160, thermal electrons; and MAD +0.5. A time series over the public 5,000 t_g, so the ring flickers as Sgr A* does.
   Label: simulated. Also blurred to the EHT's resolution next to the EHT image (observed).
2. **Interactive view (BH-02):** a real-time Kerr ray tracer in the browser (WebGL or WebGPU) that flies around a
   time-averaged emissivity taken from the same GRMHD run. Label: modelled (an approximation of item 1). It must
   reproduce item 1 at matched views before it is shown.
3. **Flares (BH-03):** a hot spot on the orbit GRAVITY measured, ray traced in the near infrared. Label: modelled.
4. **Lensing of the background (BH-04):** stars and the Galactic Centre's gas seen through the hole: the photon ring and
   the shadow arise from the same geodesics, no texture tricks.

## 4. Tests (thresholds fixed in `science/prereg/` before any comparison)

- **W4-04 first:** deflection angles and the shadow radius against the analytic Schwarzschild and Kerr results;
  photon-ring positions; convergence with step size.
- **BH-01:** our ipole run reproduces the library authors' published images for the same model (ring diameter, width,
  asymmetry); total 230 GHz flux and its variability (σ/μ) against the 2017 light curves; the 11 Paper V constraints we
  can compute.
- **BH-02:** pixel comparison with ipole at 20 views (ring diameter within 1%, normalised correlation fixed in advance).
- **Two codes:** ipole and GYOTO on the same snapshot.

## 5. Compute

- GRMHD: KHARMA runs on GPUs but in double precision; our RTX PRO 4000 is built for single precision, so a new GRMHD run
  belongs on cluster GPUs with full double precision. To start, we use the public library and do not run GRMHD at all.
- Ray tracing (ipole, GYOTO, our tracer): CPU cores and our GPU; hours per image series, not days.
- Storage: a subset first (every tenth snapshot of two runs, about 60 GB), then more if the tests need it.

## 6. Gravitational waves and Sgr A*

No gravitational wave from Sgr A* has been detected. The waves the LIGO-Virgo-KAGRA catalogue holds (GWTC-4.0: 218
candidates, 128 of them from O4a) come from stellar-mass mergers far away. Waves from stars spiralling into Sgr A* are a
target for the planned LISA mission. So GW data belong to a separate feature (see `NEW_FEATURES.md`), not to this black
hole, and the page must say so.

## 7. Order of work

1. W4-04 analytic checks of our ray tracer.
2. Read the Illinois file list in a browser; download the MAD +0.94 and +0.5 subsets; pyharm to read them.
3. ipole images and BH-01 tests; GYOTO cross-check.
4. BH-02 interactive tracer, validated against step 3.
5. BH-03, BH-04.

## 8. Progress (3 December 2026, night: W4-05)

- Done on research: our own Kerr tracer (`source/sgra/kerr.py`), checked against Bardeen's exact shadow, an independent
  Boyer-Lindquist code and the invariants (P2-BH-KERR PASS); a semi-analytic flow (RIAF, Broderick et al. 2009) with
  thermal synchrotron transfer, normalized to 2.4 Jy (P2-BH-EHT); the same physics on the GPU (P2-BH-GPU PASS), in a
  module page and in the Milky Way research build. This covers part of BH-02 (an interactive Kerr tracer) and BH-04
  (lensing of the background by the same geodesics).
- Failed and open: the RIAF's blurred ring is 37-39 microarcseconds, not 51.8 (too lopsided): W4-06. The GRMHD route of
  sections 2-3 (Illinois v3 library, ipole) is unchanged and needs a download on the Mac; this session can reach only
  GitHub.
