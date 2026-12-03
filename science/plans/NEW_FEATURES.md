# New features proposed on 3 December 2026: the CMB, gravitational waves, lensing

Abhishek asked whether The Web Within could show the cosmic microwave background with an on/off button, the
gravitational waves of a black-hole merger and how they affect Earth, and gravitational lensing, with playable
controls. All three are good ideas and all three can be done with real data. Charter rule 7 puts them after the
foundations, so they are designed here and entered in the backlog (FEAT-01 to FEAT-04); one part, the CMB dipole check,
is a test of our own frame and can run now.

## FEAT-01 The cosmic microwave background (CMB)

**What is real.** Planck's full-sky maps (2018 legacy release and PR4), HEALPix format, from the Planck Legacy Archive
and NASA's LAMBDA. The dipole, the imprint of our own motion: 3362.08 ± 0.99 μK towards Galactic l = 264.021°, b =
48.253° (Planck 2018, HFI); with T = 2.72548 K that is the Sun moving at 369.8 km/s relative to the CMB.

**How it would appear.** A button "CMB" in every world turns on the microwave sky as a sphere behind everything,
oriented in Galactic coordinates (label: observed). Three settings: the raw sky (dominated by the dipole, as Planck sees
it), dipole removed (the 1-in-100,000 fluctuations), and the Galaxy's own microwave glow shown or masked. In World 1 the
map is the last thing you pass; a note says the map is our one sky, not World 1's simulated universe.

**The check we can run now (P2-CMB-DIPOLE).** Our frame constants (the Sun's motion around the Galaxy) and the
Cosmicflows-4 velocity of the Local Group predict the direction and speed of our motion relative to the CMB. Compare with
Planck's dipole, with tolerances fixed in advance. This tests World 2 to World 5 against an independent measurement.

**Data size.** One HEALPix map at N_side 2048 is about 200 MB; the page would use a downsampled copy (a few MB).

## FEAT-02 Gravitational waves from a black-hole merger

**What is real.** The LIGO-Virgo-KAGRA strain data and catalogue at the Gravitational Wave Open Science Center (GWOSC);
GWTC-4.0 holds 218 candidates. Numerical-relativity waveforms (the SXS catalogue) give the merger itself. GW150914, the
first detection, reached a strain of about 10⁻²¹ at Earth.

**How it would appear.**
1. A "chirp" player: the measured strain of GW150914 (or a chosen event) as a curve and as sound, with the best-fit
   waveform over the noisy data (observed and modelled, labelled).
2. The merger: two black holes spiralling in, drawn from an SXS simulation, with the waves spreading out (simulated).
3. What it does to Earth, at true scale and magnified (Abhishek, 3 Dec). The real effect is tiny: GW150914's peak strain
   of about 10⁻²¹ changed each 4 km LIGO arm by about 4 × 10⁻¹⁸ m (about 1/400 of a proton's width) and Earth's
   diameter by about 10⁻¹⁴ m (about the width of an atomic nucleus). So the view has:
   - a **true-scale view** that is always available and shows, honestly, no visible motion, with a scale bar;
   - a **magnifying glass**: a circular lens the viewer moves over the scene (an arm's end mirror, a ring of test
     masses on Earth's surface), inside which the displacement is enlarged by a stated factor, while the rest of the
     scene stays at true scale;
   - **magnification buttons** (×1 true, then ×10⁶, ×10¹², ×10¹⁸, ×10²¹ where the motion becomes visible), with the
     factor always shown on the lens and beside the scale bar ("displacement × 10¹⁸");
   - the motion is driven by the measured strain of the chosen event from GWOSC (observed), multiplied only by the
     stated factor; the time can be played at real speed (the GW150914 signal lasts about 0.2 s in LIGO's band) or slowed,
     and the slow-down factor is shown too. Label: observed strain, illustrative magnification.
4. Where it happened: the event's sky area on the celestial sphere, and its distance, placed in the right world.

## FEAT-03 Gravitational lensing

Only real, detected lenses (Abhishek, 3 Dec: "it must be a real one detected, not cooked up or synthetic"). Every
lens shown is a published detection with its observed image or measurement; a lens model appears only beside the
observation it was fitted to, with its paper, and labelled modelled. No synthetic lensed backgrounds. Real cases at each
scale:
- **World 6, the Sun:** starlight bent by 1.75″ at the solar limb (1919 eclipse); computed exactly (modelled), with the
  measured value.
- **Worlds 4-5, microlensing:** the isolated stellar-mass black hole OGLE-2011-BLG-0462, found by astrometric
  microlensing (Sahu et al. 2022; Lam et al. 2022, whose mass estimates differ), placed at its distance (observed).
- **World 4, Sgr A*:** the photon ring and shadow, ray-traced (modelled, see `SGRA_PLAN.md`, BH-04), shown beside the Event
  Horizon Telescope's 2022 image of Sgr A* (observed) so the viewer can compare the two.
- **World 2, an Einstein ring:** ESO 325-G004 (z = 0.035, about 450 million light-years), whose ring of 2.95″ radius gave
  γ = 0.97 ± 0.09, a test of general relativity on galaxy scales (Collett et al. 2018, Science); the Hubble image
  (observed) beside a lens model (modelled).
- **Candidates to add, all detected and published:** the first lensed quasar Q0957+561 (Walsh, Carswell & Weymann 1979); the
  Einstein Cross Q2237+0305; SN Refsdal, a supernova seen four times behind the cluster MACS J1149.5+2223 and again in 2015
  as predicted (Kelly et al. 2015, 2016); the cluster Abell 1689 or JWST's SMACS 0723 for strong cluster lensing. Each needs
  its image licence checked before use.

## FEAT-04 Playable controls

Every new layer gets a labelled button, as the present Dust, Starlight and Motion-lines buttons do, and every animation
says whether its time and amplitude are real or scaled. A short "what am I seeing" card names the data and the label.

## Order

1. P2-CMB-DIPOLE check (now, as a test of the frame).
2. After the P0/P1 foundations pass: FEAT-01 (CMB sphere), FEAT-03 (Sun first: exact and cheap), FEAT-02, the rest of
   FEAT-03.
