# 5.0: template frames (claude/router50-templates)

Rory 12-06: "the audit did point to some more stuff that we want to roll in like the blocking on
template frame". PLAN-ROUTER section 4, "Changed 12-06 evening": a template's laid parts are
like anything else that stands. Only what they occupy is in the way, and its free tiles are
ground. A sealed module keeps its frame, the designer's boundary, crossed at ports.

## What changed

- `route._route_layout`: `frames` (and `owned`, `owned_rect`, `owned_shape`, which
  `net_frames` reads) now hold only the frames of **sealed** modules. Before, every placed
  instance but a Literal or a Bus was in there: templates, single machines and unsealed modules.
  A template's or machine's entities stand in `lay`, so `_ground` still blocks their tiles, their
  belt fronts and their hand tiles for other nets. Only the free tiles of their frames open up.
  - Through `net_frames` this also opens a template's free tiles inside a sealed module to that
    module's own nets.
  - It also reaches every reader of the same set: `_ground`, `_direct_claims`, `_standing`
    (patch) and `_repair`.
- `route.try_route` (`route --try`): the same rule.
- Not changed: a sealed child inside a sealed parent stays blocked for the parent's nets. Two
  sealed frames that overlap still share the shared tiles.

Tests: `tests/test_template_frames.py`.
- A net crosses a SmelterRow's two free rows where it failed before ("no free tile is reached
  from every driver and consumer").
- A sealed frame on the same ground still blocks.
- A sealed module's own net crosses its template's free tiles (the `net_frames` path).
- The first and third fail without the change.

## Measured

Main 2feae90 against this branch, the same laptop, run one after the other, kernel 0.5.3.

- **`route_engines --short`** (39 sources): **1 net changed**.
  - `test_route` RedgreenTest and PatchTest#3: `iron` goes from routed by the lane search to
    failed, "its route does not connect 16 driver->consumer pairs". That puts 13 shortfalls down
    the line. Lane search 307 -> 306, FAILED 3 -> 4. See "Found" below: it is a lane-search bug the
    new ground exposes.
- **`route_bench`** (19 jobs): **1 job changed**.
  - `green_cell` carriers go from 59 belts, 8 ug, 0 splitters, 4 inserters to 42 belts, 8 ug,
    0 splitters, 4 inserters.
  - Verdicts are unchanged: 19/19 routed and connected, 13/19 at full rate.
  - The seconds moved with the machine's load (4.3 s against 5.6 s in total, of a 97 s budget).

## The router modules in one process: 8 red, all from this change

36 modules, 354 tests, 150 s: 8 failures, 4 expected failures. Main 2feae90 passes the same four
modules (87 tests, OK).

| test | what | cause |
|---|---|---|
| test_route.RedgreenTest.test_every_net_routes_and_connects_without_leak | `iron` failed: 16 pairs apart | the lane search's self-overlap (below) |
| test_route_cost.RouteLayout.test_redgreen_dear_belts | at belt=2, `iron` UNREACHED consumer0, consumer3 | the same ground. Not traced, likely the same family |
| test_net_contract.HandEditTest x2 (`a_hand_edited_net_file...`, `an_untouched_design...`) | redgreen built twice: one net fewer kept (11 of 12, "1 failed") | `iron` again |
| test_net_contract.PlantedHeldTest.test_report_checks_judges_a_held_route | 10 connected, 1 open, 1 unrouted (11 expected) | `iron` again, beside the planted held fault |
| test_net_contract.PlantedKeptTest x2 (`report_checks...kept_route`, `the_route_step_judges_a_kept_route`) | expect the planted broken `gear` route to FAIL. It is now **patched**: "1 routed, 10 kept, 1 patched", 12 connected | the open ground gives the patcher room to mend the planted fault. The tests' premise (a fault the patch can't mend) needs a new plant. Not a router fault |
| test_lanes_pairs.PatchPairTest.test_a_driver_of_one_net_joins_its_own_lane | `ore_|fuel` patch: "no branch from ore2.out reaches the standing route" (the miner added in a MinerRow) | in the pair patcher (route.py patcher area, the other track's). Not traced: `fkp.invariants` is clean, the join just isn't found. The new MinerRow's frame is now ground, and the patch's start or its goal set must lean on the frame having been blocked |

## Found: the lane search lays a net over itself (redgreen `iron`)

With template frames open, redgreen's `iron` is laid with a **splitter `~iron/s2` (facing east,
at (49,20)-(49,21)) and an underground entrance `~iron/u0` (facing south) on the same tile
(49,20)**. The connect graph then has no edge into `u0`. The branch to `ins/m0` hangs off it and
reaches no driver: 16 pairs apart, so `_judge` fails the net and `_repair` doesn't recover it.
- `LaneTree.free` counts splitter halves (`tiles()`), `copy()` clears the cache and `_attach`
  calls `touch()`, so the split offer itself looks right. The overlap comes in later, a leg or a
  reroute round laying across the standing splitter's half, or the other way round.
- I did not fix it: it is lane-search code (the reroute and attach path), in the parallel
  track's area.
- The judge also misses it: `_judge` reads `connect`, which reports a gap, not an overlap. Adding
  `fkp.invariants` overlaps of this run's nets to `_judge` would let `_repair` route around it.
