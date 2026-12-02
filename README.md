# The Web Within II

An endless zoom through twelve worlds, from the cosmic web to a stargazer at IISc, into his eye and the neurons of his visual cortex, and back.

Twelve worlds, each drawn from measurements or from physics run for it: the cosmic web (an N-body simulation), Laniakea,
the Local Group, the Milky Way, the Sun's neighbourhood, the Solar System at 20:00 IST on 24 November 2026, Earth, the
Indian Institute of Science at night, a stargazer on the lawn, his eye, his retina, and the neurons of his primary visual
cortex, which open back onto the cosmic web. Sources, methods and caveats are in the app under "Data and methods".

**Open it:** https://astrophysicist-abhi26.github.io/web-within/

**New in build 17**
- *World 4, the Milky Way*, is a 3-D engine built on ESA's Gaia-based map of the Galaxy: its light and dust in measured
  layers, the bar, bulge and warp, stars on orbits with time controls, the Magellanic Clouds, the Sagittarius stream,
  globular clusters and dwarf galaxies, and the Galactic centre down to the S-stars and a ray-traced black hole, Sgr A*.
- *Worlds 6 and 7, the Solar System and Earth*, run in the full Solar System engine: planets and moons from mission maps,
  positions from JPL ephemerides, Earth's clouds from NASA satellite imagery.
- Both engines also open on their own: [solar-system/](solar-system/) and [milky-way/](milky-way/).

**Use it as an app.** Open the site, then "Use as an app": *Install* (Chrome, Edge, Android) or, on iPhone/iPad, Safari's
Share → Add to Home Screen; on a Mac in Safari, File → Add to Dock. "Save for offline" keeps all 387 MB on the
device so it opens with no connection.

**Run it locally.** Any static web server, from this folder: `python3 -m http.server 8000`, then open http://localhost:8000.
(Opening index.html directly from the disk does not work: browsers do not let a file:// page load its data files.)

**What is in this repository**
- `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`: the app
- `data/`: the files of the twelve worlds; `mw/data/`: the Milky Way engine; `ss/data/`: the Solar System engine
- `solar-system/`, `milky-way/`: the two engines as stand-alone pages (they share the files above)
- `source/`: the code that builds all of it (see `source/README.md`); the raw datasets are not in the repository

**Requirements.** A browser with WebGL 2 (current Chrome, Edge, Firefox, Safari 15+ on Mac, iPhone and iPad).

Build 17.0. Made with Claude.
