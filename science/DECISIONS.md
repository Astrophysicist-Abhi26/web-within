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

## D7-D13 · 13 December 2026, 14:48 IST · Abhishek Choudhary

The decisions listed for Abhishek on 12 December (Claude Doc "The Web Within: the whole project so far", section
"What remains"). His answers, in chat, quoted as written; the order of Claude's next tasks in the same list was answered
"OKAY" item by item.

| # | Task | Question as put | Answer | How it is carried out |
|---|---|---|---|---|
| D7 | W4-08 | Point stars by default? S2 failed by 0.13 px, so the pre-registered rule keeps the old star field unless Abhishek chooses otherwise. | "Can you explain to me what exactly it means? I suggest you make both and show it to me." **Not yet decided.** | Both rendered in three views from the built page (`science/evidence/` not changed; pictures sent in chat, 13 Dec 15:10 IST). Options put: (a) keep the old field, (b) fix and re-run S2 with the same 3 px limit, (c) point stars now as his decision. Until he answers, the old field stays the default (`?pts=1` opt-in). |
| D8 | W4-05 to W4-08 | Send the Sgr A* work (Kerr metric, EHT-tested flow, thin-disc view) to `main` as Build 18, after reviewing the research build page. | "Yes do it" | Build 18 = the research branch's site changes (D1-D4, W4-04 to W4-06 in World 4's engine) plus the Sgr A* page as a stand-alone page (`sgr-a/`), with the thin-disc mode labelled "what if?" and the star field as D7 decides. Checks re-run on the built files before the push; release notes in `science/BUILD18.md`. |
| D9 | FEAT-01 | Bring the CMB layer forward, ahead of rule 7? | "YES do it" | Rule 7 is set aside for FEAT-01 only. P2-CMB-DIPOLE and the layer's tests are pre-registered (`prereg/FEAT-01_cmb.json`) before any code or run. |
| D10 | SUN-09 | The Sun's date: 24 Nov 2026 (the scene), the 12 Aug 2026 eclipse or the 8 Apr 2024 eclipse? | "What is your recommendation??? whatever gives us the best result visualization, aesthetics and all, do it. I leave it to you." | Claude's choice, on that delegation: **12 Aug 2026** to build and validate the corona (two independent published predictions, PSI's MAS and KU Leuven's COCONUT; eclipse photographs; Aditya-L1 SUIT and VELC coverage; the scene's year), then **24 Nov 2026** for the scene with the same method, labelled modelled. The Sun's card gets an "Eclipse of 12 Aug 2026" view, model beside photograph. 8 Apr 2024 not used: SUIT's calibrated data start in June 2024 and the date is 2.5 years from the scene. |
| D11 | NOV-02 | Pilot B amendment 1: H1 on yearly VIIRS composites only. | "MEANS? I do not understand this. Explain this to me in detail." **Not yet decided.** | Explained in chat (13 Dec). No pilot B fit starts before his answer. |
| D12 | publication | Aim at IEEE VIS 2027 or not? | "Probably yes." | Read as a provisional yes: Claude drafts the user-study plan and the IISc human-ethics application; the final go or no-go is Abhishek's once he has seen them. |
| D13 | SUN-11 | Register on PRADAN for Aditya-L1 SUIT data. | "I already have an account on it. Just let me know what all data and from which payload you want me to download. I will do it manually." | List sent in chat (13 Dec): SUIT full-disk images in all 11 filters and VELC continuum images (and Fe XIV 5303 Å spectra if available), nearest 18:27 UT on 12 Aug 2026 and 14:30 UT on 24 Nov 2026, plus the user manuals, into `data/06_solar_system/aditya_l1/`. |

## D14-D17 · 13 December 2026, 19:06 IST · Abhishek Choudhary

His answers in chat at 19:06 IST, and to three follow-up questions put to him in chat the same evening. Recorded at 19:24 IST.

| # | Task | Question as put | Answer | How it is carried out |
|---|---|---|---|---|
| D14 | W4-08 (D7) | Point stars: (a) keep the old field, (b) fix the last 0.13 px and re-run S2 with the same 3 px limit, (c) point stars now as his decision. Claude recommended (b). | "Okay whatever you suggest. b is fine." | (b): the cause of S2's 0.13 px miss is found and fixed, S2 re-run with the 3 px limit unchanged. If it passes, point stars become the default on `research`; the failed runs stay in the register. `main` changes only with a later build he approves. |
| D15 | NOV-02 (D11) | Pilot B amendment 1: H1 uses the VIIRS yearly composites (VNP46A4) only; VNP46A2/A3 not downloaded (whole tiles 0.5 to several TB); baselines unchanged. | "Approve amendment 1." | Added to `pilot_B/PREREGISTRATION.md` as amendment 1, dated, before any fit; P2-PILOTB-FREEZE re-run. Fits may now start, on F only. |
| D16 | FEAT-01 | "Shall I put the CMB page on the live site as its own page, cmb/ (Build 19)?" | "YES. And also, CMB is not that good enough. It is still in preliminary phase I guess. REDO". Asked what to improve: "Sharper sky, Planck's own look, Polarization layer, Physics panel" (all four). Go-live: "After the redo, show me first". What looked weak: "I don't know but I guess PLANK has improved a lot. Earlier we only had some patches then, later we had grainy things then latest we have contniuaa kind of" | The CMB page is redone with all four, each layer labelled and tested against tests fixed beforehand (FEAT-01, amendment 3). It goes to the site as `cmb/` (Build 19) only after he has seen the new page and said so. Read of the last answer: the page should look like Planck's continuous sky (COBE's patches, WMAP's grain, Planck's continuum), not like an older map. |
| D17 | SUN-11 (D13) | PRADAN downloads of Aditya-L1 SUIT and VELC data. | "I guess the ISRO website is down and I cannot access the data." Screenshots at 19:01-19:03 IST: `issdc.gov.in/aditya1.html` Cloudflare error 522 (13:31:01 UTC); the ISSDC home page's notice: "Some dissemination services of ISSDC are currently paused for operational reasons. Until the services are restored, please contact issdc[at]istrac.gov.in for any urgent requirements." | Confirmed from the GPU workstation at 13:53 UTC: the home page carries the notice; `aditya1.html` returns 522; `pradan1.issdc.gov.in/al1/` does not answer in 40 s. Not urgent for SUN-09 (the eclipse comparison can start from the published models and other data). Claude re-checks the site and tells Abhishek when PRADAN is back; no e-mail to ISSDC unless he asks. |


