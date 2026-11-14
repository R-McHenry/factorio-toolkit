# 3.7.2: every inserter filters (2026-11-14)

Rory: "2.x inserters filter ... that rule is really wrong and needs to come out ... inserters can
filter period."

The toolkit carried a rule that only fast, bulk and stack inserters take a filter. The catalog,
read from the game, gives every inserter 5 filter slots (burner, plain, long-handed, fast, bulk,
stack). The rule left plain and long-handed loaders off a chest of several items unfiltered (they
loaded everything the chest held), forced every filtered hand up to fast, and failed a `guard`
on plain hands with `cannot-filter`.

- **`Catalog.filter_slots(name)`** is the one rule: an inserter's `filter_count` from the
  catalog, the game's 5 where a row doesn't say, 0 for anything that is no inserter.
- **`route._filter_loads`** filters any hand off a chest of several items to its net's items; it
  says `unfiltered` only where the net has more items than the hand has slots (`route._FILTERS`
  gone).
- **`route._grow_attempts`** no longer holds long-handed inserters back from a driver of several
  items (`route._FILTERED` gone): the passes are fast first, then long-handed, for every driver.
- **`hands`** lowers a filtered hand like any other and keeps its filter (`hands.FILTERING`
  gone); it raises one only to a rung with as many slots as its filter names.
- **`guard`** sets `filter=circuit` on any input inserter (`circuits.FILTER_HANDS` gone);
  `cannot-filter` is left for a catalog row with no slots.

Tests: `test_split_lanes` (a plain and a burner loader take the filter, the catalog's 5 slots on
all six, more items than slots says `unfiltered`, `hands minimize --allow inserter` keeps the
filter on plain hands), `test_circuits` (a guard on plain hands, a hand with no slots). Docs:
LANGUAGE.md's `guard` row, CHECK-VOICE.md, SEABLOCK.md. The study behind it:
`..\assessment-20261114\INSERTERS.md`. No ROUTER bump: `_filter_loads` runs over every route
inserter after each route step, kept routes included, so a stored route's plain loader takes its
filter on the next build.

# 3.7.1: the planner pastes on the paste engine (2026-11-14)

Rory: "the toolkit paste engine should apply to the sim play paste ... the input is built, the
output of the sim is what happens in the game, not build checks."

- **`fk sim paste` / `place` and `fk sim play`'s `paste` / `place` lines** run on
  `apply.paste_at`, the engine `fk paste` runs on (68-paste): what stands is diffed, an identical
  row is kept, another tier upgraded, settings written in place, a turned thing re-laid, and the
  rows an earlier paste of the same placement had that the new file drops are ordered out. Before,
  a sim paste was one raw superforced `build_blueprint` and dropped rows stayed standing.
- **A placement has a name:** `paste FILE @X,Y as NAME` (a play line) or `fk sim paste FILE @X,Y as
  NAME`; else the file's stem. Pasting each stage of one design under one name moves what stands
  to it. Rows keep their whole layout key (`lk1/m0`), so one design's rows key the same from one
  stage's file to the next. The own record and the placements live in the planner's folder
  (`sim\out\own`, `sim\out\placements`).
- **The answer is the game's:** one line of what the paste did (new ghosts or built, upgraded,
  settings written, turned, laid fresh, replaced, ordered out, held by what stands). The planner
  adds nothing to a file and checks nothing.
- **The engine reads the planner's script-output**, not the live server's (`link.OUT_DIR` is
  swapped for the call).

Checked on the timeline's sim from its 8:42 save: a 3-row file (a roboport, two big poles)
pasted as `probe` placed 3 ghosts; pasted again, 0; a 1-row file under the same name, 0 new and 2
ordered out; a game minute later the roboport stood and the pole ghosts were gone. Tests:
`tests/test_sim.py` (the `as NAME` line, the report line).

# 3.7.0: footprints in every consumer, and in the source (2026-11-13)

Wave 2 of `..\assessment-20261112\PLAN-FOOTPRINT.md`, on branch `claude/70-footprint2`. 3.6.0
gave the footprint (`fk fp`, the `.fp.json` file, the expression language) and `route
--avoid/--within/--for`. 3.7.0 takes it to every step that places something, to the pictures,
and into the design itself. Tested by `tests/test_footprint.py`, which now holds 29 tests and is
in the merge set.

## The router: every net takes a region

- **Nets inside sealed modules.** `route._region_part` adds the region's tiles in the unit's
  frame (relative to it) to the unit's compile key, as a part named `regions`. A stored compile
  is never taken under a different region, and twins stay twins only under the same one. A unit
  with no region keys exactly as before.
- **Pipes.** `fluid_route.Pass` and `fluid_route.route` take `region_of`. A fluid net's own ends
  are its reserved connection tiles and its port edges, and those are never kept off. The
  fluid nets' failure memo keys hold the region.
- **`FK_NEGOTIATE`.** `_negotiate`'s `avoid_of` unions the region.

## A committed route on a kept-out tile is routed again

Adding a footprint changes no end, so the route would otherwise stay pinned across it.
`flow._off_footprint` drops such routes from the pinned set before the router runs. The report
says why: `stale gear: routed again: its route stands on 3 kept-out tiles`. A net's own ends
never count, so the next build keeps the new route rather than laying it again on every build.

## Layout

- `fk layout FILE [MODULE] --avoid FP / --within FP` goes through `layout.footprint_ground`. In
  module mode the footprint is mapped under every placed instance, as `instance_ground` maps the
  ground. At the top level it is mapped through the plot. The territory placer receives it as
  `TSpec.blocked` rectangles. A port's own tile is never blocked.
- **Fixed (wave 1's open question, which was true):** the top-level instance placer never saw
  the terrain. Its plot's blocked ground (water, cliffs, entities the design doesn't own) is now
  kept clear, as module mode's already was.

## The source

- **`.fk`:**
  - `keep-out "EXPR"` at a factory file's top level (refused inside a module, which keeps to its
    `shape` instead);
  - `net NAME: a -> b within "EXPR"` or `avoid "EXPR"` on a net line. The region also applies to
    the nets that net becomes: its split nets, a `net each`'s cells and a chain's segments.
- **The surface file:** `keep-out EXPR`.
- **Surface `claim` boxes** (inconsistency 4 of the plan) now reach the factories.
- **One set for every consumer.** The surface's and the factory's keep-outs and the claims join
  `flow._frame_blocked`, the one set that route, cover power, cover robots and circuits all read.
- **What the route step reports:** a line for each keep-out, and a line naming any placed
  instance that stands on one. Instances stay where they are; `fk layout --avoid` moves them.
- **No `live` in the source.** A footprint in the source never says `live`; save it with `fk fp
  ... --save NAME` and name it.

## Seeing

- `fk look AREA --fp EXPR` (repeatable) draws each footprint as a layer of its own, design or
  live. In text, `~` marks free ground it covers and `@` marks where something stands; in the
  image it is a tint (`vision.footprint_layer`, `View.footprints`).
- `--layers terrain` draws `water`, `cliffs` and `ore`, and `--layers frames` draws every frame
  and hull, through the same path.

## Docs

- TOOLKIT.md: the Footprints section (in the design, laying out, seeing), the surface file's
  `keep-out`, and the `fk layout` and `fk look` rows.
- LANGUAGE.md: `keep-out` and `net ... within "FP"`.
- EXAMPLES.md: chapter 15, red.fk with a keep-out, using output from a real paper build.
