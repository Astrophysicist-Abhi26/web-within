# The Web Within: research programme, from the CMB to the neuron (5 December 2026)

Prepared for Abhishek Choudhary with Claude (AI assistance disclosed under rule 12 of the charter). Research branch
`research`, commits 0e2f21b to 453e455. Every number here is either from a recorded check in `science/evidence/` or
from the source linked beside it.

## Summary

- **Black hole (done tonight, for your review).** The page now has a second view, *Thin disc (what if?)*: the disc of
  NASA's and *Interstellar*'s pictures, built from Novikov-Thorne and Page-Thorne physics in true colour, labelled as a
  counterfactual because Sgr A* has no such disc today. Its physics passes on the CPU and on the GPU. Stars can now be
  drawn as true points (`?pts=1`); that method missed one pre-registered limit by 0.13 pixel, so by our own rule the
  old star field stays the default until you decide.
- **Sun (the weakest world).** Today it is a textured sphere with a potential field from quick-look magnetograms. The
  strongest available physics for a corona you can fly around is a published, data-driven thermodynamic MHD solution
  (Predictive Science's MAS, one per Carrington rotation since 1996). It would be rendered as a glowing 3-D volume and
  tested against SDO/AIA and eclipse images of the same date. Non-linear force-free and magnetofrictional fields would
  then add the active regions and the corona's evolution. Prantika Bhowmik (IISc) works on exactly the second part.
- **Galaxy.** Radiative transfer through a 3-D model of stars, dust and gas, tested against observed all-sky maps
  (Planck, HI4PI, the radio sky). The people to learn from are Nirupam Roy (HI and the phases of the ISM), Saurabh Singh
  (the radio sky), Prateek Sharma (the circumgalactic medium and multiphase gas) and, for the Magellanic Clouds,
  Smitha Subramanian at IIA.
- **Superclusters.** Three layers side by side, each labelled: World 1's simulated ΛCDM universe, the observed galaxy
  map (DESI DR1, 18.7 million redshifts), and the inferred digital twin of our neighbourhood (Manticore-Local, 80
  posterior realizations out to about 200 Mpc) with the Cosmicflows-4 flows.
- **CMB.** It has been in the plan since 3 December (FEAT-01 in `NEW_FEATURES.md`) but is not built: charter rule 7
  puts new features after the foundations. The Planck maps are already on your Mac. It is the outer boundary of the
  whole zoom and the field of your own group, so I propose bringing it forward; that needs your OK.
- **The small end.** Worlds 9-12 (eye, retina, cortex) exist and are tested. The physical end of the loop is a photon
  absorbed by rhodopsin, which isomerizes in about 200 femtoseconds; a molecular world is a later option.

## How this programme works

The charter's rules hold at every scale: each layer carries a label (observed, inferred, simulated, modelled,
illustrative); tests and thresholds are written in `science/prereg/` before any run; failures stay in the register; the
live site changes only after your review. "Stunning" is pursued only through better physics, better data and honest
display choices that are stated on the page.

---

## 1. Sgr A* (World 4): what changed tonight and what comes next

### What you will see

The default view is still Sgr A* as it is: a radiatively inefficient flow seen at 230 GHz, the band in which the EHT
imaged it, in the EHT's false colour. A new button, **Thin disc (what if?)**, shows the black hole as the famous
pictures do. A slider sets the inflow from today's value to a quasar's.

