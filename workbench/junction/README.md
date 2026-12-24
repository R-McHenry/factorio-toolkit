# junction: train junctions with signals inside

An extension of `railkit` (copied here; its own files work as before). A junction cut into small blocks by chain signals
lets trains through together when their routes do not cross or merge. Trains still never wait inside: chain signals in
and inside, a rail signal out.

| File | What it holds |
|---|---|
| `signals.py` | the algorithm: rail pieces and routes in, chain signals out; also `supports` for raised track |
| `junctions.py` | `signalled(module)`; `four(...)`, `fourfour(...)` (two tracks each way), `laid(...)` (raised); roads and loops to test in |
| `kit.py` | added: port kind `quad`, `straight4`, `bend4`, `split4` (one track to two), `lanes4` (lane change); joints and ramps on a second level |
| `weave.py`, `weave.cpp` | finds four-way track on two levels without crossings |
| `search.py`, `search4.py` | size against pairs that can run at once, one and two tracks each way (no game needed) |
| `flight.py`, `flight.cpp` | every state several trains can reach, with trains part way through a junction |
| `measure.py`, `clash.txt` | measured in 2.1.28: which rails overlap, which places for a signal collide with a rail |
| `measure3.py`, `clash3.txt` | the same for raised rails, ramps and supports |
| `game.py` | added: `governs`, `drives`, `watch`; `build` refuses signals, ramps, supports and raised rails that could not be placed by hand |
| `ideal.py` | what could pass if no routes ever crossed |
| `draw_junctions.py`, `draw_junctions2.py`, `shot.js` | `junctions.png`, `junctions2.png` |

## The algorithm

1. A joint can be cut if a signal for it stands clear of all rails, speaks for that joint alone, and no third rail
   overlaps both sides of it. Two signals tied to one rail stand more than 2.3 tiles apart, two by joints of one rail
   more than 1.5. (`t_places.py`, 18 644 places and pairs of places: the rule never
   allows what the game refuses. It leaves out some that the game would take: 40 pairs on raised track, and 39 places
   beside a signal at the port.)
2. Cutting every such joint gives the smallest blocks, so the most pairs of routes that share no block.
3. The fewest cuts that keep those pairs are found exactly: for each pair still tied, some joint on the way that ties
   them must be cut; a smallest set that meets all of these is solved for, until no pair is tied.

## Results

Pairs of routes that can run at once, model and game alike (each pair driven once in the game; `junctions.png`):

| Junction | Tiles | Signals inside | One block | Signalled | Track allows |
|---|---|---|---|---|---|
| T (`cross2`, 15 pairs) | 30 | 6 | 0 | 6 | 6 |
| 4-way (`cross2`, 66 pairs) | 30 | 20, all that fit | 0 | **0** | 26 |
| `four(19, 2, 2, 0)` | 38 | 8 | 0 | 22 | 26 |
| `four(23, 4, 4, 2, True)` | 46 | 24 | 0 | 24 | 26 |
| `four(27, 4, 6, 4, True)` | 54 | 24 | 0 | 26 | 26 |

**The 4-way as it stands cannot be improved by signals.** No signal fits on any joint of its four left turns, because the
lanes beside them are too near, and the left turns cross each other. In every lane the first curve of the right turn
overlaps the first curve of the left turn. So all twelve routes touch one block, whatever is signalled. Four more tiles
on each side let the right turn part from the lane before the left turn does.
What is still short: 38 wide, opposite straights and opposite left turns; 46 wide, opposite straights.

### Trains per minute, with a fair yardstick

Trains go round for good, each on random routes of its own; more trains are put in than can get through (`t_ceiling.py`:
4 copies, two-track 3, 6 minutes after 3 of warm-up; mean and standard deviation over copies).

| Junction | Tiles | Pairs at once | Trains per minute |
|---|---|---|---|
| T, one track each way | 30 | 6 of 15 | 40.5 (1.3) |
| four-way as it was, one block | 30 | 0 of 66 | 23.6 (0.6) |
| four-way | 38 | 22 of 66 | 35.8 (2.0) |
| four-way | 46 | 24 of 66 | 37.5 (2.2) |
| four-way | 54 | 26 of 66 | 40.1 (0.8); 42.0 (0.8) with 100 trains |
| **raised**, no crossings, 90 | 90 | 42 of 66 | 41.7 (2.3) |
| **raised**, no crossings, 106 | 106 | 42 of 66 | 41.9 (2.2); 42.6 (1.0) with 100 trains |
| two tracks each way: T | 38 | 19 of 28 | 55.6 (1.9) |
| two tracks each way: compact | 38 | 46 of 120 | 34.7 (0.3) |
| two tracks each way: middle, one block | 42 | 0 of 120 | 22.8 (0.3) |
| two tracks each way: **middle** | 42 | 66 of 120 | 65.1 (4.3); 67.1 (0.8) with 60 trains |
| two tracks each way: all pairs | 62 | 68 of 120 | 63.8 (2.4) |

