# junction: train junctions with signals inside

An extension of `railkit` (copied here; its own files work as before). A junction cut into small blocks by chain signals
lets trains through together when their routes do not cross or merge. Trains still never wait inside: chain signals in
and inside, a rail signal out.

| File | What it holds |
|---|---|
| `signals.py` | the algorithm: rail pieces and routes in, chain signals out |
| `junctions.py` | `signalled(module)`; `four(...)`, 4-way track made from numbers; roads and loops to test in |
| `search.py` | sizes of 4-way against pairs that can run at once (no game needed) |
| `flight.py`, `flight.cpp` | every state several trains can reach, with trains part way through a junction |
| `measure.py`, `clash.txt` | measured in 2.1.28: which rails overlap, which places for a signal collide with a rail |
| `game.py` | added: `governs`, `drives`, `watch`; `build` refuses a signal that could not be placed by hand |
| `kit.py`, `model.py` | changed: a module may carry signals inside; overlaps are the measured ones |
| `draw_junctions.py`, `shot.js` | `junctions.html`, `junctions.png` |

## The algorithm

1. A joint can be cut if a signal for it stands clear of all rails, speaks for that joint alone, and no third rail
   overlaps both sides of it. Two signals on one rail stand at least two tiles apart. (`t_places.py`: 0 of 3426 places
   and pairs of places differ from the game's own answer.)
2. Cutting every such joint gives the smallest blocks, so the most pairs of routes that share no block.
3. The fewest cuts that keep those pairs are found exactly: for each pair still tied, some joint on the way that ties
   them must be cut; a smallest set that meets all of these is solved for, until no pair is tied.

## Results

Pairs of routes that can run at once, model and game alike (each pair driven once in the game):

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

Trains per minute, 18 trains going round for good, 8 copies with their own random routes, 6 minutes after 2 of warm-up
(mean, standard deviation over copies):

| Junction | One block | Signalled |
|---|---|---|
| T | 24.7 (0.3) | 37.8 (0.8) |
| 4-way, 30 | 24.8 (0.4) | 24.8 (0.4), all that fit |
| 38 | 23.0 (0.3) | 34.6 (1.0) |
| 46 | not run | 36.9 (1.2) |
| 54 | 20.8 (0.4) | 39.4 (1.3) |

No train was ever seen standing inside a junction, hurt, or without a path. Whether the junction or the roads set the
pace in the signalled cases was not measured. More signals than the fewest made no clear difference (T: 38.0 against
37.8).

Lock-ups, ring of four T junctions (`t_deadlock.py`): the signals inside add none. Largest case searched in full with
them: 4 trains, 40 blocks, 23.9 million states. Driven all one way round, the ring itself can lock: 16 such places with
one-block junctions, the same 16 with signalled ones. With rail signals inside instead, on purpose, 276 more appear, so
the search does see that kind of fault. On `railkit`'s hybrid network it finds the same 108 locked states as `model.Sim`.

## Limits

- "The best score" is for the places a signal can stand, with 4-way track of the one family in `four`; other shapes of
  the same size might do better. All four sides are alike.
- Where the signals for all pairs get in each other's way (46 wide), pairs are added greedily. For 46 wide 24 was checked
  to be the most: none of the sets of 25 can be had. For others found by `search.py` another choice might hold more.
- The search for lock-ups lists what the signals allow, on the game's rule that a train let in gets every block up to the
  way out at once (seen in the game in 240 looks at trains inside: all 468 signals ahead of them reserved, `t_reserve.py`). It does not hold the game's re-routing of a waiting train, except for a change of way before the
  first junction in one case. It was not run on the 4-way junctions.
- Two-way track inside a junction is handled in the code but not tested.
- One kind of train: 21 tiles, nuclear fuel. No U-turns.

## Running the checks

    export PYTHONPATH=<toolkit> FK_FACTORIO=<2.1.28 executable>
    python3.12 -m fk sim start --kickoff --folder gamefolder

| Script | Question | Time |
|---|---|---|
| `t_places.py` | where may a signal stand? | 6 s |
| `t_partition.py` | signals, blocks and paths in the game against the model | 20 s |
| `t_pairs.py [name]` | which pairs run at once, by model and game | 15-40 s each |
| `t_reserve.py` | does a train get its whole way out when it is let in? | 45 s |
| `t_throughput.py T`, `4`, `wide` | trains per minute | 80-100 s each |
| `t_deadlock.py 0 1 2`, `3`, `4` | lock-ups (no game; `4` needs about 4 GB) | 45 s, 45 s, 4 min |
| `t_flight.py` | does that search agree with `model.Sim` where Sim is right? (no game) | 10 s |
| `search.py` | size against pairs (no game) | 60-100 s |
