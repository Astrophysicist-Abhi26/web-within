# science/

The scientific quality-control framework of The Web Within, started from the audit of Build 17 (tag `build-17.0`).

- `CHARTER.md`: the rules every change follows (labels, gates, definition of done, order of work).
- `BACKLOG.md`: the 49 audit tasks and the Phase II checks, with their state (generated).
- `EVIDENCE.md`: every recorded run of every check, failures included (generated).
- `FINDINGS.md`: what the checks have found so far, in plain words, and what was changed because of it.
- `survey/`: the literature and software survey, the candidate novel niches scored against the charter's seven gates,
  the recommended pilot and the GPU and cluster plan (3 December 2026).
- `checks/`: the checks. Each one finds its inputs under the Cosmic_Web folder (or `$COSMIC_WEB`), records its
  command, inputs with checksums, commit, results, tolerance and limitations in `evidence/<check>/`, and reports
  PASS, FAIL, INFO (measured, no criterion yet) or BLOCKED (input missing).
- `backlog.json`, `status.json`: the task list and the states set by review.

Run everything and rebuild the registers:

```bash
python3 science/run_all.py
```

Note: the tag `build-17.0` is kept locally; the baseline on GitHub is commit `cad9dde` (the head of `main`).

Requirements: Python 3.11+ with numpy, scipy and scikit-image; Node 18+ (for the Solar System engine's own code).