**The earlier numbers (18 trains: T 37.8, 38 wide 34.6, 54 wide 39.4) were a little low, but not set by the roads.** Three times
as many trains add 0.7 to 3, and 24, 28 or 40 tiles between road signals make no difference beyond the spread (54 wide: 41.1,
40.1, 39.3). What holds the 54 back is not crossings either: taking every crossing away (raised) adds nothing that can be
told from the spread. What is left is the single way in and out on each side. If every train turns right, so that none is in
another's way, 61 a minute go through (one run with 40-tile stretches: 69). With random routes the first in line often waits
for a way out that is taken, and those behind it wait too: `ideal.py` puts that at 0.69 of the time in use, so about 42 to 48
is the most any junction with one track each way can pass (inferred).

A way in had a train on the stretch before it in 80 to 90 % of looks, never in all: the rest is the gap while the next one
rolls up. With roads of two tracks brought down to one right at the ports the same junctions do no better (T 37.5, 38 wide
31.3, 54 wide 40.3), so the table has one-track roads for one-track junctions.

Every train always the same way (2 copies, 60 trains): left 42.7 on the 54 against 55.0 on the raised 106; straight on 41.7
against 52.3 (90: 50.7); right 61.3 against 59.3.

## Two tracks each way

`fourfour(half, a, b, right, left, outer, sides)`: right turns from the outer track, left turns from the inner, straight on
from both: 16 routes. With that rule trains side by side never cross each other's way after the port. Other rules were not
tried. The track allows at most 68 of 120 pairs (T: 19 of 28). `LAYOUTS4` holds the sizes found by `search4.py`.
The compact one is no better than one track each way: its left turns are too near the straight tracks for signals, so the
middle stays one block. Four tiles more and 24 more signals nearly double it. The 62 has every pair and is no faster than the
42 (whose two missing pairs are opposite straights on the inner tracks).

Modules with the same port: `straight4`, `bend4`, `split4`, and `lanes4`, 30 tiles, in which a train may change
to the other track; it belongs on the approach, driven from W to E. How far it stands from the junction matters:

| Road between lane change and junction | Trains per minute (42 wide, 100 trains) |
|---|---|
| none | 46.4 (0.3) |
| 28 tiles, one train on each track | 65.9 (0.4) |
| 56 (used above) | 65.1 (4.3) |
| 112 | 69.8 (2.2) |

Signals inside the lane change itself make no clear difference (66.6 without).

## Raised track, no crossings

Elevated rails need production science, so this is a late option. Measured (`measure3.py`; supports by placing by hand):

- A ramp is 16 tiles long, stands north, east, south or west only, and fills 4 by 16 tiles on both levels: nothing passes
  over or under it. Ramps side by side fit at the usual spacing of 4.
- Raised rails have the shapes of ground rails. Each must lie wholly within 11 tiles of a support, or 9 of a ramp's
  upper end, along the track; so supports stand up to 20 apart on straight track. A support takes about 3 by 3 tiles on
  the ground, centred under a joint.
- Under raised track fit rails with their signals and stops, belts, chests, poles, furnaces and assemblers.
- Raised signals stand where they would on the ground. At either end of a ramp only the side away from the ramp has room.
- Raised and ground rails never share a block (21 680 placings). A ramp shares one with the rail at each end, so a block
  runs on from one level to the other unless a signal cuts it.

`weave.py` routes the twelve ways as chains of pieces on both levels, again and again, making any place that two of them want
dearer each time, until none is wanted twice. Supports, ramps and room at the ports are part of it. The result is checked
afresh: no two routes meet unless they share a way in, up to the split, or a way out, from the merge on.

The count of 42 is right: 66 pairs less 12 that share a way in and 12 that share a way out. Both layouts reach it, in the
model and in the game.

| | Rails (raised) | Ramps | Supports | Signals inside | Straight on | Left | Right |
|---|---|---|---|---|---|---|---|
| 106 | 278 (58) | 8 | 8 | 12 | 107 tiles | 91 | 73 |
| 90 | 224 (36) | 10 | 2 | 12 | 144 one pair, 91 the other | 82 | 62 |

In the 106 each left turn curves straight across, two raised and two on the ground, and the straights hop over or duck
under what is left: neither a cloverleaf nor a whirlpool, and shorter than both. In the 90 one pair of straights goes round
the outside. The smallest found is 78 wide (one seed in 16; ways up to 174 tiles; not tried in the game); at 74 none.
Letting neighbouring left turns share track, as in a cloverleaf, gave 74 wide with 40 pairs: hardly smaller. A true
cloverleaf has 38 by count, as each loop shares a middle track with the next. Lifting only the straights over each
other allows 30 pairs at 66 wide, but the left turns then leave room for signals for only 12, so it is worse than the flat 54.

