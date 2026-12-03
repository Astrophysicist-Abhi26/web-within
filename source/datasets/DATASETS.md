# Datasets behind The Web Within

Every dataset the twelve worlds are built from, where it came from, and where it is in this folder.
Paths are relative to `Cosmic_Web/`. **here** = the original files are in this folder; **script** =
`scripts/get_everything.sh` downloads them (listed with their URLs in `scripts/datasets.tsv`); **processed** = only the
files we made from it are here (in `web-within/` and `workspace/`); **computed** = made for the page, no outside data.

The processed files the app actually loads are in `web-within/data/` (Worlds 1-12), `web-within/mw/data/` (Milky Way
engine) and `web-within/ss/data/` (Solar System engine). The scripts that made them are in `web-within/source/` and,
with their intermediate files, in `workspace/`.

## World 1 · The cosmic web
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| PM N-body run, 384³ particles in a 500 h⁻¹ Mpc box, Planck 2018 ΛCDM, 2LPT start, FastPM steps | run for the page (`workspace/zoom/build`) | ours | `web-within/data/w1_*.webp` | computed |
| Manticore-Local constrained simulations (optional, ~27 GB for 80 velocity cubes) | [digitaltwin.fysik.su.se](https://digitaltwin.fysik.su.se/data-access.html) | see site | `Manticore_Maser_Field_Run/` (a separate maser H0 package; the server answered HTTP 503 on 28 Nov) has the loader | not downloaded; needed only for W2-04 |

## World 2 · Laniakea
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Cosmicflows-4 velocity, density and watershed grids; CF4++ mean/std grids | [Cosmicflows (IP2I Lyon)](https://projets.ip2i.in2p3.fr/cosmicflows/) - Courtois et al. 2023, 2025; Dupuy & Courtois 2023 | see site | `data/02_laniakea/cosmicflows4/` (with `cf4_sources.json`) | here |
| 2MASS Redshift Survey, 43,500 galaxies | Huchra et al. 2012 | public | `web-within/data/w2_gal.txt` | processed |
| NANOGrav 2MRS galaxy distances (mostly Cosmicflows-3) | Arzoumanian et al. 2021 | public | in `w2_gal.txt` | processed |
| Manticore-Local posterior cluster catalogue (1,210 haloes) | McAlpine et al. 2025 | see site | `web-within/data/w2.json` | processed |

## World 3 · The Local Group
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Local Volume Database: dwarfs, globular clusters, proper motions | [apace7/local_volume_database](https://github.com/apace7/local_volume_database) - Pace 2024 | CC0 | `data/03_local_group/local_volume_database/` | here |
| Andromeda survey cutouts: GALEX FUV/NUV, Spitzer IRAC 8 µm and MIPS 24 µm, DSS2, Pan-STARRS | CDS [hips2fits](https://alasky.cds.unistra.fr/hips-image-services/hips2fits) | per survey | `data/03_local_group/m31_survey_cutouts/` | here |
| Andromeda face-on arrays (deprojected, cleaned, fitted bulge/bar) | made for the page | ours | `data/03_local_group/m31_processed/` | here |
| Triangulum: GALEX FUV/NUV, Herschel PACS 160 / SPIRE 250 µm, DSS2 | CDS hips2fits | per survey | `data/03_local_group/m33/` | here |

## World 4 · The Milky Way
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| ESA's Gaia-based Milky Way maps: face-on, edge-on, labelled, 10000² | ESA/Gaia/DPAC, Stefan Payne-Wardenaar | CC BY-SA 3.0 IGO | `data/04_milky_way/esa_gaia_maps/` (top, edge, lab) | here |
| 3-D light, dust and birth maps made from them | `workspace/galaxy/prep/stage1-3.py` | CC BY-SA 3.0 IGO | `web-within/mw/data/`, `workspace/galaxy/maps/` | here |
| Intermediate arrays of that preparation | same | ours | `data/04_milky_way/derived_prep_work/` | here |
| Satellites, globular clusters | Local Volume Database (World 3) | CC0 | `workspace/galaxy/maps/mw_sats.json` | here |
| S-star orbits (37 stars) | Gillessen et al. 2017; S2 from GRAVITY 2020 | journal tables | in the engine code | processed |
| **Sgr A\*: EHT image** | [ESO eso2208-eht-mwa](https://eso.org/public/images/eso2208-eht-mwa) (credit EHT Collaboration) | ESO terms | `data/04_milky_way/sgr_a_star/` | script |
| **Sgr A\*: EHT calibrated data (UVFITS, CSV)** | [CyVerse, DOI 10.25739/m140-ct59](https://dc.cyverse.org/dataset/5799455e-f212-4e2b-af8d-02fb00464045) | PDDL | `data/04_milky_way/sgr_a_star/eht_calibrated_data/` | script |
| **MeerKAT 1.28 GHz Galactic Centre mosaic** | Heywood et al. 2022, image products DOI 10.48479/fyst-hj47; fetched as a 4°×2° FITS through CDS hips2fits | see SARAO | `data/04_milky_way/meerkat_gc/` | script |

## World 5 · The Sun's neighbourhood
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Gaia DR3 stars within 100 pc (372,226 queried, 301,294 kept) | [ARI Heidelberg Gaia TAP](https://gaia.ari.uni-heidelberg.de/tap) | ESA/Gaia/DPAC | `web-within/data/w5_gaia.txt` | processed |
| HYG star database v4.1 | [astronexus/HYG-Database](https://github.com/astronexus/HYG-Database) | CC BY-SA 4.0 | `data/05_solar_neighbourhood/hyg/` | here |
| Exoplanet hosts within 100 pc | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu) | public | `web-within/data/w5_exo.json` | processed |
| Star names, constellations | [Stellarium](https://github.com/Stellarium/stellarium) | GPL / CC | `data/05_solar_neighbourhood/stellarium/` | here |
| Gaia EDR3 all-sky map 16k | ESA/Gaia/DPAC | CC BY-SA 3.0 IGO | `data/05_solar_neighbourhood/gaia_edr3_sky_16k.png` | script |

## World 6 · The Solar System (and the Solar System engine)
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Planet and moon mosaics (MESSENGER, Magellan, Viking, MOLA, LOLA, Kaguya, Galileo/Voyager, Cassini, New Horizons, Dawn, HRSC) | USGS Astrogeology / PDS (URLs in `datasets.tsv`) | public domain | `data/06_solar_system/mission_maps/` | script |
| Hubble OPAL maps of Jupiter, Saturn, Uranus, Neptune | [STScI MAST OPAL](https://archive.stsci.edu/hlsps/opal) | public | `data/06_solar_system/opal_hst/` | here (Jupiter) + script |
| Saturn ring occultation profile (Cassini RSS) | PDS Rings Node | public | `data/06_solar_system/rings/` | script |
| Small bodies (asteroids, comets) | JPL SBDB API, MPC MPCORB | public | `data/06_solar_system/small_bodies/`, `web-within/data/w6_mpc.txt` | script / processed |
| Ephemerides | JPL Horizons; Astronomy Engine (VSOP87, ELP) | public / MIT | `workspace/solar/data/horizons_*.json`, `references/astronomy_engine/` | here |
| NASA 3D Resources textures; asteroid shape models | [nasa/NASA-3D-Resources](https://github.com/nasa/NASA-3D-Resources) | NASA | `data/06_solar_system/nasa_3d_resources/`, `nasa_3d_images/`, `shapes/` | here |
| The Sun on 27 Nov 2026: SDO HMI and AIA | [SDO](https://sdo.gsfc.nasa.gov) | public | `data/06_solar_system/sun/sdo_20261127/` | here |
| Earlier texture downloads (planets kit, downloads-2) | various NASA | public | `data/06_solar_system/planets_kit/`, `textures_downloads-2.zip` | here |

## World 7 · Earth
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Clouds and snow of 26 Nov 2026 (VIIRS, NOAA-20/21), as processed | [NASA GIBS](https://gibs.earthdata.nasa.gov) | public | `data/07_earth/earth_live_viirs_20261126/` | here |
| The same day's VIIRS true-colour images, 8192×4096 | NASA GIBS WMS | public | `data/07_earth/earth_viirs_*_20261126.jpg` | script |
| Blue Marble NG (November), 21600² and the 8 tiles at 500 m | NASA Earth Observatory | public | `data/07_earth/`, `data/07_earth/bmng_500m_tiles/` | script |
| Black Marble 2016 city lights; GEBCO relief and bathymetry | NASA Earth Observatory | public | `data/07_earth/` | script |

## World 8 · IISc at night
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| SRTM 1″ heights (N12E077, N13E077), Sentinel-2 cloudless (EOX), OpenStreetMap buildings, roads, trees | NASA/USGS; EOX (CC BY 4.0); © OSM contributors (ODbL) | as stated | `data/08_iisc/bengaluru_kit/`, `web-within/data/iisc*.json`, `blr*` | here / processed |
| The IISc World game (campus, motion capture) | its own repository | private | `iisc-world/` | here |
| IISc lab websites used as references | GitHub (CASL-IISc, MLLabIISc, arpith20) | per repo | `references/refs/` | script (clones) |

## World 9 · The stargazer
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| MakeHuman base mesh, targets, skins, clothes, hair, eyes | [makehumancommunity](https://github.com/makehumancommunity) | CC0 | `data/09_stargazer/` | here |

## Worlds 10-11 · The eye and the retina
Computed from published models (Escudero-Sanz & Navarro 1999 schematic eye; Curcio et al. 1990 cone and rod densities;
vessel growth by space colonisation). No outside data files; the results are `web-within/data/w10_*`, `w11_*`.

## World 12 · Neurons
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| 183 human neuron and astrocyte reconstructions (689 cells drawn) | [NeuroMorpho.Org](https://neuromorpho.org) release 8.8; Allen Cell Types | CC BY | `data/12_neurons/neuromorpho_v1/` | here |
| Other neuron datasets looked at (Blue Brain open data, ModelDB 195667 and 238347, brain atlases) | as in each folder's README | per source | `data/12_neurons/downloads/` | here |

## Pilot B · What can a stargazer see? (decision D6)
Pre-registration: `web-within/science/pilot_B/PREREGISTRATION.md`. `get_everything.sh` fetches the Globe at Night files;
`get_pilot_b.sh` fetches the TESS-W network files and, with the NASA Earthdata download token saved in `~/.earthdata_token`,
the VIIRS Black Marble yearly tiles within 300 km of a station, trimmed as `web-within/science/pilot_B/VIIRS_PLAN.md` says.

| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Globe at Night naked-eye reports, 2006-2025 (yearly CSV) | [globeatnight.org](https://globeatnight.org/maps.php) (NOIRLab) | open, with attribution | `data/pilot_B/globe_at_night/` | here (3 Dec 2026) |
| TESS-W photometer network, monthly files (zenith brightness, sky and ambient temperature), October 2016 to July 2020 | STARS4ALL community on [Zenodo](https://zenodo.org) | CC BY 4.0 | `data/pilot_B/tess_w/` (kept gzipped) | here: 42 monthly CSV files, identical to Zenodo's md5 (P2-PILOTB-DATA); August 2017, August 2018, May and June 2020 are not on Zenodo; the 7 other Zenodo records are STARS4ALL software, not needed |
| TESS-W monthly files per photometer (IDA format), August 2020 onwards, including the test years 2022-2025 | STARS4ALL / [GUAIX](https://guaix.fis.ucm.es/tess/) NextCloud server at UCM, read with [TESS-IDA-TOOLS](https://github.com/STARS4ALL/TESS-IDA-TOOLS) | ODbL 1.0 | `data/pilot_B/tess_ida/` | the server address (IDA_URL) is given on request by the tools' author, Rafael González, rafael08@ucm.es ([PyPI page](https://pypi.org/project/tess-ida-tools/)); Abhishek writes (NOV-03) |
| VIIRS Black Marble VNP46A4 (yearly, Collection 2), 2016-2025, the 88 tiles within 300 km of a station | [NASA LAADS DAAC](https://ladsweb.modaps.eosdis.nasa.gov) | NASA open data (Earthdata token) | `data/pilot_B/viirs/` (trimmed: full resolution within 100 km, 2-arc-minute block sums to 300 km; `index.csv` keeps each source file's SHA-256) | about 90 GB to transfer, a few GB kept; ready to run (4 Dec 2026). Monthly (VNP46A3) and daily (VNP46A2) composites are not fetched: whole tiles would be 0.5 to several TB (VIIRS_PLAN.md). VNP46 comes from Suomi NPP, whose data delivery NASA ended on 2 November 2026; the archive to that date stays available |
| GaN-MN (SQM-LE) monthly files | [globeatnight.org/gan-mn](https://globeatnight.org/gan-mn) | open, with attribution | - | to add (secondary check) |
| Aerosol optical depth (MERRA-2 or CAMS) | NASA GES DISC or Copernicus | open (account) | - | to add in week 2 |

## World 6 · Moon ephemerides for W6-02 (decision D4)
JPL Horizons vectors of the 30 fitted tier-1 moons from 2000 to 2050 TDB, for fitting, in `data/06_solar_system/horizons_fit/`
(about 1.5 GB of text), and 200 random validation epochs per moon (seed 20261203) for all 35 tier-1 moons in
`horizons_validation_w602/` (280 requests of 25 epochs: Horizons refuses longer URLs). The step is 1/24 of the moon's
period, denser for the eccentric moons; amendment 1 (`web-within/science/prereg/W6-02_amendment_1.json`) asks for Phobos
every 14 minutes, Iapetus every 950 minutes and Hydra every 380 minutes, because a planet-centred vector also carries the
planet's own wobble about its system's barycentre (Titan's pull on Saturn, Charon's on Pluto). The first, coarser files
of those three are kept in `horizons_fit_superseded/`. JPL's ephemeris for Janus and Epimetheus ends on 9 January 2050.
Amendment 2 adds Io, Europa, Ganymede and Callisto (8 requests), after Astronomy Engine failed the tolerance for Io. The fitted coefficients go to `data/06_solar_system/moon_fits/`. Tolerance and window: `web-within/science/prereg/W6-02_moons.json`.

## Cosmic microwave background (for FEAT-01 and the dipole check P2-CMB-DIPOLE)
| Dataset | Source | Licence | Here | Status |
|---|---|---|---|---|
| Planck 2018 (PR3) legacy maps: the four component-separated CMB maps (Commander, NILC, SEVEM, SMICA; temperature and polarisation, HEALPix N_side 2048) and the nine frequency maps | [Planck Legacy Archive](https://pla.esac.esa.int) (ESA), also NASA [LAMBDA](https://lambda.gsfc.nasa.gov) | ESA Planck data policy: use with the Planck acknowledgement | `data/CMB/PLANCK_PR3-*.zip` (nine parts of a Google Drive download, 14 GB, from Abhishek's own research copy; unzip all parts into one folder before use) | here |

The solar dipole has been removed from these maps, so the dipole check uses Planck's published values (3362.08 ± 0.99 μK
towards l = 264.021°, b = 48.253°). `data/CMB/cmb-*.zip` holds only folder names from Abhishek's cosmology work and is not
needed here. Gaia DR4 (released by ESA on 2 December 2026, from 66 months of observations) will be the next source for World 5's star catalogue; per rule 7 of the
charter it waits until the foundations pass.

## Papers
The books and reports we worked from are in `papers/`; `papers/READING_LIST.md` lists every paper the worlds cite, with
links. `get_everything.sh` also downloads a first set of them from arXiv into `papers/arxiv/`.
