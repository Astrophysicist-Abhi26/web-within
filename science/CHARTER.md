# Science charter of The Web Within

How every change to The Web Within is made from Build 17 onward. It combines the scientific audit of Build 17
(ChatGPT, 2 December 2026, commit `cad9dde`, its 49-task backlog and its Phase II numerical instructions) with
Abhishek's own aims. It applies to every world, every data file and every line of code. When this charter and a
request conflict, say so before acting.

## Aim

An elegant, hyper-realistic model of the twelve worlds that is backed at every step by data and by the equations of
physics and cosmology, and that researchers can use for their own work: not only something to look at. Nature or
Science are aspirations; the venue follows the evidence, never the reverse.

## Rules

1. Never substitute visual realism for scientific accuracy. When the two conflict, accuracy wins and the compromise
   is written down.
2. Never describe simulated, modelled or illustrative structures as observed. Every layer and every number says
   what it is (see Labels).
3. Never treat an internally consistent calculation as independently validated. Validation means comparison with an
   independent reference: another code, an analytic solution, or measurements not used to build the thing tested.
4. Never fabricate or retouch results. No favourable benchmark, no thresholds chosen after seeing the outcome, no
   altered data to improve appearance without metadata saying so.
5. Never mark a test as passed without recorded numerical evidence. A test that cannot be run is **BLOCKED**, not
   PASS. A result outside its tolerance is **FAIL**, and stays in the register.
6. Verify a reported weakness before changing code. Reproduce it, record it, then fix it, then re-run the check.
7. No feature expansion until the foundations (provenance, portability, validation) are robust. New worlds,
   effects and textures wait.
8. Keep Build 17 (tag `build-17.0`) as the immutable baseline. Scientific work happens on the `research` branch in
   small, reviewable commits; `main` (the live site) is updated only from reviewed, validated work.
9. Use mature tools where they solve the task (JPL Horizons/SPICE, Astropy, galpy/gala, pfsspy, SunPy, HEALPix...).
   Innovate only where a verified limitation exists.
10. Record discoveries separately from hypotheses, and negative results as carefully as positive ones.
11. Equations used by the engines are written in the code next to their source (paper, equation number) and are
    tested against analytic or published values.
12. AI assistance is disclosed. Abhishek must be able to explain and defend every equation, algorithm and claim.
13. **Data only** (decision D18, 13 December 2026). Every object and every layer is built from an actual, available
    dataset. Where no dataset exists, the object or layer is left out and Abhishek is told what is missing, so he can
    look for the data himself (professors, archives); a toy model, generated texture or procedural fill is never put in
    its place. A model is allowed only where it is published, its parameters come from data, and both are cited (e.g. a
    fitted mass model); a pattern made to look like data is not a model. Existing illustrative layers are removed or
    replaced with data, world by world, starting with World 6 (the Solar System).

## Labels

Every scientific quantity and every rendered layer carries one of:

| Label | Meaning |
|---|---|
| **observed** | measured by an instrument; units, epoch, frame and uncertainty kept |
| **inferred** | derived from observations by a model or reconstruction (e.g. CF4 velocities, distances) |
| **simulated** | produced by a simulation run for or by the project (e.g. the World 1 N-body run) |
| **modelled** | an analytic or parametric model (e.g. the Milky Way mass model, the schematic eye) |
| **illustrative** | added for appearance or narrative, no scientific claim (e.g. generated building interiors). Not built any more (rule 13); existing ones are being removed or replaced with data |

In the evidence register: **observed** = inspected in source or data; **derived** = arithmetic from documented
values; **proposed** = not yet verified. Priorities: **P0** integrity or blocker, **P1** scientific quality,
**P2** original contribution, **P3** submission.

## Seven gates for a flagship claim (none compensates for another)

G1 important problem · G2 substantial novelty · G3 demonstrated advantage over existing methods · G4 independent
validation · G5 scientific integrity and uncertainty · G6 reproduction by another researcher · G7 significance
beyond a narrow audience. A beautiful rendering, a dataset count or a frame rate cannot make up for a failed gate.

## Definition of done for a task

A task is closed only with: the command that was run; its inputs (with checksums); the commit; the numerical
results with uncertainty or tolerance; residuals; remaining limitations; and Abhishek's sign-off for anything that
changes a scientific claim. Results go to `science/evidence/` and the register `science/EVIDENCE.md`.

## Experiments before claims

E-A analytic fixtures (known transforms and fields) · E-B synthetic truth (several seeds, coverage and bias, not
only RMSE) · E-C independent observations (held-out catalogues, epochs, views) · E-D baselines and ablations at
matched data, hardware and resolution · E-E independent user tasks with outcomes fixed in advance. For a new method:
state the hypothesis, metric and failure threshold before testing; compare against the strongest existing baseline.

## Order of work

0 baseline freeze → 1 integrity and portability (P0) → 2 scientific validation (P1) → 3 novelty feasibility (one
candidate, literature matrix, locked evaluation, stop rule) → 4 research experiments → 5 release and external
review. Each phase ends with evidence that Abhishek reviews before the next begins.

## Specific cautions from the audit

- World 1 is a statistical realization of ΛCDM, not our Universe; the hand-over to World 2 is narrative, not a
  shared filament.
- World 4's light and dust start from ESA's Gaia-based *illustration*; a forward-rendered sky does not determine a
  unique 3-D field (no false inverse claim).
- The Sun's PFSS field uses quick-look magnetograms (±200 G assumed); not a calibrated coronal inference.
- Earth layers have different dates (Blue Marble climatology, Black Marble 2016, VIIRS 26 Nov 2026); never present a
  composite as one moment.
- The eye, retina and cortex are biologically informed composites, not one person's anatomy or a measured
  connectome; the retina-to-V1 jump is a retinotopic mapping, not a path through tissue.
- Camera continuity, physical continuity and narrative continuity are different things; say which one a hand-over is.
