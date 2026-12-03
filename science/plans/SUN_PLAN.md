# The Sun as a star project: research plan (3 December 2026)

Abhishek's brief: the most accurate, most realistic Sun we can make, with its surface magnetic field and its corona.
Flares, coronal mass ejections and space weather come later. This plan is research, not code: nothing here is built yet.
Rule 7 of the charter holds: the work starts with the foundations listed under SUN-01 to SUN-04, which were already in
the backlog; SUN-05 to SUN-08 below are added. Every layer carries one of the charter's labels.

## 1. What the Sun in World 6 is today

A sphere with textures, limb darkening and a PFSS field drawn from a quick-look magnetogram. The audit found the field is
not a calibrated coronal inference (SUN-01 to SUN-03), and the PFSS code we used, pfsspy, was archived in August 2023;
its maintained successor is the SunPy-affiliated package sunkit-magex.

## 2. Who models the Sun, and what each offers us

| Group | Code or product | What it does | Open? | Use for us |
| --- | --- | --- | --- | --- |
| Predictive Science Inc. (San Diego; Downs, Linker, Caplan, Mikić) | MAS (thermodynamic MHD corona), POT3D (potential fields, GPU), HipFT/OFT (surface flux transport, GPU) | Data-assimilative, time-evolving corona for the 8 April 2024 eclipse (Downs et al. 2025, Science 388:1306); a long tradition of eclipse predictions, including a live prediction for 12 August 2026 | MAS, POT3D (Apache-2.0), HipFT on GitHub; the eclipse-2024 archive on Zenodo (14889337, 200 GB) is CC BY-NC-ND 4.0 | The reference global corona; POT3D and HipFT as our tools. Derived images from the Zenodo archive need PSI's permission |
| HAO/NCAR and MPS Göttingen (Rempel; Przybylski), with Feng Chen (Nanjing) and Mark Cheung (formerly LMSAL, now CSIRO) | MURaM radiative MHD (GPU port with OpenACC) | From 18 Mm below the photosphere to 113 Mm in the corona over 197 Mm, active regions, flares up to M class, synthetic AIA images (Chen, Rempel & Fan 2022, ApJ 937:91); data-driven runs (Chen et al. 2023) | code availability to be asked; one MURaM flare run (98 × 49 × 49 Mm) is public at the Hinode SDC Europe | Granulation, sunspots and loops at close range; truth for testing |
| Oslo (Carlsson, Hansteen, Gudiksen) | Bifrost | Enhanced-network simulation from the convection zone to the corona, public (Carlsson et al. 2016, A&A 585:A4) | snapshots at the Hinode SDC Europe (FITS, one variable per file) | Chromosphere and transition region at close range |
| CESSI, IISER Kolkata (Nandy) | predictive surface flux transport + coronal field models | Eclipse predictions 2017, 2019, 2024 (Nandy et al. 2018; Bhowmik & Nandy 2018 model) | papers; maps on request | Independent prediction to compare with |
| IISc Bangalore (Prantika Bhowmik) | MHD; magnetofrictional global corona; surface flux transport | Computational modelling of solar and stellar magnetic fields (IISc Physics) | papers | Closest expert. Not contacted: Abhishek will approach her only with substantial, tested work in hand (see section 7) |
| University of Michigan (Sokolov, van der Holst, Manchester) | AWSoM-R in the Space Weather Modeling Framework | 2024 eclipse forecast with several magnetograms (Liu et al. 2025, arXiv:2503.10974) | SWMF is open source | Second MHD corona for comparison |
| KU Leuven (Poedts, Baratashvili) | COCONUT | Full 3-D MHD to 30 R☉; 2024 eclipse (Baratashvili et al., A&A, January 2026) | to be asked | Third MHD corona for comparison |
| ARIES Nainital (Vaibhav Pant) | MHD simulations of eruptions | The background field acting as a "cage" on CMEs (DST release) | papers | Later, for eruptions |
| IUCAA and ISRO (Aditya-L1 SUIT, VELC) | Observations | SUIT near-UV full disc (photosphere, chromosphere), VELC coronagraph | PRADAN (registration) | Observed chromosphere; Indian data in an Indian project |

Observations we would use: SDO/HMI (magnetograms, continuum) and SDO/AIA (EUV), public domain, from JSOC; GONG; Solar
Orbiter PHI and EUI (other viewpoints) from SOAR; SOHO/LASCO and Mauna Loa K-Cor (white-light corona); eclipse images of
8 April 2024 and 12 August 2026; Hinode, IRIS and DKIST for close-range checks.

## 3. The Sun we would build, layer by layer

| Layer | Source | Label |
| --- | --- | --- |
| Visible disc at a chosen date: sunspots, faculae, limb darkening | HMI continuum of that date; limb darkening from Neckel & Labs (1994) | observed |
| Granulation and small-scale texture | MURaM or Bifrost intensity, tiled statistically | simulated (statistics right, not those granules) |
| Surface magnetic field, whole Sun | HMI maps assimilated by HipFT; an age map shows how old each part is (far side modelled) | observed near side, modelled far side |
| Coronal magnetic field | POT3D potential field, then MAS thermodynamic MHD | modelled |
| Corona in EUV and white light | (a) AIA and LASCO/K-Cor images, from Earth's view; (b) images synthesised from the MHD model, from any view | observed; modelled |
| Chromosphere and prominences | SUIT near-UV, GONG Hα | observed |

## 4. Tests (written before any comparison is run)

- **SUN-05 surface:** limb-darkening profile against Neckel & Labs at several wavelengths; granule size and contrast
  distributions against HMI and Hinode SOT at matched resolution; sunspot areas against HMI.
- **SUN-06 field:** POT3D against sunkit-magex on the same map (field difference, divergence, flux balance); open-field
  regions against coronal holes seen in AIA 193 Å (overlap).
