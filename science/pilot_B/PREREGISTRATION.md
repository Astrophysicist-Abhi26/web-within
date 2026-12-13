# Pilot B pre-registration: what can a stargazer see?

Status: **frozen** when this file is committed. Its SHA-256 is recorded in `science/evidence/P2-PILOTB-FREEZE/`
by `science/checks/prereg_freeze.py`. Nothing in this pilot has been fitted to photometer or Globe at Night data
before the freeze. Approved by Abhishek Choudhary on 3 December 2026 (decision D6), with the pass marks below.

Amendments: allowed only before the primary test is run, dated, committed, and listed at the end of this file with
the reason. The primary test is run once.

## 1. Question

Citizen observers report the night sky brightening by 7-10% a year (Kyba et al. 2023, Science), while satellites see
about 2% a year. Can a per-night forward model, from lamps to the zenith, predict the night-sky brightness measured by
photometers it never saw better than the published models? If it can, can the same model, with each observer's
adaptation and nearby glare as unknowns, account for the Globe at Night trend?

## 2. Hypotheses

**H1 (primary).** A per-night forward model (VIIRS night lights with lamp spectra and emission angles, aerosols, the
Moon from our own ephemerides, and the natural sky from Gaia-based starlight, zodiacal light and airglow) predicts the
zenith night-sky brightness at held-out photometers better than the baselines in section 5.

**H2 (secondary).** With each observer's dark adaptation and nearby glare as latent variables, the H1 model predicts
the Globe at Night limiting magnitudes of 2022-2025 better than the baselines in section 5, and its posterior splits
the trend among spectrum, emission angle, glare and where and when people observed.

H2 is tested only if H1 passes. If H1 fails, H2 is reported as exploratory, with no pass or fail.

## 3. Data

| Data | Use | Source | Licence |
| --- | --- | --- | --- |
| TESS-W photometer network, monthly files 2016-2025 | fitting and the primary test (zenith brightness, sky and ambient temperature) | STARS4ALL community on Zenodo; GUAIX archive | CC BY 4.0 |
| Globe at Night reports 2006-2025 | H2 | globeatnight.org yearly CSV files | open, with attribution |
| GaN-MN (SQM-LE) monthly files | secondary check only | globeatnight.org/gan-mn | open, with attribution |
| VIIRS Black Marble VNP46A2 (daily), VNP46A3/A4 (monthly, yearly) | emission | NASA LAADS DAAC (Earthdata token) | NASA open data |
| Aerosol optical depth (MERRA-2 or CAMS) | propagation | NASA GES DISC or Copernicus | open |
| Moon and Sun positions | night selection, moonlight | our ephemerides (JPL Horizons-validated) | - |
| Natural sky (GAMBONS model, Gaia starlight) | natural background | Masana et al. 2020; Gaia DR3 | open |

Every file is listed with its URL in `scripts/datasets.tsv` (or downloaded by `scripts/get_pilot_b.sh`) and its
SHA-256 is recorded when the data are frozen (section 7).

## 4. Units, split and selection (fixed now)

**Unit.** One station-night: the median zenith brightness, in mag/arcsec² in the TESS-W band, of the readings that
pass the selection below. A station-night needs at least 10 such readings.

**Selection of readings.** Sun below −18°; Moon below −5° (moonless); the TESS-W infrared sensor's ambient minus sky
temperature at least 20 °C (clear); readings flagged as faulty by the archive removed. The baselines are clear-sky,
moonless models, so H1 is judged on clear, moonless nights only. Cloudy and moonlit nights are kept for candidate C.

**Stations.** A photometer's archive name is hashed with SHA-256; the hash read as an integer, modulo 3, puts it in the
held-out group (0) or the fitting group (1 or 2). Stations that move by more than 1 km get a new name (name + move
date) and are hashed again.

**Years.** Fitting years 2016-2021; test years 2022-2025.

**Sets.**
- F (fitting): fitting stations, fitting years. All parameters, including any calibration offsets, are fitted on F only.
- T1 (primary test): held-out stations, test years. Unseen places and unseen years.
- T2 (secondary): held-out stations, fitting years. T3 (secondary): fitting stations, test years.

