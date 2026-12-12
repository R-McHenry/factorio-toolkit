# 5.7.0: the robot cover (2026-12-12)

SPEC part 16 (covers) is new. This release builds its robot half; poles and beacons follow.

**Changed, and what to write**

- **`cover robots` needs a mode** (Q5): `cover robots logistic` (every logistic chest and
  `logistic=` gate in a logistic area) or `cover robots build` (every entity in a construction
  area). A bare `cover robots` stops the build with a line naming both. In a `.py` build,
  `b.cover_robots("logistic")`; `robots.ports(..., mode="logistic")`.
- **The cover keeps nothing of an earlier build** (Q3). It lays the roboports from this build's
  layout alone, the same ones for the same layout. The committed roboports are no longer pinned,
  and the 5.5.3 `more-roboports` check, which laid the cover twice to compare, is gone. A roboport
  that should stay is a `Roboport` the design places: it stands, serves and joins, and is never
  moved.
- **The roboports are one logistic network** (Q7). Two join when their logistic areas (squares)
  touch or overlap; the cover lays roboports between the parts where free spots allow.
- **New checks** (Q10): `robots-split` (the roboports are more than one network, the parts
  named), `robots-idle` (a design's roboport that serves no target and joins none that does).
- **Gone:** `cover robots --fresh`, `--storage`, `--trim` (each is an error saying so); the
  roboports only DNP chests needed (`dnp=1`): the cover serves what is built, so each stage gets
  the roboports its built part needs.
- The cover's roboports are keyed `robots/port<k>`; a layout's old `robots/r<k>` and `robots/s<k>`
  are taken out and laid again.

**Code**

- `robots.ports` is the cover (mode, targets, keep, network, joining, `split`, `idle`); the old
  `robots.cover_robots` / `apply_robots` are gone, and `steps.cover_robots` calls `ports`.
- `robots.served` gives `(x, y, logistic radius, construction radius)`.

**Not yet built from part 16**

- Q1/Q2: a cover is still written into its factory's layout rather than returned as a layout of
  its own for the script to paste.
- Poles: `cover power` still pins the committed poles.
- Beacons: there is no `cover beacons`.
- Q11: the cover checks run inside the step, not as checks on a layout as it stands.