**D17, re-check of 24 December 2026, 22:52 IST** (the check scheduled for 15 Dec 09:47 IST reached this session only now): ISSDC's home page no longer carries the pause notice; it says data can now be had from a new portal, `https://data.issdc.gov.in`, "while access to PRADAN remains adjusted for ongoing operational updates". `pradan1.issdc.gov.in/al1/` answers 403 and `aditya1.html` 404. The new portal answers 200 and serves Aditya-L1 as open directory listings, no login: `al1/data/suit/level1|level2/`, `al1/data/velc/cal|level1|level2/`, `al1/other_downloads/suit/SUIT_UserManual.pdf`, `al1/meta_data/`, by year, month and observation ID. SUIT level 2 has 2026 months 03, 07, 09, 10, 11 (none in August: the 12 Aug 2026 eclipse is bracketed by July and September); VELC level 2 has every month of 2026. So the D13 downloads no longer need Abhishek's PRADAN login: Claude can fetch them, once he agrees.

## D18 · 13 December 2026, 23:31 IST · Abhishek Choudhary

In chat, with three screenshots of Saturn's north polar hexagon (the Cassini 2013 image on Wikipedia, a Google image
search) and the paper Fletcher et al. 2018, *Nat. Commun.* 9, 3564 (doi:10.1038/s41467-018-06017-3), after seeing
World 6's Saturn (no hexagon: the globe north of 75° is a zonal-mean fill; the rings a synthetic profile with generated
noise, computed density waves and hand-picked colours). Quoted as written:

> "Where is this thing? How have you created the Saturn planet visualization? Where is this ring structure? I already
> told you to go realistic the ultra hyper realistic visualization not some toy model or 3-D rendering simlpy for toy or
> playing purpose. Everything must be built on.actual dataset which is available or else leave that object and do not
> build it. If you cannot find the data, that'd fine. Let me know and I will try my best to somehow figure it out by
> asking professors who may have some clue or ask ChatGPT but do not give me toy models. OK? Which has no data support.
> Better we don't build any such thing. Kindly do this now"

| # | Scope | Decision | How it is carried out |
|---|---|---|---|
| D18 | all worlds; first World 6 | Every object and layer is built from an actual, available dataset, or left out. No toy models, no generated or procedural detail in place of data. When data cannot be found, Claude says so and Abhishek looks for it. | Charter rule 13 added. World 6 first: Saturn's rings rebuilt from Cassini occultation profiles (PDS Ring-Moon Systems Node); Saturn's north pole and hexagon from Cassini imaging, dated; the zonal fills and generated cloud detail removed; every other generated layer of World 6 listed and removed or replaced with data. Shown to Abhishek on a research page before anything reaches `main`. The other worlds' illustrative layers are listed for him and handled after World 6. |

Recorded at 23:57 IST (clock).