**What it is worth.** With one track each way and mixed routes: nothing, the single way in is already the limit. It
pays where most trains go straight on or left (a quarter more), or later with two tracks each way.
With two tracks each way `ideal.py` gives 0.75 of 8 ways in, about 90 a minute against 65 to 70 for the flat 42 (inferred). To build
it: 16 routes that share a way in or out in fewer cases, ramps in pairs, and `weave.py` taught ports with two tracks; size
unknown, surely well above 106.

## Lock-ups

Two four-ways joined into a ring by two roads, four stations on the other sides (`t_deadlock4.py`), all states searched:

| Junction | 3 trains, shortest way | 3 trains, any way | 4 trains, 2 a station |
|---|---|---|---|
| 38 | none | 128, the same 128 as with one block | none |
| 54 | none | 128, the same | none |
| two tracks, 42 | none | 32, the same | none |
| two tracks, 62 | none | 32, the same | none |
| raised 106 | none | 128, the same | none |
| raised 90 | none | 128, the same | none |

So the signals inside add none. Four trains going any way: 38 wide (55 million
states), 54 wide (137 million) and raised 106 (87 million) lock in 3280 places each, the same as with one block. For the
two-track 42 that case is too big: 1981 places with one block, and with signals not finished at 100 million states.
With a lane change before each two-track 42: none at all (3 trains, any way, 7.4 million states).

With rail signals put inside on purpose the search finds new ones: 292 and 38 (38 wide; 3 trains any way, 4 trains), 824 and 1580
(54), 332 and 1234 (42), 196 and 0 (62), 610 (42 with lane changes, 3 trains any way). **For the raised ones it finds none
even then**, so there the control says nothing about the search, only that trains might stop inside at 20 to 95 places.

In the game, 45 minutes of the fullest runs: no train stood still for good; the longest any took to reach
its next side was 4.7 minutes (`t_long.py`: 38 and 54 wide and both raised with 60 trains, two tracks 42 and 62 with 100).

Ring of four T junctions (`t_deadlock.py`): the signals inside add none. Largest case searched in full with
them: 4 trains, 40 blocks, 35.2 million states. The ring itself can lock: 4 such places when all drive one way round, with
one-block junctions and the same 4 with signalled ones. With rail signals inside instead, on purpose, 112 more appear. On `railkit`'s hybrid network it finds the same 108 locked states as `model.Sim`.

## Limits

- "The best score" is for the places a signal can stand, with 4-way track of the one family in `four`; other shapes of
  the same size might do better. All four sides are alike.
- Where the signals for all pairs get in each other's way (46 wide), pairs are added greedily. For 46 wide 24 was checked
  to be the most: none of the sets of 25 can be had. For others found by `search.py` another choice might hold more.
- The search for lock-ups lists what the signals allow, on the game's rule that a train let in gets every block up to the
  way out at once (seen in the game in 240 looks at trains inside: all 468 signals ahead of them reserved, `t_reserve.py`). It does not hold the game's re-routing of a waiting train, except for a change of way before the
  first junction in one case and, with "any way", at every signal where it waits. At most 4 trains.
- The raised layouts are what a search found, not proved smallest or shortest. Trains went over them in the game; with other
  kinds of train the ramps may cost more.
- Two-way track inside a junction is handled in the code but not tested.
- One kind of train: 21 tiles, nuclear fuel. No U-turns.

## Running the checks

    export PYTHONPATH=<toolkit> FK_FACTORIO=<2.1.28 executable>
    python3.12 -m fk sim start --kickoff --folder gamefolder

| Script | Question | Time |
|---|---|---|
| `t_places.py` | where may a signal stand? | 1 min |
| `t_partition.py` | signals, blocks and paths in the game against the model | 20 s |
| `t_pairs.py [name]` | which pairs run at once, by model and game | 15-60 s each |
| `t_reserve.py` | does a train get its whole way out when it is let in? | 45 s |
| `t_throughput.py T`, `4`, `wide` | trains per minute | 80-100 s each |
| `t_deadlock.py 0 1 2`, `3`, `4` | lock-ups (no game; `4` needs about 4 GB) | 45 s, 45 s, 4 min |
| `t_flight.py` | does that search agree with `model.Sim` where Sim is right? (no game) | 10 s |
| `search.py`, `search4.py 19 27` | size against pairs (no game) | 60-100 s |
| `t_ceiling.py 4 6 '54 wide signalled:60:14'` | trains per minute with more trains than can go through (`:wide` for two tracks) | 40-150 s |
| `t_long.py 45 ...` | does any train stand still for good? | 5-8 min |
| `t_deadlock4.py '2x42 wide' ...` | lock-ups, two four-ways in a ring (no game) | seconds to 3 min each |
| `measure.py`, `measure3.py` | the tables | 1 min |
| `weave.py 53 seeds=16 level=0 share=1 bendy=1.5` | a raised layout (no game) | 10-20 s a seed |
