# World 6 (the Solar System) against decision D18: what is data, what was not

Decision D18 (13 December 2026, charter rule 13): every object and layer is built from an actual, available dataset, or
left out; no toy models, no generated detail in place of data. This is the audit of World 6's engine
(`source/solar-system/`) made the same night, and what was done about each item.

Status words: **data** (built from a dataset, nothing invented), **removed** (generated, taken out), **replaced** (rebuilt
from data), **open** (not yet data; listed for Abhishek, with the data that could replace it).

## Removed on 14 December 2026 (commit on `research`)

| Element | What it was | Now |
|---|---|---|
| Craters and regolith below each map's resolution (rocky and icy worlds, Mars) | generated in a power-law size distribution | removed: a map shows what it resolves and nothing finer |
| Giant planets' cloud structure below the map (zonal streaks, eddies, Great Red Spot spiral) | generated, "carried by the flow" | removed |
| Giant planets' bands carried east-west by zonal winds | wind nodes read by eye from published profiles; motion counted from page load | removed: the clouds stay where the maps put them |
| Venus's and Titan's cloud-deck texture | generated | removed |
| Earth's cumulus puffs inside partly cloudy VIIRS pixels | generated | removed: clouds as VIIRS measured them |
| The Sun's granulation, supergranular network, sunspot fine structure (penumbral filaments, umbral dots) | generated from convection and spot physics | removed: SDO/HMI's continuum and magnetogram only |
| Saturn's ring spokes | generated (their places are not known) | removed |
| Saturn's ring particles ("Inside Saturn's A ring" view) | generated from measured size distribution | removed, with the view |
| Saturn's A/B-ring wake brightness asymmetry | an amplitude chosen by hand | removed (real, measured; to come back from published wake parameters, e.g. Jerousek et al. 2016) |
| Saturn's ring "clumpy layer" lit-face formula | ad hoc | replaced by the classical single-scattering layer |
| The corona's plume rays in coronal holes | a hash-noise pattern | removed (commit e1f1376, 14 Dec); coronal holes keep the model's uniform 1/4 brightness |

## Replaced from data on 14 December 2026

| Element | Before | Now |
|---|---|---|
| Saturn's globe north of 72 N, handed over from 66 N (the hexagon) | zonal-mean fill | Cassini ISS WAC RED/GRN/BL1, 26 Apr 2017 01:31-05:41 UTC (25 triplets), CISSCAL I/F, map-projected with SPICE, frames re-navigated (mosaic polar5; prereg W6-SAT, amendments 2-4) |
| Saturn's band 4-12 N (behind the rings from Earth in 2026) | zonal-mean fill | Hubble OPAL 29 Aug 2025 |
| Saturn's colours | OPAL colour preview recoloured toward a target, contrast x0.35 | natural colour from OPAL's calibrated per-filter maps (five filters 395-763 nm, CIE 1931, D65) |
| Saturn's moons in transit | painted out along latitude | taken from OPAL's second rotation of the same day |
| Saturn's 62-75 N, where Hubble's view ends (OPAL's saw-toothed edge and its colour trails) | used as delivered (a comb of blue and orange teeth at ~288 E, hair around the hexagon's collar) | each OPAL rotation used only south of the bases of its own teeth; 2026b in 2026a's dip; Cassini 2017 elsewhere near the teeth (14 Dec 2026, `compose_globe.py LIMB=teeth`; FRINGE INFO) |
| Saturn's ring structure | literature bands + generated noise + computed density waves | Cassini UVIS beta Cen occultation, 1-km bins (PDS COUVIS_8001); checked against VIMS (PASS) |
| Saturn's ring colours and phase behaviour | hand-picked colours, w0 = 0.55, ad hoc phase function | particle albedo, colour and phase-function exponent per radius from calibrated Cassini ISS images at two phase angles |

## Open: not yet data (left in, labelled, for Abhishek to decide; each could be rebuilt from the data named)

| Element | What it is now | Data that exist | Proposal |
|---|---|---|---|
| Jupiter's poles (> 72 deg) | generated caps (zonal fill darkened, texture mirrored) | Juno JunoCam (PDS RMS Node `JNOJNC_0xxx`), Cassini ISS 2000-01 maps (PDS Atmospheres, Li et al. 2023) | rebuild from JunoCam perijove images with SPICE, as Saturn's pole |
| Jupiter's map longitude | whole map shifted with the Great Red Spot's measured drift | OPAL map of a stated day | show the map's own day, or drift the GRS only |
| Uranus's south (turned away in 2026) | zonal-mean fill | Voyager 2 (1986), Hubble/Keck of the 2000s-2010s | fill from the nearest epoch that saw it, dated, or leave dark and say so |
| Neptune north of 30 deg | zonal-mean fill | Voyager 2 (1989), Hubble OPAL earlier years | as Uranus |
| Rings of Jupiter, Uranus, Neptune | literature optical depths with hand-picked colours and phase constants | Uranus: occultation profiles (French et al.; PDS); Jupiter: Galileo/New Horizons phase curves (Throop et al. 2004); Neptune: Voyager/Keck/JWST | rebuild each from those, or draw optical depth only with a published albedo |
| Saturn's D, E, G rings | not drawn (after D18) | Cassini ISS/VIMS images (Hedman et al.) | build from their published radial profiles |
| Mars colour | Viking MDIM scaled per channel to Mars's measured colour | the scaling uses a measured disk colour | keep as "calibrated to measured colour", or use a calibrated colour mosaic |
| Minnaert exponent of the giant planets | one k per planet (Saturn 0.90) | OPAL's per-filter k (Saturn 2026: 0.40 at 395 nm to 0.86 at 467 nm, 0.80 at 631 nm) | per-channel k from OPAL's tables |
| The Sun's corona and solar wind | PFSS field from quick-look HMI magnetograms; Baumbach brightness profile rescaled; WSA wind | models with data inputs (labelled modelled) | SUN-09: compare with the 12 Aug 2026 eclipse and the published MAS/COCONUT predictions |

## Data already (no change needed)

Planetary and moon maps from missions (USGS, PDS); shapes of small bodies (PDS/NAIF); orbits (JPL Horizons, SBDB,
Astronomy Engine); 147 comets from the JPL Small-Body Database (the asteroid layer draws SBDB orbits when its catalogue
file is shipped; the current build ships none, so no belt is drawn - nothing illustrative); stars (HYG, Gaia via
Stellarium); the Milky Way sky map; Earth's Blue Marble, VIIRS clouds and Black Marble lights (different dates, labelled);
the Sun's photosphere from SDO/HMI.