Why a counterfactual: Sgr A* swallows about 7 × 10⁻⁹ solar masses a year (EHT 2022, Paper V). At that rate the gas
stays too hot and too thin to cool and settle into a disc. NASA's *Beyond the Brink* describes its disc as a flat,
swirling cloud of hot gas and colours it orange ([NASA SVS 14576](https://svs.gsfc.nasa.gov/14576/)). Our disc answers
a sharper question: what would Sgr A* look like if today's inflow could cool into a thin disc?

### The physics (all in `source/sgra/disc.py` and the page's shader)

- **Disc:** Novikov & Thorne (1973), with the energy flux of Page & Thorne (1974), x = √(r/M):
  F(x) = (3Ṁ/8πM²) · [x − x₀ − (3a/2) ln(x/x₀) − Σᵢ 3(xᵢ−a)²/(xᵢ Πⱼ≠ᵢ(xᵢ−xⱼ)) ln((x−xᵢ)/(x₀−xᵢ))] / (x⁴(x³−3x+2a)),
  where the xᵢ are the roots of x³ − 3x + 2a = 0. Each annulus is a black body with σT⁴ = F, and nothing emits inside
  the innermost stable orbit. I checked the transcription against three later papers that print the same formula
  ([TARTARUS 2026](https://arxiv.org/pdf/2609.08989), [astro-ph/0202361](https://arxiv.org/pdf/astro-ph/0202361)).
- **Light:** g = ν_observed/ν_emitted = 1/(uᵗ(1 − Ωλ)) for circular orbits, Ω = 1/(r^{3/2} + a). A shifted black body
  is again a black body: I_ν = g³B_ν(ν/g, T) = B_ν(ν, gT). So colour and brightness follow from T_obs = gT alone.
- **Colour:** the CIE 1931 colour-matching functions convert each pixel's spectrum to XYZ, which is converted to
  screen colour (sRGB). Exposure, the brightness curve and the star boost are display choices, written on the screen.
- **Numbers:** at today's inflow the hottest ring is 9,970 K at r = 2.9 GM/c². It looks white near the hole and orange
  to red further out. At a tenth of the Eddington rate it is 340,000 K and the disc is a blue-white glare. The orange of
  the famous pictures appears in a real disc only when the inflow is low.
- **Stars as points:** a star is a point, and the lens multiplies its flux by μ = Ω_pixel/|det J|, where J is the
  Jacobian of the map from screen to sky. Each star's flux is spread over its pixel's footprint on the sky (the idea of
  [Bruneton 2020](https://arxiv.org/abs/2010.08735)). The footprint comes from central differences of the ray
  directions, computed in a second pass. The S-stars are on the orbits measured at the VLT (Gillessen et al. 2017;
  S2 from GRAVITY 2020).

### Tests (pre-registered in `science/prereg/W4-07_thin_disc.json`)

| Check | Verdict | Numbers |
| --- | --- | --- |
| P2-BH-DISC, D1 energy identity ∫4πrFE dr = 1 − E_isco | PASS (first run FAIL, kept) | holds to 1e-8 for spins 0-0.998; the failed clause expected a 1/r approach to Newton, but it is r^{-1/2}; amended |
| D2 redshift against its closed form | PASS | CPU 1e-11; GPU 5e-6 (limit 5e-3) |
| D3 colour: illuminant A (2856 K) | PASS | (0.44756, 0.40753) against (0.44758, 0.40745) |
| P2-BH-DISC-GPU, D4 page vs reference | PASS | identical disc masks; radius within 8e-5, temperature within 5e-5 |
| P2-BH-STARS, S1 flux of a lensed star | PASS | far star 0.998; near the shadow +0.4% of the magnification |
| P2-BH-STARS, S2 star images stay points | **FAIL by 0.13 px** | 56 of 57 images 2.0-2.6 px; one 1° from the shadow's edge 3.13 px (limit 3); the old method: 6.8 px and +384% flux |
| P2-BH-GPU (the 230 GHz model) | PASS | unchanged |

**Your decision:** make point stars the default (my recommendation: they beat the old field by every measure,
including the one they narrowly fail), or keep the old field.

### What comes next for the black hole

1. **W4-09, the real flow (GRMHD).** The Illinois v3 library (Dhruv, Prather, Wong & Gammie 2025, ApJS 277, 16) has
   public KHARMA simulations of magnetically arrested discs at spin +0.94. Steps: read the file list in a browser; one
   download command on your Mac; read the HDF5 files in the cloud with a pure-Python reader (pyfive, on GitHub);
   ray-trace 230 GHz images with our Kerr tracer; bake the time-averaged emission into a 3-D texture for the page. Test
   before anything is shown: reproduce the library's published image of the same snapshot (ring diameter within 1%,
   flux within 5%). This gives the filaments and flicker of the EHT's simulation gallery, from physics rather than
   texture.
2. **W4-10, what an eye would see near Sgr A* today.** Thermal electrons alone give almost no visible light. Add a
   κ-distribution (fits of Pandya et al. 2016) normalised to the measured 230 GHz flux and the median 2.2 µm flux from
   GRAVITY, then render in true colour beside the S-stars and the nuclear cluster at their true brightness.
3. **BH-03 flares:** a hot spot on the orbit GRAVITY measured, in the near infrared.

---

## 2. The Sun (World 6): from a textured sphere to a computed corona

### What is wrong now

The Sun is a sphere with textures and limb darkening, and a potential field (PFSS) traced from a quick-look magnetogram.
A potential field has no electric currents, so it cannot hold the twisted, energy-storing structures that make
flares; and nothing in today's corona is computed from plasma physics (density, temperature, emission).

### The physics, from simplest to most complete

1. **Potential field (PFSS).** ∇×B = 0, so B = −∇Φ with ∇²Φ = 0 between the photosphere and a source surface at
   2.5 R☉, where the field is made radial (Schatten, Wilcox & Ness 1969; Altschuler & Newkirk 1969). Fast, but no
   currents.
2. **Force-free fields.** In the low corona magnetic pressure dominates, so the Lorentz force must vanish: ∇×B = αB with
   ∇·B = 0, and α constant along each field line (B·∇α = 0). If α differs from line to line the field is non-linear
   force-free (NLFFF). The review to start from is
   [Wiegelmann & Sakurai 2021, Living Reviews in Solar Physics 18, 1](https://link.springer.com/10.1007/s41116-020-00027-4),
   which covers the Grad-Rubin, optimization, MHD-relaxation and boundary-element methods. The newest method trains a
   neural network to satisfy the force-free and divergence-free equations while matching the observed vector
   magnetogram: NF2 ([Jarolim et al. 2023, Nature Astronomy 7, 1171](https://www.nature.com/articles/s41550-023-02030-9)).
   A global, spherical version has been released as open software ([SOLER project](https://arxiv.org/pdf/2608.24458)).
3. **Surface flux transport (SFT).** The photospheric field is evolved by differential rotation, meridional flow,
   supergranular diffusion and new active regions:
   ∂B_r/∂t = −Ω(θ) ∂B_r/∂φ − (1/(R☉ sin θ)) ∂(v(θ) B_r sin θ)/∂θ + η ∇²_h B_r + S(θ, φ, t).
   It supplies the far side of the Sun, which no telescope on the Earth-Sun line sees.
4. **Magnetofrictional evolution.** The coronal field relaxes toward force-free states while the SFT boundary drives it:
   ∂A/∂t = v × B − ηJ, with the frictional velocity v = ν⁻¹ (J × B)/B² (van Ballegooijen, Priest & Mackay 2000;
   Yeates, Mackay & van Ballegooijen 2008). Unlike a sequence of independent extrapolations it remembers its history,
   so free energy and helicity accumulate. Prantika Bhowmik's 2025 talk showed exactly this over months, with sheared
   arcades that erupt ([IIA solar conference, Jan 2025](https://events.iiap.res.in/event/46/contributions/377/)).
5. **Thermodynamic MHD.** The full equations (mass, momentum with gravity and the Lorentz force, induction, and energy
   with coronal heating, field-aligned Spitzer conduction ∇·(κ₀T^{5/2} b̂ b̂·∇T) and optically thin radiative losses
   n_e n_H Λ(T)) give density and temperature as well as B, and so predict what is seen. PSI's MAS code is open source (github.com/predsci/mas, as the data note of
   [arXiv:2603.07171](https://arxiv.org/pdf/2603.07171) states). Its MHDWeb database covers the SOHO and SDO eras with
   over a thousand runs indexed by Carrington rotation
   ([PSI poster](https://cpaess.ucar.edu/sites/default/files/poster-pdf-punch-6/downs-punch6.pdf)). The Python package
   psipy loads those runs ([docs](https://psipy.readthedocs.io/en/0.2.0/guide/getting_started.html)). Its time-dependent,
   data-assimilative run for the 8 April 2024 eclipse is the current state of the art (Downs et al. 2025, Science; run
   archive on [Zenodo](https://zenodo.org/records/14889337)).

### What the eye and the telescopes see (forward modelling)

- **EUV (SDO/AIA):** I = ∫ n_e² K_AIA(T) ds along each ray, where the temperature response K_AIA comes from the CHIANTI
  atomic database. HAO's [FORWARD](https://www2.hao.ucar.edu/modeling/FORWARD) toolset does this for EUV, white light
  and radio, and is a reference to test ours against.
- **White light (eclipses, coronagraphs):** electrons scatter photospheric light (Thomson scattering), so the K-corona's
  brightness is a line-of-sight integral of n_e weighted by the scattering geometry (van de Hulst 1950; Billings 1966).
- **Disc:** the HMI continuum of the chosen date (observed sunspots and faculae) with measured limb darkening; Aditya-L1
  SUIT's near-UV images of the photosphere and chromosphere, calibrated and public since 2025
  ([SUIT data release](https://solarnews.aas.org/2025/suit-aditya-l1-data-publicly-available/)): Indian data for an
  Indian project.

### The plan (new items SUN-09 to SUN-11; the own-solver stages M1-M7 of `SUN_PLAN.md` continue as groundwork)

| Item | What | Label | Test, fixed before running |
| --- | --- | --- | --- |
| SUN-09 | The corona as a 3-D glowing volume from PSI's MAS solution for the chosen Carrington rotation: EUV (171, 193 Å) and white light computed in the browser by ray marching through n_e and T; field lines traced through its B | modelled (published MHD) | From Earth's direction the synthetic AIA images correlate with the real ones of that date above a threshold we set; streamer positions against LASCO/K-Cor or eclipse images within a set angle |
| SUN-10 | Active regions: NLFFF with NF2 from HMI vector magnetograms (SHARPs), embedded in SUN-09's volume | modelled | Projected field lines against loops traced in AIA 171 Å; the force-free and divergence metrics NF2 reports |
| SUN-11 | The visible and near-UV disc: HMI continuum, SUIT filters | observed | Limb darkening against Neckel & Labs; plate scale and timing |

Data to download on your Mac (one command each, sizes checked first): the MAS run for the chosen date from MHDWeb;
AIA and HMI images of that date from JSOC; SUIT images from PRADAN (needs your registration, which only you can do).

### People and what to bring them

- **Prantika Bhowmik** (Assistant Professor, IISc Physics: MHD, computational modelling of solar and stellar magnetic
  fields, magnetic topology; [profile](https://physics.iisc.ac.in/people/prantika-bhowmik/)). Her line, SFT driving a
  magnetofrictional corona, is item 3-4 above. Bring her SUN-09 finished and tested, plus one concrete comparison:
  PFSS, MAS and (with her) a magnetofrictional corona for the same date. Compare open flux, coronal-hole boundaries
  against AIA 193 Å, and the streamer belt against eclipse images. Ask whether her model outputs for that date could be
  shared and which observables she would trust most.
- **Aditya-L1 teams** (SUIT at IUCAA; VELC at IIA): data are public on PRADAN. Their user manuals are the first
  reading.

---

## 3. The Milky Way (World 4) and its gas: radiative transfer

### What it is now

World 4's light and dust start from ESA's Gaia-based artist's illustration: a forward-rendered picture, not an inverse
result. The plan of 3 December already replaces the dust within 1.25 kpc with Edenhofer et al.'s (2024) inferred 3-D
dust map and its posterior samples.

### The physics

- **Radiative transfer equation:** dI_ν/ds = −(κ_ν + σ_ν) I_ν + j_ν + σ_ν ∫ Φ(Ω, Ω′) I_ν(Ω′) dΩ′ (absorption,
  emission, scattering). For dust in a whole galaxy it is solved by Monte Carlo. The standard open code is SKIRT (Camps
  & Baes 2015, 2020).
- **A Milky Way already modelled this way:** Popescu et al. (2017) and Natale et al. (2022) fitted an axisymmetric
  radiative-transfer model of the Galaxy's stars and dust to the near-infrared to submillimetre all-sky maps (COBE,
  IRAS, Planck) ([Paper II](https://arxiv.org/abs/2111.02180)). Seen from outside, that model is a physically based
  replacement for the illustration.
- **Neutral hydrogen (21 cm):** T_b = T_s(1 − e^{−τ}) + T_bg e^{−τ}, with optical depth τ ∝ N_HI/(T_s Δv). The
  all-sky HI4PI survey is the observed map. Nirupam Roy's group measures what this simple formula hides: the cold and
  warm phases, their spin temperatures and the turbulence power spectrum
  ([e.g. Choudhuri & Roy 2019](https://eprints.iisc.ac.in/view/people/Roy=3ANirupam=3A=3A.html)).
- **Radio continuum:** Galactic synchrotron, brightness temperature T ∝ ν^β with β near −2.5 to −3. The Global Sky
  Model gives the diffuse sky from 10 MHz to 5 THz from 29 surveys
  ([Zheng et al. 2017](https://ar5iv.labs.arxiv.org/html/1605.04920); Python: pygdsm). This same Galactic glow is the
  foreground that hides the cosmic-dawn 21-cm signal, about 10⁵ times brighter. Saurabh Singh's SARAS 3 measured
  through it and ruled out the EDGES claim ([Nature Astronomy 2022](https://www.nature.com/articles/s41550-022-01610-5)).
- **The gas around the Galaxy (CGM):** hot halo gas condenses into cold clouds when its cooling time falls below about
  ten free-fall times (Sharma et al. 2012; McCourt et al. 2012). That is Prateek Sharma's field: multiphase gas, cosmic
  rays and conduction, with MHD simulations ([homepage](https://physics.iisc.ac.in/~prateek/)).
- **A correction on who works on what:** the Magellanic Clouds themselves are studied at IIA by Smitha Subramanian
  (structure and kinematics of the LMC and SMC; VMC and 4MOST surveys)
  ([IIA profile](https://www.iiap.res.in/people/profile/academic/smitha-subramanian/)). Prateek Sharma's work is the
  circumgalactic medium and multiphase gas, which includes gas like the Magellanic Stream.

### The plan

| Item | What | Label | Test |
| --- | --- | --- | --- |
| MW-10 | The Milky Way seen from outside, rendered from the published radiative-transfer model (stars, dust, scattering) instead of ESA's illustration | modelled | The same model seen from the Sun reproduces the COBE/DIRBE and Planck all-sky maps it was fitted to; held-out bands as the real test |
| MW-11 | "Radio eyes": the sky at 21 cm (HI4PI), 408 MHz and any frequency (GSM2016) as switchable layers from Earth and in World 4 | observed | GSM at 408 MHz against the Haslam map |
| MW-12 | The Magellanic Clouds and Stream as observed (positions and HI) | observed | Distances and proper motions against published values |

Questions to bring: Nirupam Roy (how to show the cold and warm HI phases honestly in 3-D); Saurabh Singh (which radio
maps are calibrated well enough to show as "observed"); Prateek Sharma (what a visitor flying out of the disc would
see of the CGM); Smitha Subramanian (the best 3-D structure of the Clouds).

---

## 4. Superclusters and the cosmic web (Worlds 1-3)

### What exists

World 1 is a statistical ΛCDM realization (a 500 h⁻¹ Mpc periodic box), not our Universe. World 2 shows Laniakea from
the Cosmicflows-4 basins and flow lines, 2MRS and Manticore. World 3 shows the Local Group.

### What the literature and data offer now

- **The observed map:** DESI DR1 has high-confidence redshifts for 18.7 million objects (13.1 million galaxies and 1.6
  million quasars), the largest set of extragalactic redshifts ever assembled
  ([DESI DR1](https://data.desi.lbl.gov/doc/releases/dr1/)).
- **The inferred digital twin:** Manticore-Local fits a physical structure-formation model (BORG) to the 2M++ galaxies
  and returns a posterior ensemble of constrained simulations of the local Universe
  ([McAlpine et al. 2025, MNRAS 540, 716](https://arxiv.org/abs/2505.10682)). It now has 80 realizations out to about
  200 Mpc, plus a public catalogue of 401 cluster associations with posterior masses and positions
  ([data access](https://digitaltwin.fysik.su.se/data-access.html)).
- **Flows and basins:** Cosmicflows-4 and the basins of attraction of Valade et al. (2024), already in World 2. Their
  result that Laniakea may belong to a larger basin should be shown as a probability.
- **Visual references:** Pomarède's SDvision maps (Pomarède et al. 2017) and the phase-space sheet rendering of
  simulations (Abel, Hahn & Kaehler 2012), both in the 3 December survey.

### The plan

| Item | What | Label | Test |
| --- | --- | --- | --- |
| LSS-01 | DESI DR1 galaxies and quasars placed in 3-D (redshift space), shown beside World 1's simulated web at the same scale | observed | Positions from catalogue coordinates; the two-point function of the shown sample against DESI's published one |
| LSS-02 | The local 200 Mpc from Manticore-Local: density and clusters with their posterior spread (several realizations, or mean and scatter) | inferred | Cluster positions against the public catalogue; velocity field against CF4 |
| LSS-03 | World 1 drawn from the phase-space sheet, so caustics and sheets are physical | simulated | Stream counts and density against a standard estimator on the same run |

---

## 5. The CMB: the outer edge of the zoom

### Where it stands

It is in the plan as FEAT-01 (`science/plans/NEW_FEATURES.md`, 3 December), with a check that can run now:
P2-CMB-DIPOLE tests our frame against Planck's dipole. It has not been built because charter rule 7 puts new features
after the foundations. The Planck PR3 maps (14 GB) are already in your Cosmic_Web folder.

### The physics to show

- **Last scattering:** at z ≈ 1090 the Universe became transparent. Its comoving distance is D_M = r_*/θ_* ≈
  144.43 Mpc / 0.0104109 ≈ 13.9 Gpc (Planck 2018 values). That is about 19 times World 1's box (500 h⁻¹ Mpc = 742 Mpc).
- **Temperature and dipole:** T₀ = 2.72548 K. The dipole, 3362 µK, is our own motion: 369.8 km/s relative to the CMB.
- **Anisotropies:** about 1 part in 10⁵. On large scales the Sachs-Wolfe effect, ΔT/T = Φ/3, shows the potential wells
  from which World 1's structures grew. The acoustic peaks come from sound waves in the photon-baryon fluid before
  last scattering; CAMB and CLASS compute them.
- **Data:** Planck PR3 component-separated maps (Commander, NILC, SEVEM, SMICA; HEALPix N_side = 2048) and the final
  reprocessing PR4 (NPIPE)
  ([Planck Legacy Archive](https://wiki.cosmos.esa.int/planck-legacy-archive/index.php/CMB_maps),
  [PR4](https://data.cmb-s4.org/planck_pr4.html)).

### How it would sit in The Web Within

1. In every world: our microwave sky as a background sphere in Galactic orientation, with three settings: raw (dipole
   dominated), dipole removed, and the Galaxy masked. Label: observed. It is direction-only, as a sky at that distance
   is for any camera position in Worlds 2-12.
2. Zooming out of World 1: the last-scattering sphere at 13.9 Gpc with World 1's box drawn inside it to scale, so you
   see how small even the cosmic-web world is. The page must say that the map is our sky; World 1's simulated universe
   would have its own.
3. Tests: P2-CMB-DIPOLE first; then the displayed map's power spectrum, after downsampling, against Planck's own, to
   prove nothing was corrupted; the dipole's direction to orient the sphere.

### People

- **Rajeev Kumar Jain** (IISc; inflation, the CMB, primordial magnetic fields and gravitational waves): your own
  group ([profile](https://astron-soc.in/viewdetails/291)).
- **Pravabati Chingangbam** (IIA; CMB, large-scale structure and reionization, studied with Minkowski tensors) has
  applied the same tools to the statistical isotropy of Planck maps and to the 408 MHz Haslam map
  ([IIA profile](https://www.iiap.res.in/people/profile/academic/pravabati-chingangbam/)).

**Proposal:** bring FEAT-01 forward now. It is the boundary condition of the whole zoom, the data are on your disk, and
it is the field you work in. Your OK is needed to set rule 7 aside for this one item.

---

## 6. The small end: from the eye to the molecule

Worlds 9-12 (the stargazer, the eye, the retina, neurons of V1) exist and are tested (P2-RETINA, P2-NEURON). Physically,
the loop closes where a photon from the sky is absorbed by rhodopsin in a rod. Its 11-cis retinal isomerizes to
all-trans in about 200 femtoseconds ([Schoenlein et al. 1991, Science 254, 412](https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_743502949)),
passing through a conical intersection observed directly by Polli et al.
([2010, Nature 467, 440](https://www.nature.com/articles/nature09346.pdf)). A molecular world built from a rhodopsin
crystal structure in the Protein Data Bank would be the honest last step: a labelled change of scale, as Moliverse does
inside OpenSpace. It comes after the foundations (rule 7).

---

## 7. Order of work, decisions and downloads

**Weeks 1-4 (each item starts with its pre-registration):**

1. Week 1: your review of the black hole; the GRMHD file list and a download script (W4-09); the Sun's date chosen and
   the MAS run, AIA and HMI images fetched (SUN-09); P2-CMB-DIPOLE.
2. Week 2: GRMHD images and their reproduction test; SUN-09's forward model and its comparison with AIA; the CMB sphere
   if you approve.
3. Week 3: MW-10 (the Galaxy from the radiative-transfer model); LSS-01 (DESI DR1 layer).
4. Week 4: write-ups of the passed items; contact Prantika Bhowmik with SUN-09 in hand; then the others with their
   items.

**Decisions for you:**

- [ ] Point stars as the default (S2 missed by 0.13 px; the old field fails it at 6.8 px)?
- [ ] The thin-disc view on the live site once you have reviewed it?
- [ ] Bring the CMB (FEAT-01) forward, setting rule 7 aside for it?
- [ ] Which date for the Sun: the scene's date (24 November 2026), the 12 August 2026 eclipse, or the 8 April 2024
      eclipse (best validated, with PSI's published run)?
- [ ] Approve the downloads as each script reports its size.
- [ ] Register on PRADAN (ISRO) for Aditya-L1 data, if you want SUIT's images (only you can register).

## Sources

All links above; in addition: Page & Thorne (1974) ApJ 191, 499; Novikov & Thorne (1973), in *Black Holes* (Les
Houches); Bardeen, Press & Teukolsky (1972) ApJ 178, 347; Gillessen et al. (2017) ApJ 837, 30; GRAVITY Collaboration
(2020, 2022); EHT Collaboration (2022) ApJL 930, L12-L17 (Sgr A* Papers I-VI) and (2024) ApJL 964, L25-L26 (Papers
VII-VIII); Yelda et al. (2014) ApJ 783, 131; Pandya et al. (2016) ApJ 822, 34; Dhruv et al. (2025) ApJS 277, 16;
Wiegelmann & Sakurai (2021); Jarolim et al. (2023); Downs et al. (2025) Science; Popescu et al. (2017) MNRAS 470, 2539;
Natale et al. (2022) MNRAS; Zheng et al. (2017, MNRAS); Singh et al. (2022, Nature Astronomy, doi:10.1038/s41550-022-01610-5);
McAlpine et al. (2025) MNRAS 540, 716; DESI Collaboration (2025) DR1; Planck Collaboration (2020) A&A 641, A6;
Schoenlein et al. (1991); Polli et al. (2010).
