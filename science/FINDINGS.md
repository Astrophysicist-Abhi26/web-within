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

**Decision needed** (new task W6-03). A tolerance and a valid date range for the moons; outside it, label the
positions as extrapolated or replace the mean elements by the analytic satellite theories planetarium programs use
(L1, TASS 1.7, GUST86, ESAPHO/ESADE) or by Chebyshev fits to Horizons.

## Worlds 10-11: where stars land on the retina

**Verified.** A ray trace of the same wide-angle model eye the page renders (Escudero-Sanz & Navarro 1999) gives
0.2877 mm per degree near the axis; the build uses 0.2903 (+0.9%). The linear mapping drifts to +3.7% (0.47 mm) at 45°,
the widest field drawn. Pupil, aberration and resolution benchmarks are still open.

## World 12: neurons

**Found and fixed.** The 689 drawn cells could not be traced individually to the 183 NeuroMorpho.Org reconstructions
they come from. Each cell now carries its source id, name, archive, applied scale and mirroring (350 are mirrored);
the rendered data are byte-for-byte unchanged. Four passages of the page mention synapses or wiring; they describe
cited studies, not the drawn cells, and are listed in the evidence for a human check. No connectivity is modelled.

## Changed on the research branch

1. `source/milky-way/physics.py`, `src/08_ui.js`: component curves keep their sign.
2. `source/web-within/build/v1ctx.py`, `data/w12_ctx.json`: per-cell provenance.
3. `source/datasets/`: the downloader probes byte-range support, fetches MeerKAT through hips2fits correctly, and
   adds the Horizons validation vectors.
4. `science/`: charter, backlog, checks and evidence registers.
