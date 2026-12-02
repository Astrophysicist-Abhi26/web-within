# Decisions

Each entry records a decision that changes what The Web Within claims or does: who decided, when, the question as it
was put, the answer, and how it is carried out. Decisions are never edited afterwards; a change of mind is a new entry.

## D1-D6 · 3 December 2026, 02:32 IST · Abhishek Choudhary

The six questions at the end of the literature survey (`survey/SURVEY_2026-12-03.md`, "Decisions for Abhishek").
Answer, in chat: **"I have a YES for all."**

| # | Task | Question as put | How the answer is carried out |
|---|---|---|---|
| D1 | W2-02 | Show the 1,149 hidden flow lines in a neutral colour, labelled as ending in another basin? | Yes. All 4,586 lines that start in the six basins are shipped; the 1,149 that end in another basin are drawn grey and named as such in the page. |
| D2 | W4-02 | Refit the mass model to the measured slope and Oort B, or keep it and label its deviations? | "Yes" to an either/or question is read as the first option: **refit**. Whatever deviation remains after the refit is labelled. Targets, tolerances and the expected outcome were written in `prereg/W4-02_refit.json` and committed before the fit was run. |
| D3 | NUM-01 | One R0 everywhere: GRAVITY's 8.277 kpc? | Yes. R0 = 8.277 kpc (GRAVITY Collaboration 2022, A&A 657, L12: 8277 ± 9 stat ± 33 sys pc) in every engine, map, model and build script, from one constants file. |
| D4 | W6-02 | A tolerance and a valid date range for the moons; outside it, label the positions or switch to analytic theories? | Yes to both parts. Tolerance and range in `prereg/W6-02_moons.json` (written before the new method exists). Inside the range the mean elements are replaced by fits to JPL's ephemerides through Horizons, which are more accurate than the analytic theories named in the question; outside it the page labels positions as extrapolated. |
| D5 | BIO-01 | Review the per-cell provenance fix and the four passages about synapses listed in the evidence. | Approved as is. The four passages (below) describe studies the page cites, not connections in the drawn cells; the drawn boutons are illustrative puncta. |
| D6 | NOV-02 | Approve pilot B and set its pass marks before the first run. | Approved, with the pass marks proposed in the survey: at least 25% lower error than the best baseline at held-out photometers, and 68% and 95% interval coverage each within 5 percentage points of nominal. Frozen in `pilot_B/PREREGISTRATION.md` before any model run. |

### The four passages approved under D5 (from `evidence/P2-NEURON`)

1. "Max Planck Institute for Brain Research (Moritz Helmstaedter's lab): 3-D electron microscopy of about a million
   synapses in human cortex removed in surgery found that interneurons are a quarter to a third of the neurons, with an
   almost tenfold expansion of interneuron-to-interneuron wiring compared with the mouse (Loomba et al. 2022, Science)."
2. "V1 has relatively fewer (Hendry et al. 1987), and together these set the share [of inhibitory cells drawn]."
3. "UK Dementia Research Institute (Tara Spires-Jones's group, Edinburgh): array tomography of human brain, ultrathin
   serial sections stained by immunofluorescence, images tens of thousands of synapses at once (Kay et al. 2013)."
4. "At that resolution a synapse is a punctum smaller than a micrometre, which is how the boutons along the axons are
   drawn."

### Register correction made with these decisions

On 3 Dec the moon tolerance was filed in `status.json` as "W6-03". W6-03 is the audit's texture-registration task
("validate texture-map registration, body shapes, poles, longitude conventions and illumination"); the moon work is
W6-02 ("documented tolerance and valid interval; label extrapolation"). The entry has been moved to W6-02 and W6-03 is
open again with its own meaning.

## Requests of 3 December 2026 that the charter holds back (rule 7)

Recorded so they are not lost; each becomes a backlog task with its label and gate, to start once the P0 foundations
are done or Abhishek decides otherwise:

- The best possible Sgr A* (GRMHD simulation and general-relativistic ray tracing, validated against the EHT) — an
  upgrade of World 4's existing Sgr A* layer, tasks W4-04 and BH-01 to BH-04 (`plans/SGRA_PLAN.md`).
- The Sun as the project's "star project": photosphere, surface magnetic field and corona from calibrated data and
  published MHD models — tasks SUN-01 to SUN-04 plus SUN-05 to SUN-08 (`plans/SUN_PLAN.md`). SUN-01 and SUN-02 are P0
  and can start now.
- New features: a cosmic microwave background switch, a binary black-hole merger with its gravitational waves and their
  effect on Earth, and interactive gravitational lensing (`plans/NEW_FEATURES.md`). These wait under rule 7.
