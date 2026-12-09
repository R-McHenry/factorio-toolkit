# 5.0.7: hand-laid belts on any net, makers onto them, and turned designs (2026-12-08)

## A hand-laid belt stands on any net (exp10 finding 14; the plan waited on it)

A seed or a held route on either net of a lanes pair, or on the pair itself, is now honoured:
- **Where your words go:** `seed`, `unroute` and `hold` on a member net are written to the pair's
  file, which is the one the route step reads. Each piece keeps its own net, and seeds of the two
  members merge into one.
- **How the pair is searched:** it is searched whole over the seed, each net's tree seeded with its
  own pieces, with growth one net at a time as the fallback.
- **The seed is kept as laid:** no turn, tunnel or splitter on a seed belt. A result that would move
  one fails, naming the piece. The repair pass keeps seeds, `--fresh` reads this build's seeds, and
  a held pair that doesn't connect is completed through its pieces (S5).

## Makers onto the belt

- **Drops onto the belt:** a maker can drop onto a host stretch its own tree already rides, so gear
  makers along a plate belt hand gears straight onto its other lane with no stub or loop.
- **`net NAME any`** is honoured by the search, not only the judge: a driver joins wherever it
  reaches some consumer.
- **A machine is an end only of the nets asked of it.** A gear maker taking plates is not a gears
  end.
- **Start lanes come from the trace.** A pair's start takes the lanes the trace gives, so coal
  arriving on one lane runs straight in beside the ore. `lanes.foreign_ends` judges an out-port only
  on the lanes its item reaches.
- **A one-item in-port** into a pair tries the pair's lane for it first. The feeding net is asked
  for that lane only where the pair relied on it, and the judge refuses the feeding net if the item
  arrives on the other lane. An open port assumes nothing.

exp10 repros (also `tests/test_pair_join.py`):

| repro | 5.0.6 | 5.0.7 |
|---|---|---|
| seeded plates and gears along | seed ignored; 37 belts plus a trunk of 29, over 10 columns | all 23 seed tiles stand on one column; gears by 2 inserters, 0 belts |
| makers above the furnaces | 40 belts, gears by a 4-belt stub | 31 belts, straight, gears 0 belts |
| makers beside the furnaces, `net plates any` | 93 belts | 25 belts, straight |
| ore\|coal join (old line) | 117 belts | 55 belts; 1 belt with the lanes as exp10 now declares them |

Two of exp10's hand layouts were not routable as written:
- With plain `net plates`, every furnace must reach every consumer, so a furnace beside a gear maker
  keeps a short plate loop. Write `net plates any` when any furnace may feed any consumer.
- The one-tile side-load drawn by hand for the old ore|coal join would have put ore on coal's lane.

`compiled.ROUTER` is "5.0.2", so every stored unit is laid again once.

Not done:
- The search never tunnels under a Fixed goal tile, which would be a cheaper ore route.
- A chest that takes more than its ask is still refused a hand upstream of the other ends. This is
  deliberate: one hand would starve them.

## Turned designs (`assessment-20261208/ISOTROPY-AUDIT.md`)

- **`fkcore/frames.py`:** a scene graph of coordinate frames, with values tagged by frame, `in_`
  conversion and exact quarter turns. Its acceptance test converts local coordinates in a module
  nested 12 deep to the top level in one call, checked against composing one level at a time.
- **`tools/isotropy.py`:** builds a design at each rotation and compares the results turned back.
- **Three bugs fixed through frames:**
  - Beacons under a turned module were silently dropped: red-chain lost all 142.
  - Un-turning wasn't the inverse of turning for non-square frames, so ports flipped lanes.
  - Combinators crashed in a quarter-turned module.
- **Still to do:** sealed frames in any quadrant, single machines, ports and Stack growth as
  vectors, and pole tie-breaks. These follow the audit's migration plan.

## Measured

- **router_tests:** 861 of 861 on the pair-join branch, and 851 of 851 on main with the rotation
  fixes.
- **spec_status:** 0 red.
- **Fuzz:**
  - 189 of 190 designs routed whole;
  - 2 nets failed, both z3_43's, which can't be routed as designed;
  - 0 wrong-lane checks;
  - 87.2% delivered.
- **Corpus:** 25 of 32.
- **Steps golden:** retaken once, for belt-switch's tap: 36 belts to 35.
- **On merged main:** exp10's repros run as in the table above. The full checks on the merged
  result were run after the release.
