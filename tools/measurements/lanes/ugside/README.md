# Underground side-load measurement (data; nothing in `fk` reads it)

Question: a belt with item A on its left lane and B on its right lane runs into the SIDE of an
underground belt end. Which lane goes through, onto which lane, which is blocked? F1's rule: "the
incoming lane on the open side goes through, onto the near lane; the closed side is blocked" (an
entrance is open upstream, an exit downstream).

Factorio 2.1.27 (the oracle's private headless game, research none, yellow belts and yellow
underground-belts, 7.5/s a lane), game dir `C:\fk\.game\oracle-ugside-*`, started and stopped by the
oracle by pid, its folder removed. Game pids seen: before the run only 30148 (not mine); the runs
used pids 38176 (first attempt, failed in the sink, stopped by the oracle) and 34356 (the result);
after: only 30148.

## Files

- `ugsidelib.py`: fixture builder and runner (copied from the turn measurement's approach).
- `run.py OUT`: builds the five fixtures, runs the game, writes `OUT/run.log`, `OUT/result.json`.
- `out/`: `design.fk`, `fix.ent`, `cases.json`, `run.log`, `result.json` of the run reported here.

## What was placed

Five fixtures on a diagonal 22 tiles apart on both axes (no undergrounds pair across fixtures; each
lone exit has no underground within 10 tiles behind it). In each, a feeding belt of 6 tiles heads
north into the south side of the underground tile at (fx, fy).

How lanes were filled: a design pair port `port aK_in, bK_in: in iron-plate | copper-plate @(x, y, s)`
at the south end of the feed belt; the oracle stands in-line chests that feed the **left lane with
iron-plate (A)** and the **right lane with copper-plate (B)**, supplied saturating (metered at 60/s
over the port; a lane takes 7.5). No inserters were used.

The sink is one out port `out iron-plate, copper-plate` (a sushi net, written `limited`, drained
freely by the oracle), one for each fixture; items reaching it are counted per item by the
oracle's per-connection counters (window means, 1800 ticks, 3 windows after a 1800-tick warm-up
and one more window: all four windows are identical). Lane contents (item names per lane of every
belt and underground belt) were read at the end with read-only Lua.

| case | fixture |
|---|---|
| 1 | lone exit (ug=out) heading E at (8,8), belts (9..12,8) E, sink east of (12,8) |
| 2 | lone exit heading W at (30,30), belts (26..29,30) W, sink west |
| 3 | entrance (ug=in) E at (49,52), exit E at (52,52), nothing feeding the entrance, belts (53..56,52) E, sink east |
| 4 | entrance E at (74,74) fed from the south, exit E at (77,74), belts (78..81,74) E, sink east |
| 5 | lone exit E at (96,96), belts (97..99,96) E, belt (100,96) N, edge port sink on its north side |

## Results

Lane names looking downstream (line 1 left, line 2 right). A = iron-plate on the feed belt's left
(west) lane, B = copper-plate on its right (east) lane. Sink rates in items/s per item.

| case | sink iron (A) | sink copper (B) | passes | onto | blocked | downstream lanes | feed belt | F1 rule |
|---|---|---|---|---|---|---|---|---|
| 1 lone exit E | 0.000 | 7.500 | B (right) | exit's right (south) lane | A | right: copper 4/tile, left empty | both lanes full (4+4/tile) | agrees |
| 2 lone exit W | 7.500 | 0.000 | A (left) | exit's left (south) lane | B | left: iron 4/tile, right empty | both lanes full | agrees |
| 3 paired exit E | 0.000 | 7.500 | B (right) | exit's right (south) lane | A | right: copper 4/tile, left empty | both lanes full | agrees |
| 4 entrance E | 7.500 | 0.000 | A (left) | entrance's right (south, near) lane | B | right: iron 4/tile through the exit and on, left empty | both lanes full | agrees |
| 5 lone exit E, turn N, edge sink | 0.000 | 7.500 | B (right) | exit's right lane | A | right: copper 4/tile along the east run, the turn tile (100,96) heading N holds copper 5 on its right lane, left empty | both lanes full | agrees |

Each passing lane delivers a full 7.5/s (a full yellow lane); the blocked lane's item never
reaches anything downstream, and the feed belt's two lanes stay packed (4 items a tile on each),
so the blocked lane backs up to the source while the open one flows.

Reading: the feed belt heads north, so its left lane is its west lane and its right lane its east
lane. An exit heading east (cases 1, 3, 5) is open on its east (downstream) side: the east (right)
lane B passes. An exit heading west (case 2) is open on its west side: the west (left) lane A
passes. An entrance heading east (case 4) is open on its west (upstream) side: the west (left)
lane A passes. In every case the passing lane lands on the south lane of the underground (the
side the belt came from): the right lane of an east-heading one, the left lane of a west-heading
one. The lone exit (cases 1, 2, 5) behaves exactly as the paired exit (case 3).
