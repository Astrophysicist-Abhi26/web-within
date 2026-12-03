"""W4-05-BEFORE: the Sgr A* view of the research build as it was when Abhishek reported it (3 Dec 2026, 21:50 IST:
'nothing near to a black hole'). Rule 6: the weakness is reproduced and recorded before the code is changed.
The screenshot was taken headless (Chromium, SwiftShader) with milky-way/index.html?test&view=17&hq at 1280 x 800."""
from common import record, REPO
shot = REPO / 'science/evidence/W4-05-BEFORE/sgra_view_research_build.png'
src = REPO / 'source/milky-way/src/11_gc.js'
record('W4-05-BEFORE', ['W4-05'], 'INFO', 'the Sgr A* view reproduced: four visible faults and four physics gaps',
       {'screenshot': str(shot.relative_to(REPO)), 'view': 'Sgr A*, the black hole (camera 1.24 AU = 29 GM/c^2 from the hole, 50 deg field)',
        'visible_faults': [
            'a hard white ring at a fixed screen radius (about 0.5 of the screen height): no source in the scene makes it',
            'a disc around the hole whose background is a procedural average-sky fill, brighter and flatter than the scene outside it',
            'the accretion flow drawn as one smooth orange crescent: no photon ring, no structure at the event-horizon scale',
            'stars smeared into streaks across the whole frame by screen-space lensing'],
        'physics_gaps': [
            'Schwarzschild geometry (spin 0), while EHT 2024 favours spin 0.94',
            'emissivity j ~ r^-3.6 with a noise texture and an arbitrary gain (I * 32): no radiative transfer, no absorption, no physical units',
            'flow velocity capped at 0.62 c and a Doppler factor g^3 without the plasma spectrum',
            'colours set against the camera exposure by eye; the total 230 GHz flux is undefined']},
       inputs=[shot, src],
       limitations=['Headless SwiftShader rendering; the iPad image may differ in noise and speed, not in these faults.'])