A station enters a set if it has at least 30 station-nights in it.

## 5. Baselines (matched resources)

Each baseline gets the same calibration freedom as our model: one additive zero-point per model, fitted on F, to
convert to the TESS-W band.

- **B0, empirical.** Linear regression, fitted on F, of zenith brightness on the logarithm of the mean VIIRS radiance
  within 1, 5, 25 and 100 km of the station (annual composite of the same year). The strongest simple competitor.
- **B1, world atlas.** Falchi et al. (2016) artificial zenith brightness plus the natural sky of section 3.
- **B2, Duriscoe et al. (2018).** Their VIIRS-based model, computed with the VIIRS composite of the same year.
- **B3, for H2 only.** The rate model of Bará et al. (2025); and a straight-line extrapolation of the 2011-2021 Globe
  at Night trend.

## 6. Metrics and pass marks (decision D6)

**H1, on T1.** Error = predicted minus measured, per station-night.
- MAE per station, then averaged over stations with equal weight (dense stations do not dominate).
- Bias (mean error) and the 68% and 95% coverage of our model's predictive intervals, pooled over station-nights.
- Uncertainty: 1,000 bootstrap resamples of stations (seed 20261203).

H1 **passes** only if all three hold:
1. our MAE ≤ 0.75 × the lowest baseline MAE (B0, B1, B2) on T1, at the point estimate;
2. the upper end of the 95% bootstrap interval of that ratio is below 1.0;
3. the coverage of the 68% and 95% intervals is within 5 percentage points of nominal (63-73% and 90-100%).

Anything else is a **fail**. T2 and T3 are reported in the same way, as information only.

**H2, if H1 passed.** The same three conditions, with errors in naked-eye limiting magnitude for the 2022-2025 Globe at
Night reports (station-weighting replaced by equal weight per 1° × 1° cell), against B3. The shares of the trend from
each cause are reported with their posterior intervals, with no pass mark.

## 7. Procedure and blinding

1. Download; record every file's SHA-256 (`science/evidence/P2-PILOTB-DATA/`).
2. Split by the rules of section 4; move the T1 data into `pilot_B/sealed/` and record its SHA-256. Until the primary
   test, code reads F only; summaries of T1 are limited to counts.
3. Analytic tests (experiment E-A): single scattering in a uniform atmosphere against the analytic solution, before
   any fit.
4. Fit on F. Write and commit the evaluation script before unsealing.
5. Unseal and run the primary test once; record it with `common.record` (check P2-PILOTB-H1).

## 8. Stop rule

- H1 fails: stop. Write up the negative result with the code and the data processing; no new features follow from it.
- H1 passes, H2 fails: write up H1; report H2 as a negative result.
- Six weeks of work at most. If the data are not complete at the end of week 2, Abhishek decides whether to go on; the
  plan is not silently extended.

## 9. What a pass would and would not show

A pass would show a better zenith-brightness prediction on clear, moonless nights at unseen stations and years. It
would not show that the model explains the Globe at Night trend (that is H2), nor anything about cloudy nights
(candidate C), nor anything at sites unlike the TESS-W network (mostly Europe; the coverage map goes with the result).

## Amendments

**Amendment 1 · 13 December 2026** (proposed on 4 December 2026 in `VIIRS_PLAN.md`, before any VIIRS file was
downloaded; approved by Abhishek Choudhary on 13 December 2026, decision D15 in `science/DECISIONS.md`).
H1 uses the VIIRS Black Marble yearly composites (VNP46A4, Collection 2) only, for every year's emission. The daily
(VNP46A2) and monthly (VNP46A3) composites listed in section 3 are not downloaded: LAADS serves whole tiles only, and
for the stations' tiles over 2016-2025 they would be about half a terabyte (monthly) to several terabytes (daily).
Reason: storage and transfer, not results. The baselines (section 5) are unchanged; they use annual composites already.
The change narrows what our model may use, so it cannot favour our model. Made before any fit, and before any
photometer brightness has been used for anything.
