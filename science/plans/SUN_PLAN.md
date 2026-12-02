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
| IISc Bangalore (Prantika Bhowmik) | MHD; magnetofrictional global corona; surface flux transport | Computational modelling of solar and stellar magnetic fields (IISc Physics) | collaborator | Closest expert; advice on SFT and the coronal field; possible co-supervision |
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

Thresholds for each test are fixed in `science/prereg/` before the comparison, as for W4-02 and W6-02.

## 5. Compute

- HipFT and POT3D: on our GPU (both are GPU-accelerated and run well at this size).
- MAS thermodynamic MHD: double precision; the RTX PRO 4000's double-precision speed is a small fraction of its
  single-precision speed, so MAS runs belong on the cluster (CPUs or data-centre GPUs); one rotation at moderate
  resolution first.
- Synthetic images and rendering: GPU.

## 6. Order of work

1. SUN-01/02 (backlog): calibrated HMI and AIA ingestion with metadata; surface maps with coverage and age.
2. SUN-03: POT3D and sunkit-magex reproduce each other; replace pfsspy.
3. SUN-05 surface layer; SUN-06 field tests.
4. One MAS rotation on the cluster; SUN-07 against PSI's run and the 2026 eclipse.
5. Talk to Prantika Bhowmik (IISc) early, with steps 1-3 in hand; write to PSI about the licence of their archive.

## 7. Open questions for Abhishek

- Which date should the Sun show by default: the scene's date (24 November 2026), the 12 August 2026 eclipse (best
  validated), or a live date?
- Is a cluster allocation available for MAS (how many core-hours, which GPUs)?
