"""Saturn's globe from data (decision D18, 13 Dec 2026), as a tile pyramid for the page.

Input: the natural-colour map composed on the GPU workstation by ~/web_within_tmp/saturn/hex/code/compose_globe.py (kept,
with its inputs and code, in Cosmic_Web/data/06_solar_system/saturn/): planetocentric latitude, east longitude with 0 E at
the left edge, 8-bit sRGB, from
  - Hubble OPAL, 14 Sep 2026 (rotation 1; moons and shadows replaced from rotation 2), four filters 395-763 nm (F395N,
    F502N, F631N, F763M; F467M left out: its Minnaert-normalised values rise above F502N's toward the limb)
  - 0-16 N planetographic where 2026 has nothing (behind the rings as seen from Earth): OPAL 29 Aug 2025, then 22 Aug 2024
  - north of 72 N planetocentric, handed over gradually from 66 N (the two epochs differ in colour by Delta E ~5-15, W6-SAT S5):
    Cassini ISS WAC RED/GRN/BL1, 25 triplets of 26 Apr 2017 01:31-05:41 UTC (the hexagon; mosaic polar5, W6-SAT
    amendment 4), beyond Hubble's good view in 2026
Natural colour: a piecewise-linear reflectance spectrum through the filters, CIE 1931 2-degree observer, D65, linear sRGB.
Nothing is filled, smoothed in or generated; replaces giants_vt.py's Saturn (zonal fills, recolouring, moon decals).

usage: python3 saturn_vt.py saturn_globe_15872.png [albedo|albedo_pub]
  albedo      the measured globe (natural colour as calibrated)
  albedo_pub  the same globe with the hexagon region as NASA published it, for the page's "As NASA published" view:
              saturn_globe_pub_15872.png from compose_globe.py with PUB=... (saturn_gpu/hex/code/pub_cap.py; the first version,
              13-14 Dec, came from saturn_pia/make_pub_cap.py)"""
import sys
sys.path.insert(0, '/home/claude/solar/prep')
from vtlib import *
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
H, W = a.shape[:2]; assert W == 2 * H
credit = ('NASA/ESA/STScI Hubble WFC3, OPAL programme (A. Simon, M. Wong et al.): Saturn on 14 Sep 2026, natural colour from four '
          'filters (395-763 nm); just north of the equator, hidden behind the rings from Earth then, from OPAL 29 Aug 2025 and 22 Aug 2024. North of 72°N, which Hubble could not see '
          'well in 2026, and handed over gradually from 66°N: Cassini ISS wide-angle images of 26 Apr 2017, 01:31-05:41 UTC (NASA/JPL/SSI; PDS Ring-Moon '
          'Systems Node), map-projected with SPICE - the hexagon as it was then; it turns slowly west, ~0.01° a day '
          '(Fletcher et al. 2018). The two epochs differ in colour where they meet. The clouds stay where these images put them.')
LAYER = sys.argv[2] if len(sys.argv) > 2 else 'albedo'
if LAYER == 'albedo_pub':
    credit = ('As NASA published it: within ~15,500 km of the pole (north of ~77°N), the Cassini imaging team\'s natural-colour map '
              'PIA21611 of 25 Apr 2017 (Cassini ISS wide-angle red, green and blue; NASA/JPL-Caltech/Space Science Institute/Hampton '
              'University), placed where it matches our Cassini mosaic (correlation 0.76); its contrast is about 2.5-3 times the '
              'calibrated measurements. Out to ~72°N our Cassini mosaic is given the same colours and contrast, fading back to '
              'the measured map. The rest of the planet is as measured: ' + credit)
preview('saturn', a)
pyramid('saturn', vt.ArraySource(a), W, W, 699, LAYER, quality=90, bl=8, gray=False, mean=mean_lin(a), final=True,
        lon0=0.0, east=1, credit=credit)
man['699'][LAYER].pop('gasA', None); save_manifest(man)
log('done')
