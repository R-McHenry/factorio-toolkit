# 5.10.0: every cover has a check; poles serve a subset and name a split (2026-12-12)

SPEC part 16, Q10 and Q11, on the cover tools (the functions that return data).

**New**

- `robots.check(layout, cat, *, mode, targets=None, network=None)`: the roboports as they stand
  judged, nothing laid: `uncovered` (no roboport's area reaches it), `split` (the logistic
  network's parts when it is not one), `idle`.
- `beacons.check(layout, cat, *, wants)`: the beacons as they stand judged, nothing laid:
  `missed` (`N of M beacons reach it`), `have`.
- `power.poles(..., targets=KEYS)`: power only those entities; every other entity still takes
  its cells, and its poles are no wire nodes unless kept or roots. Not with `units`.
- `power.poles(...).split`: the pole keys of each wire network when the poles (new, kept, roots)
  are not one network, as `robots.ports` gives its parts.

With `power.check`, every cover now has a check that reads a layout as it stands (Q11).
