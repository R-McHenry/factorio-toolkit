# 5.1.1: frames in any quadrant (2026-12-09)

Step 3 of the isotropy migration (`assessment-20261208/ISOTROPY-AUDIT.md`, rules 1, 2 and 12).
Nothing already written changes meaning; a turned plot is the one case that moves (below).

## A sealed frame in any quadrant

- **`module M box (x0,y0) (x1,y1) { ... }`** seals a module in a box anywhere about its origin.
  `size WxH` is `box (0,0) (W,H)`.
- **A `shape` with corners behind the origin** is a frame now. Before, it was a `bad-shape` line,
  built as its box from the origin.
- **Inside a box or a shape behind the origin:**
  - the module's hints and `@n12` port positions are written in its own coordinates, as anywhere;
  - a port counts along its side from the box's west or north end;
  - `fk layout --write` writes the hints back as you wrote them.
- **What the build does:** it lays such a module as a frame from (0, 0) whose inside stands
  shifted by the box's corner. So its records are kept from the box's top-left, as every sealed
  module's are ("own frame: 0,0 is the frame's top-left"): the `.fkp` port lines and
  `out/frames.json`'s hulls. Two modules with the same inside share a compile key.
- **exp10's iron line, sealed:**

  | frame | result |
  |---|---|
  | `size 40x40` | `short (65 nets: 3 not routed)` |
  | `box (-16,-24) (12,12)`, round its turned Stacks | `complete (65 nets: every net connected, nothing leaking, every ask met)` |

## A factory's frame in any quadrant

- **A factory reaches behind its origin.** An instance may stand at x < 0 or y < 0. Its `.fkp`
  then says `box x0,y0 x1,y1` where it said `size WxH`; a frame from the origin is still written
  `size WxH`, so no committed `.fkp` changes.
- **The readers use the whole box:** the invariants, the router's search box, pole and roboport
  spots, the cover, domains and circuits.
- **gears at (-5, -5):** on 5.0.23 the build stopped at `place` (16 `malformed ... outside the
  factory's frame`). Now it lays, routes and judges exactly what it does at (100, 100), moved. Its
  only new lines are the floorplan's: those tiles lie outside the plot, which starts at the
  factory's (0, 0).

## Plots turn about their own frame

`place f = f plot X,Y WxH rot R` turns the factory about the plot's own box (`compose.plot_frame`).
Before, compose, the route's terrain, robots and power turned it by the factory's size, while place,
layout and territory turned it by the plot's. At rot 1, 2 and 3, with a factory smaller than its
plot, those disagreed.

**This changes meaning** for a plot at rot 1, 2 or 3 whose factory is smaller than the plot: the
factory now sits where turning the plot puts it, so a factory that grows never moves on the map.
No surface in exp10, the v5-lab or `C:\fk-player\runs` has a turned plot; only three tests did.

## Fixed on the way

- **The harness** (`tools/isotropy.py`) reports a sealed module's claimed frame (`frames`) and
  its hull (`hull`) apart. A hull is what the routes covered (`fkcore.hull`), so it differs where
  the routes do: a hull of the same area is `~hull`, equal cost.

## Measured

Isotropy suite, rot 1 | rot 2 | rot 3 turned back (`~` equal cost):

| design | 5.0.23 | 5.1.1 |
|---|---|---|
| power-shed | cover \| frames ~routes ~cover \| frames, cover ~routes | cover \| hull ~routes ~cover \| hull, cover ~routes |
| plastic-cell | frames, routes, cover \| frames, routes, cover \| PASS | hull, routes, cover \| hull, routes, cover \| PASS |
| red-chain | frames, cover \| frames, cover, judge, checks \| cover | hull, cover \| hull, cover, judge, checks \| cover |
| gears at -5,-5 | exit, routes, cover, judge, checks | exit, checks (the plot's floorplan lines) ~cover |
| sealed-4 at -5,-5 | exit, frames, routes, cover, judge, checks | exit, checks (the plot's floorplan lines) |
| iron-box (new) | | cover ~routes \| cover ~hull ~routes \| PASS ~hull ~routes ~cover |

Every other design is as on 5.0.23. The frames that differed were hulls, which follow the
router's equal-cost tiles.

- **Unit tests:** 3433 run. The same four fail as on main (test_design, test_flow,
  test_stats_graphs and test_build_speed_2126's `_ladder`).
- **New tests** (`tests/test_any_quadrant.py`): a box module at every rot, a port counted from
  the box's corner, a shape behind the origin, `fk layout`'s hints written as written, a factory
  behind its origin (and its `.fkp` line), a plot turning its factory about its own frame.
- **Tests whose promise changed:** test_power_grid and test_terrain's frame tests, and
  test_robots' turned plot, now turn by the plot's own frame.
- **spec_status:** 0 red.
