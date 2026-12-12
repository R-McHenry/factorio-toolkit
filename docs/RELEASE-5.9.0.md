# 5.9.0: the beacon cover (2026-12-12)

SPEC part 16 for beacons (Q1, Q4, Q8, Q10).

**New**

- **`cover beacons`** lays beacons for every built machine whose source asks for them:
  `beacons=8, beacon=speed-module-3` on the machine or row, the same words the rate model already
  takes, so the asks and the laid beacons agree. Each such machine ends in the effect area of
  that many beacons; the design's placed beacons count. A machine is in a beacon's effect area
  when one of its cells is (the beacon's box grown by the game's supply distance, 3). Beacons
  have no connection rule. Each new beacon holds the modules its first short machine asks for
  (`beacon=`, else the design's placed beacons' modules), as the paste's item requests.
- Put it after `place` and before `route`: beacons take cells the routes then go round. It is
  not in the default build or the template; a script that wants it adds the line
  (`cover beacons`, `b.cover_beacons()`).
- Laid again each build from the layout alone, keyed `beacons/beacon<k>` (Q3).
- `beacons-short` names a machine left short of its count, with how many reach it.
- As a tool: `beacons.cover(layout, cat, *, wants, kinds=("beacon",), keep_out=())` returns the
  beacons as data (`.new`, `.missed`, `.have`), and `beacons.wants(flat)` reads the source's asks.

**Not yet built from part 16**

- Q1/Q2: a cover written as its own layout for the script to paste.
- Q11: the cover checks on a layout as it stands.