- **SUN-07 corona:** synthetic AIA images against the real ones at the same times (correlation, intensity
  histograms); synthetic white light against the eclipses of 8 April 2024 and 12 August 2026 and K-Cor (positions of
  streamers and pseudo-streamers); our MAS run against PSI's published runs for the same rotation.
- **SUN-08 realism without fiction:** every visual layer traced to its source; no artistic brightening the data do not
  support; a side-by-side page shows the observed and modelled Sun at the same time.

Thresholds for each test are fixed in `science/prereg/` before the comparison, as for W4-02 and W6-02. The stages of the
MHD model (section 7) get their own tests.

## 5. Compute

- HipFT and POT3D: on our GPU (both are GPU-accelerated and run well at this size).
- MAS thermodynamic MHD: double precision; the RTX PRO 4000's double-precision speed is a small fraction of its
  single-precision speed, so MAS runs belong on the cluster (CPUs or data-centre GPUs); one rotation at moderate
  resolution first.
- Synthetic images and rendering: GPU.

## 6. Order of work

1. SUN-01/02 (backlog): calibrated HMI and AIA ingestion with metadata; surface maps with coverage and age.
2. SUN-03 with stage M3 (section 7): our own potential-field solver, POT3D and sunkit-magex reproduce each other; pfsspy
   is retired.
3. Stages M1 and M2: the MHD solver on its test problems. This is research groundwork and changes nothing on the page,
   so it does not break rule 7; it can start once the open P0/P1 tasks are done.
4. Stages M4 and M5, with the SUN-05 and SUN-06 tests.
5. Stage M6 against PSI's MAS run for the same rotation and the 2024 and 2026 eclipses (cluster time).
6. Write to PSI about the licence of their archive. Approach Prantika Bhowmik (IISc) only when stages M1 to M4 are built
   and pass their tests, her group's papers on surface flux transport and the coronal field have been read, and there is
   a concrete question to ask (Abhishek, 3 Dec: no contact before there is very good work to show).

## 7. The model built from the MHD equations, stage by stage (Abhishek, 3 Dec)

Abhishek's instruction: model the Sun the hard way where needed, from the MHD equations, built up part by part, and never
a toy animation. So the Sun's field and corona will be computed by a solver we write and verify ourselves, one stage at a
time; nothing is drawn that a stage has not computed, and every stage passes its tests (fixed in `science/prereg/` before
it runs) before the next begins.

The equations (resistive MHD with gravity, thermal conduction, optically thin radiation and coronal heating), from
Priest (2014, *Magnetohydrodynamics of the Sun*) and Goedbloed, Keppens & Poedts (2019): conservation of mass and momentum
with the Lorentz force, the induction equation ∂B/∂t = ∇×(v×B − ηJ) with ∇·B = 0, and the energy equation.

| Stage | What is built | Tested against (before the next stage starts) |
| --- | --- | --- |
| M1 | 1-D finite-volume MHD solver (Godunov type, HLLD Riemann solver of Miyoshi & Kusano 2005) | Brio & Wu (1988) shock tube; linear Alfvén, slow and fast waves (exact speeds); convergence order |
| M2 | 2-D and 3-D, with constrained transport for ∇·B = 0 (Evans & Hawley 1988; Gardiner & Stone 2005) | Orszag-Tang vortex (1979), field-loop advection, magnetic rotor (Balsara & Spicer 1999), circularly polarised Alfvén wave (Tóth 2000); the same runs in Athena++ (Stone et al. 2020) or PLUTO (Mignone et al. 2007); ∇·B at round-off |
| M3 | Potential field in a spherical shell from a magnetogram (Schatten, Wilcox & Ness 1969; Altschuler & Newkirk 1969), our own solver | an exact dipole and multipoles; POT3D and sunkit-magex on the same HMI map |
| M4 | Surface flux transport on the sphere (differential rotation, meridional flow, diffusion, new active regions), after Wang, Nash & Sheeley (1989) and the models of Bhowmik & Nandy (2018) | exact decay of spherical-harmonic modes, exp(−l(l+1)ηt/R²); HMI synoptic maps of later rotations; published polar-field histories |
| M5 | Magnetofrictional evolution of the coronal field driven by M4 (van Ballegooijen, Priest & Mackay 2000; Yeates, Mackay & van Ballegooijen 2008) | force-free test fields; published runs for the same period; filament channels seen in Hα |
| M6 | Global MHD corona: polytropic first, then thermodynamic (heating, Spitzer conduction, radiative losses; Lionello, Linker & Mikić 2009) | PSI's MAS runs for the same rotation (Mikić et al. 2018; Downs et al. 2025); AIA and white-light eclipse images (SUN-07) |
| M7 | Radiative MHD of the photosphere in a small box (granulation), as a learning and test exercise (Stein & Nordlund 1998; Vögler et al. 2005) | MURaM and Bifrost snapshots; granule size and contrast against HMI and Hinode |

What is realistic, said plainly: stages M1 to M5 are within reach of one researcher with our GPU. M6 at the quality of
PSI's MAS is decades of team work; our own M6 will be simpler, and the charter's rule to use mature tools where they
solve the task means MAS (or AWSoM) stays the reference our M6 is compared with, not something we claim to surpass. M7
is for understanding and testing; the page's granulation would come from published MURaM or Bifrost runs unless our box
matches them. Rendering is the last step: images are synthesised from the computed fields and plasma, with the
observations beside them.

## 8. Open questions for Abhishek

- Which date should the Sun show by default: the scene's date (24 November 2026), the 12 August 2026 eclipse (best
  validated), or a live date?
- Is a cluster allocation available for MAS (how many core-hours, which GPUs)?
