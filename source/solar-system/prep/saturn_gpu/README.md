# Saturn from data: the scripts that ran on the GPU workstation

These scripts made Saturn's globe, hexagon and ring data for World 6 (decision D18; pre-registration
`science/prereg/W6-SAT_saturn_data.json`). They ran on Abhishek's GPU workstation under `~/web_within_tmp/saturn/`, with
`~/web_within_tmp/venv` (numpy, scipy, spiceypy 8.4.0, colour-science 0.4.7). They are kept here so every step can be
read and run again. The page-side scripts are `../saturn_vt.py` (globe tiles) and `../rings_obs.py` (ring data).

Inputs come from public archives. Each script names its own sources.
- Cassini ISS calibrated images (CISSCAL I/F) from the PDS Ring-Moon Systems Node, at the URLs OPUS's files API lists.
  The frame lists are in `opus_*.json` and `rings/raw_r3b/plan*.json`.
- NAIF Cassini SPICE kernels; `hex/code/geom.py` and `rings/raw_r3b/kernels.json` list which.
- Cassini UVIS and VIMS stellar occultations and the RSS radio occultation (PDS, COUVIS_8001, COVIMS_8001, CORSS_8001).
- Hubble OPAL global maps (MAST high-level science products).

## The hexagon and the globe (`hex/code/`)
- `geom.py`: reads the images and sets up the camera with SPICE. `polar.py`: frames, triplets, projection, Minnaert fits.
- `polar.py` and `run_polar.py`, then `polar2.py`, then `polar4.py`, then `polar5.py`: the north-polar mosaics, in turn.
  polar5 is the one used: frame-to-frame map registration (`nav_map.py`) and 60-px feathering.
- `minnaert_bands.py` (amendment 3), `check_s1.py`, `limb_h.py` (amendment 2), `nav_map.py` (amendment 4; N1 uses
  `REF=polar5 APPLY=nav.json NAVOUT=nav_N1.json`): inputs to the S and N checks in `science/checks/sat_hex.py`.
- `compose_globe.py` (`POLAR=polar5`): OPAL 2026, 2025 and 2024 plus the Cassini cap, handed over at 66-72 N. Its output,
  `saturn_globe_15872.png`, is the input of `../saturn_vt.py`. Since 14 Dec 2026 (after Abhishek's review, `LIMB=teeth`, the
  default) it keeps OPAL's northern saw-teeth, and the colour trails that run south of them, out of the globe: each OPAL
  rotation is used only south of the bases of its own teeth (measured per longitude), 2026b fills 2026a's dip at 270-300 E,
  and the Cassini cap takes over near the teeth. With `PUB=PIA21611_full.png:register_equi.json` it also writes
  `saturn_globe_pub_15872.png` ("As NASA published") with `pub_cap.py`, which replaces `../saturn_pia/make_pub_cap.py`:
  only the Cassini cap is put in NASA's colours, not Hubble's map. `LIMB=none` gives the globe of 13-14 Dec.
- `fringe_metric.py`: colour-only small-scale structure in 60-78 N (an INFO measurement; `qa/fringe_metric.json`,
  `qa/fringe_v1pub.json`; check `science/checks/sat_hex.py fringe`).
- `diag/`: the diagnostics behind the 14 Dec fix: `polar_diag.py` (polar views with the sources map), `polar5_view.py`
  (the Cassini mosaic stretched), `opal_crop.py` and `opal_edge.py` (OPAL's teeth per filter, and the edge measured per
  longitude: `qa/opal_edge.json`), `comb_sources.py` (one place in the globe and in each source alone).
- `natcol.py`: natural colour from filter reflectances (CIE 1931 2-degree observer, D65, linear sRGB).

## The rings (`rings/code/`)
- `tau_profile.py`: the 1-km optical-depth profile (UVIS beta Cen 2008).
- `ring_colour.py`, `ring_lowphase.py`, `ring_albedo.py`, `ring_fit.py`: the two-phase photometry. Its held-out test
  `check_r3.py` (R3) FAILED.
- `fetch_r3b.py` and `fetch_r3b6.py`: frames and kernels for amendments 5-6. `geo_count.py`: usable pixels from geometry
  alone. `ring_r3b.py`: pixels of the fit sets. `r3b_model.py`: the empirical phase curves. `check_r3b.py`: the held-out
  tests (recorded by `science/checks/sat_rings.py r3b`). `r3b_page.py`: the page's table, written only if the tests pass.
