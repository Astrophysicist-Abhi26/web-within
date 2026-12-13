# Pilot B: which VIIRS night lights are kept, and why

4 December 2026. Written before any VIIRS file was downloaded and before any fit. It sets out what
`scripts/get_pilot_b.sh` fetches from NASA's Black Marble archive and what it keeps. Code: `source/datasets/viirs_trim.py`
and `pilot_b_fetch.py` (`viirs`); tests: `source/datasets/tests/test_viirs.py`.

## What the pre-registration needs from VIIRS

| Use | Needs | Source in the pre-registration |
| --- | --- | --- |
| Baseline B0 | mean radiance within 1, 5, 25 and 100 km of each station, annual composite of the same year | section 5 |
| Baseline B2 | Duriscoe et al. (2018) model with the annual composite of the same year: radiance summed over 300 km, weighted by d^-α with α = 2.3 (d/350 km)^0.28 (their Eq. 11, Method 1) | section 5 |
| H1 model | emission around each station, with its angular behaviour (near-nadir and off-nadir composites) | section 2 |

Falchi et al. (2016), baseline B1's atlas, integrates sources up to 195 km. Our model needs no more than B2 does.

## What is kept

Product: VNP46A4 (yearly), Collection 2 (LAADS archive 5200), 2016-2025, every tile within 300 km of a station.
The 211 stations of `data/pilot_B/stations.csv` (SHA-256 `df96659a…`, 3 December) touch 88 tiles; 46 of them hold a
station, the others are neighbours.

| Zone | Radius | Resolution | Layers |
| --- | --- | --- | --- |
| 1 | 100 km | full, 15 arc seconds (about 460 m) | AllAngle snow-free radiance with its count, quality and standard deviation; NearNadir and OffNadir snow-free radiance with their quality; AllAngle snow-covered radiance with its quality; land/water mask |
| 2 | 300 km | 8 × 8-pixel blocks (2 arc minutes, about 3.7 km) | for the four radiance layers: sum and count of valid pixels, and the count of those with quality 0 |

Both zones are built from whole blocks and are conservative: a block is kept if its centre is within
R + 0.5% R + 0.5 km + (block centre-to-corner distance) of a station, so every pixel within R is kept on the sphere or
the ellipsoid. Zone 1 makes B0 exact. In zone 2 the B2 weight changes by at most ±4% across a block at 100 km and less
farther out; B2 and our model will use the same block sums beyond 100 km and full pixels within it.

Per year: 20.5 million zone-1 pixels in 61 tiles and 1.80 million zone-2 blocks in 88 tiles. Kept on disk: at most
7.6 GB for ten years uncompressed; with gzip and byte shuffling, probably 2-4 GB (measured during the run, which stops
if the rest would not fit beside 8 GB of free space). To transfer: 88 tiles × 10 years of 70-145 MB files, about 90 GB.

## How the trim runs

For each tile-year: download (size checked against the archive listing, SHA-256 taken while downloading), check the
file's lat/lon arrays and tile numbers against the 15-arc-second grid, trim, write, read the trimmed file back and
compare it bit for bit with the source (zone 1) and with block sums recomputed from the source (zone 2); only then
delete the source. Before any download the same steps run on a synthetic tile with the real h5py, together with a
brute-force check that every pixel within range lies in the masks. `viirs/index.csv` holds, per tile-year, the source
file name, size and SHA-256 and the trimmed file's size and SHA-256; `viirs/archive_listing.json` what the archive
held; `viirs_plan.json` the tiles, radii, layers and the checksums of the scripts and the station list. If stations
are added (the UCM files for 2020-2025, NOV-03), a rerun fetches only the tiles whose zones grew.

## Not downloaded, and why

- **VNP46A3 monthly and VNP46A2 daily composites.** As whole tiles they are roughly half a terabyte (monthly) and
  several terabytes (daily) for the stations' tiles over ten years, and LAADS serves whole tiles only. The baselines use
  annual composites by pre-registration; our model will too unless a subsetting route (LAADS OPeNDAP) is shown to work.
  This narrows what our model may use, not what the baselines use, so it cannot favour our model.
- **VIIRS around Globe at Night reports (H2).** H2 is tested only if H1 passes (section 2); its emission data are planned
  then.

## For Abhishek to decide

The pre-registration's data table (section 3) lists VNP46A2 and VNP46A3. Proposed amendment 1, to be added to the
pre-registration with your approval: "4 December 2026: H1 uses the VNP46A4 yearly composites only (VIIRS_PLAN.md);
VNP46A2 and VNP46A3 are not downloaded because whole tiles would be 0.5-several TB. Baselines unchanged."

**Decided 13 December 2026 (D15):** approved by Abhishek ("Approve amendment 1."); now amendment 1 of `PREREGISTRATION.md`.
