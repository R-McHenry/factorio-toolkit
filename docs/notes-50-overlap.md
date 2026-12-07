# 5.0: a tree never laid over itself (claude/router50-overlap)

Cut from `claude/router50-templates` (95fbc9d: template frames are ground, only sealed frames
block), which had 8 red router tests. Kernel 0.5.3, built in the worktree. `lane.rs` is
unchanged: the fault was in which starts a found path may keep, which Python decides for both.

## 1. The lane search laid a net over itself

**Cause.** `_tree_starts` offers a splitter cut into a straight belt: the feed state `s`, the
splitter on the next tile `n` and the tile beside it `m`, the leg starting past `m` at `o2`. It
checks that `m` is free. The splitter is laid only by `_attach`, after the leg, so during the
leg search `m` is open ground. Redgreen's `iron` had a split at `s = (48,21) E`, side 3. That
puts `m` at (49,20) and the leg start at (50,20). The leg went north, west, then south over
(49,20) and tunnelled away: an underground entrance on the splitter's own half. The branch that
hung off it connected to nothing, 16 pairs apart. A reroute round (`_detach`) then carried the
overlap on.

**Fix at the cause.** `_leg_clear` already refused a drop start whose path runs over its own
hand tile, which is not laid until the leg is. It now refuses a split start whose path, or a tap
met on it, uses that splitter's `m` tile, and searches again without that start. The kernel and
Python return the same path, so they drop the same starts.

**Invariant.** `LaneTree.overlaps()` lists the tiles that two of the tree's own carriers share:
belt or underground end, splitter half, inserter. Every step that accepts a tree refuses one with
an overlap: `_attach`, `_detach`, `_detach_driver`. The reroute rounds and joins go through
these. `_route_net` also reports one as a problem, which can never fire now.

**Tests:** `tests/test_lane_overlap.py`:
- Two fuzz seeds that overlapped on 95fbc9d (599 and 2686, of 5000 jobs).
- The same seeds with the tree check switched off: the leg fix alone holds.
- 4 s of fresh random jobs (a belt start, 2-5 taps, 0-2 machine drivers, rounds on).
- `overlaps` itself on a hand-built tree.

On 95fbc9d, two of these fail and two error (no `overlaps`).

## 2. The judge sees an overlap

`route._judge` read only `connect`, which reports a gap and never an overlap. `_overlaps(lay,
cat, mine)` now takes the carriers of this run's nets. Where one stands on a tile another holds
(fkp's "already" rule, rails excepted), the later net in routing order fails with "its route lays
two carriers on one tile: K and K' at x,y". A net over itself fails as its own fault. The tiles
go to `_repair` as for any judged fault.

**Tests:** `tests/test_route_overlap.py`: a clean route is not judged, a route over itself fails,
and the later net takes the blame. Two of the three fail on 95fbc9d.

## 3. `test_redgreen_dear_belts` (iron UNREACHED consumer0, consumer3 at belt=2)

**Its own bug, not the overlap.** With frames open, iron's first legs reach g2 and then the
nearest port g1 along the row of machines. At belt=2 the leg is tunnels under the machines with
one belt between each. That trunk has no straight belt to cut a splitter into (`_tree_starts`
needs step, step, step on one heading), and both ends are terminal belt ends. So g0 and g3 had
"nowhere to start from", with ug_open on and off alike, and the tile tree failed too.

**Fix in the search.** `_unstick`: when goals are left and no leg reaches them, each goal met
after the first, the latest first, is taken up (`_detach`). The stuck goals are reached first,
then that goal is laid again (`_leg_on`, the forward leg now shared with `_reroute`). Only when
stuck, no hosts, no rates. Redgreen's iron at belt=2 is now routed on the first pass (open-ground
tunnels, 20 belts, 16 underground ends, 3 splitters). The test's "tunnels under what stands only"
line now comes from `gear`.

## 4. PlantedKeptTest (two tests)

**No re-plant needed.** With 1 and 3 fixed, the planted `gear` fault (one belt out of the middle)
is not mended. route.txt says "FAILED gear: its standing route is kept as it is (7 of 68
carriers), the new end is not joined: no branch from the standing route reaches belts.in2", and
report_checks says partly-connected. Both tests pass unchanged and merge with step 6's version,
whose PlantedKept part is identical.
- At 95fbc9d the patch mended the fault while `iron` was failed and laid again in the same run
  ("1 routed, 10 kept, 1 patched").
- The premise rests on the patch not finding a branch to `belts.in2`. A patch that can add
  branches can mend a missing middle belt in principle, so a later patcher change could mend it
  again.

## 5. PatchPairTest.test_a_driver_of_one_net_joins_its_own_lane (traced, code left)

The patch finds the branch from `ore2.out` (`_new_branch`, side-loaded onto the left lane of
`~ore_|fuel/b2`). `_settle_leaves` then rejects it, because it compares net names:
- The branch's last belt (net `ore_`) points into the pair's belt (net `ore_|fuel`), which it
  takes for another net's belt to turn away from.
- On open ground the last belt comes in beside an underground exit with nothing behind it, so no
  turn is allowed, the plan is None and the patch says "no branch from ore2.out reaches the
  standing route".
- On 5d9bf03 that belt had a belt behind it and was quietly turned east into `lb1`. The test
  passed by that turn.
- The fix would be to compare the member nets (`net_names`), in the patcher being retired.

## compiled.ROUTER

`5.0-overlap`: templates changed the ground, and this changes what is laid.

## Measured

**Router modules, one process:** 578 tests, 160 s: 1 failure (item 5, left), 4 expected
failures.

**`route_engines --short`:**
- Against 95fbc9d: 1 net changed. `test_route` PatchTest#3 (the redgreen design) `iron` goes from
  failed to routed by the lane search, and its 13 downstream shortfalls are gone. Lane search 306
  -> 307, FAILED 4 -> 3.
- Against the newest baseline (5d9bf03): 0 nets changed. 6 shortfalls changed, all in
  `example:gleba-flux#1`, and absent from the 95fbc9d diff, so they come with the template
  ground.

**`route_bench --short`:**
- Against 95fbc9d: 0 jobs changed, total 8.0 -> 6.7 s, no job slower past 1.4x
  (`pair_lanes`, 0.069 -> 0.086 s, `drills` 0.044 -> 0.064 s).
- Against 5d9bf03: 1 job changed, green_cell 59 belts -> 42 (templates). The total of 3.7 -> 6.7 s
  is machine load: every job, the trivial ones included, about doubled in both of today's runs.
- 13/19 jobs at full rate.