- Repro: on this branch, `python -m unittest tests.test_route.RedgreenTest`. Main passes, because
  there `iron` never meets that ground.

## 3. Where a template frame was blocked or special-cased, and what each should become

| place | today (main) | should become | this branch |
|---|---|---|---|
| `route._route_layout` `frames` / `owned*` | every instance's frame blocked for every net outside a sealed module | sealed frames only; entities block what they stand on | done |
| `route._route_layout.net_frames` | inside a sealed unit, every non-ancestor frame in its box blocked (templates too) | sealed children only | done (follows from `owned_rect`) |
| `route._ground` | `frames` plus entities plus fronts and hands | unchanged; it gets the smaller `frames` | done |
| `route._direct_claims`, `_standing`, `_repair` | get `frames` | unchanged; they get the smaller set | done |
| `route.try_route` (`route --try`) | every frame blocked | sealed only | done |
| `fluid_route.FluidPass` (`frames`, `tiles_of`, `net_frames`) | every frame blocked for pipes, templates included | sealed only, **after** the fluid world reserves the fluid-box tiles of a template's machines for their own nets. A pipe joins any fluid box it touches, so a free tile beside a template's assembler is not plain ground for a fluid net | not done |
| `route.seal_checks` (FRAME, crosses-frame) | judges sealed modules only; a template's belt inside a sealed module is that module's own entity | unchanged (sealed only; own things against the claim since 07b3167) | nothing to do |
| `expand.frame_shape_of` for a template (`fragment_of`'s box) | the template's frame is its fragment box; every reader below takes it whole | stays the template's box, but readers that ask "what is taken" should ask for entity tiles and port tiles instead | see the next rows |
| `layout` / placer (taken tiles, overlap line) | a template's whole box is taken: nothing is placed in its free tiles | placement may stay box-based (a template is a unit the designer placed). The router is what changed. Revisit only if packing wants the free tiles | not done (not router) |
| `flow` (`_source_keep_out` 1164, poles 1179-1188, `level` lines 1774, overlap checks 849) | read frames: poles keep off sealed frames only (1179), overlap warns for sealed pairs | unchanged | nothing to do |
| `footprint.py` 329, `territory`, `hull.record` | read sealed frames; a template's entities are part of a unit's achieved hull | unchanged | nothing to do |
| `route` compile key (`unit_parts`, ~4081) | a child's frame box in the key geometry | unchanged (geometry, not ground) | nothing to do |
| `compiled.ROUTER` | 5.0-review | a bump re-lays every stored unit with the new ground. Left to the lead, who assigns it at merge (stored units stay valid: their ground was stricter) | not bumped |

## 4. A template's own belts and inserters

**How they reach the judge today.** A template lays its own carriers in expand (`AsmRow`'s feed
belt `ins/in1b0`, `ins/in1b1`, its hands `ins/f0`, its out belt `ins/outb*`).
- Each has `owner` = the template instance (`ins`) and `attrs["net"]` = the net its port joins
  (`iron` for the feed belt and hands, `ins_` for the out belt and its hand). The machine itself
  has no net.
- `connect` and `lanes` trace them like any belt or inserter (the graph runs `~iron/b46` ->
  `ins/in1b0` -> `ins/f0` -> `ins/m0`), so the judge sees them as part of the net's path.
- The router does not. The net's job ends at the port tile outside the frame (iron's goal
  `((57, 23), east)`, the tile before `ins/in1b0`).
- To `_ground` the template's belts are foreign obstacles. Their fronts and hand tiles are open
  to the same net (`e.net == net`) and blocked to every other.

**What it takes for the router to treat them as the net's standing carriers** (so a net can tap
or ride them):
1. **A host list per net from what stands.** For net X, every entity of a template (owner not
   `~...`) with `attrs["net"] == X` that is a belt, underground or splitter, as
   `(tile, heading 0-3, kind, (L, R))`, in the format `lanesearch.Host` / `hosts_from`
   (`lanesearch.py` ~1001) already takes.
   - (L, R) come from the lane trace (`lanes.contents` over the template's frame) or from the
     port's item. The trace is better, because a template's belt can carry two items, one a lane.
   - The hook to ask for: `route.standing_hosts(flat, lay, cat, net) -> [(tile, h, kind, (L, R))]`.
     It covers template carriers and held or kept nets alike. The Host track adds its consumer;
     this track fills the template half.
2. **Ends move inward.** When a host on X's port belt can take X's items on the lane the port
   needs, X's goal can be any tile of that chain where a side-load or a tap is legal, not only the
   port tile. That is what the Host parts do for ridden belts. The template needs no change
   beyond being listed.
3. **The template's hands.** Its inserters (`ins/f0`) already pick from its own belt. A net that
   rides the template's feed belt feeds them, and needs no tap of its own. The hands' pickup tiles
   are in `_hand_tiles` already (blocked to other nets, open to X).
4. **Ownership stays.** The template's entities keep `owner` = the template, so expand re-lays
   them, `seal_checks` judges them as the enclosing sealed module's own, and the hull counts
   them. The router records a ride (`job.rode`) and never writes them under `~X`.
5. **The judge needs nothing new.** `connect` and `lanes` already follow the chain through.
