# Turn drop measurement (data; nothing in `fk` reads it)

Turn pass (2026-12-13), the owner's hypothesis on corpus `hourglass-uneven` (router pass 25,
his answer 2): "a combination of the existing materials on the belt, and the chest landing on a
turn ... one more tile of belting north so it doesnt land on a turn would possibly change it".
Factorio 2.1.27, the oracle's private game (`fk.oracle.oracle.Oracle`, research none, hand 1,
yellow belt 7.5/s a lane), game under `C:\fk\.game\oracle-turn31-*`, started and stopped by the
oracle by pid, its folder deleted. Every figure is a mean over windows 3-6 (plain) or 3-8
(hourglass) of 3600 ticks after a 3600-tick warm-up; the windows agree (spread 0 to 0.033/s,
the per-window figures are in each `run.log` / `.log`).

## Files

- `turnlib.py`: the fixture builder (a belt east from x=0, a test hand at a straight, a turn or
  beside one, traffic upstream on the lane it drops onto) and the runner (place the standing
  layout, supply drivers metered at written rates or freely, sink, fuel burner hands with 50 coal
  by one RCON call, warm up, windows, read every belt's two lanes at the end; read-only Lua).
- `probe.py`, `probe/`: which lane a hand drops onto at a turn (no traffic, three arms, both free
  sides of a right and of a left turn). `probe/probe.log`.
- `plain.py ARM OUT`, `plain_<arm>/` (`design.fk`, `fix.ent`, `cases.json`, `result.json`,
  `run.log`), `plain_<arm>.out`: the plain cases.
- `hg.py FKP LOG [P0RATE]`, `hg_a.fkp` (the stored round-1 layout), `hg_b.fkp` (the same with the
  top row moved one cell north, so p0 drops onto a straight), `hg_a.log`, `hg_b.log`,
  `hg_a_free.log`, `hg_b_free.log` (p0 supplied at 10/s, i.e. as fast as its hand goes).
- `run_all.sh`: the order they ran (one game at a time). `table.py` writes the tables below.

## Where p0 drops

`hg_a.fkp` (the corpus entry's round-1 layout; `corpus\hourglass-uneven\layout.fkp` was
withdrawn, this is the stored copy, md5-equal to corpus pass 22's `runs\hourglass-uneven.none.fkp`
and the layout in `out\hourglass-uneven.png`): p0's fast inserter at (9,8) picks from the chest at
(8,8) and drops onto (10,8), a transport belt facing east fed only from (10,9) facing north: a
**right turn** (north to east). p0 stands west of it, on the turn's outside (the side opposite its
output). It drops onto the **right lane, the turn's inner lane** (game lanes read downstream of the
turn: right lane 4 items a tile, left 1). That lane carries p1-p3 (2.0+1.6+1.2 = 4.8/s, fast
hands 2 cells apart on the straight below; p3 itself drops onto the inner lane of the jog's right
turn at (10,14)); p4-p7's 2.0/s ride the left lane after the jog's side-load.

## What the probe shows

At a turn a hand always drops onto the turn's **inner** lane, from either side it can stand on
(both free sides of a turn are on its outside; the inner sides are the belt itself). This is the
far lane, read either along the incoming or the outgoing line, so F1's "as onto a belt" already
gives it. A hand cannot reach a turn's outer lane. All three arms, both turn hands.

## Plain cases

Delivered/s of the test hand (its chest supplied freely) and the share of the plain bound
`min(its rate alone, 7.5 - the traffic measured upstream)`. Traffic rides the lane the hand drops
onto (a turn's inner lane). "turn R, p0 side" is p0's case (right turn, hand on the side opposite
the output); "far side" is the same turn's other free side; "turn L" a left turn with the traffic
on its inner (left) lane; "before"/"after" the straight tile just upstream / downstream of a right
turn. Traffic made by fast hands upstream metered at the rates shown (2, 4 and 6 cells along the
belt, the test hand at 10), or by the oracle's lane feed (a chest emptied onto the lane as fast as
it has room, topped up every chunk: packed runs).

fast (alone 2.500/s):

| traffic on the lane | made by | room | straight | turn R, p0 side | turn R, far side | turn L | before turn | after turn |
|---|---|---|---|---|---|---|---|---|
| 0.000 | - | 7.50 | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) |
| 1.875 | fast hands 1.875 | 5.62 | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) |
| 3.750 | fast hands 1.875+1.875 | 3.75 | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) | 2.500 (100%) |
| 4.800 | fast hands 2+1.6+1.2 | 2.70 | 1.900 (76%) | 1.900 (76%) | 1.900 (76%) | 1.900 (76%) | 1.900 (76%) | 1.900 (76%) |
| 6.000 | fast hands 2+2+2 | 1.50 | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) |
| 1.875 | packed run | 5.62 | 2.125 (85%) | 2.125 (85%) | 2.125 (85%) | 2.125 (85%) | 2.125 (85%) | 2.125 (85%) |
| 3.750 | packed run | 3.75 | 1.500 (60%) | 1.500 (60%) | 1.500 (60%) | 1.500 (60%) | 1.500 (60%) | 1.500 (60%) |
| 4.800 | packed run | 2.70 | 1.200 (48%) | 1.200 (48%) | 1.200 (48%) | 1.200 (48%) | 1.200 (48%) | 1.200 (48%) |
| 6.000 | packed run | 1.50 | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) | 1.000 (67%) |

basic (alone 0.854/s):

| traffic on the lane | made by | room | straight | turn R, p0 side | turn R, far side | turn L | before turn | after turn |
|---|---|---|---|---|---|---|---|---|
| 0.000 | - | 7.50 | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) |
| 1.875 | fast hands 1.875 | 5.62 | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) | 0.854 (100%) |
| 3.750 | fast hands 1.875+1.875 | 3.75 | 0.842 (99%) | 0.846 (99%) | 0.846 (99%) | 0.846 (99%) | 0.846 (99%) | 0.846 (99%) |
| 4.800 | fast hands 2+1.6+1.2 | 2.70 | 0.800 (94%) | 0.800 (94%) | 0.800 (94%) | 0.800 (94%) | 0.800 (94%) | 0.800 (94%) |
| 6.000 | fast hands 2+2+2 | 1.50 | 0.750 (88%) | 0.750 (88%) | 0.750 (88%) | 0.750 (88%) | 0.750 (88%) | 0.750 (88%) |
| 1.875 | packed run | 5.62 | 0.833 (98%) | 0.833 (98%) | 0.833 (98%) | 0.833 (98%) | 0.833 (98%) | 0.833 (98%) |
| 3.750 | packed run | 3.75 | 0.750 (88%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.750 (88%) | 0.750 (88%) |
| 4.800 | packed run | 2.70 | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) |
| 6.000 | packed run | 1.50 | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) | 0.500 (59%) |

burner (alone 0.792/s):

| traffic on the lane | made by | room | straight | turn R, p0 side | turn R, far side | turn L | before turn | after turn |
|---|---|---|---|---|---|---|---|---|
| 0.000 | - | 7.50 | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) |
| 1.875 | fast hands 1.875 | 5.62 | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) | 0.792 (100%) |
| 3.750 | fast hands 1.875+1.875 | 3.75 | 0.783 (99%) | 0.779 (98%) | 0.779 (98%) | 0.779 (98%) | 0.779 (98%) | 0.783 (99%) |
| 4.800 | fast hands 2+1.6+1.2 | 2.70 | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) |
| 6.000 | fast hands 2+2+2 | 1.50 | 0.667 (84%) | 0.667 (84%) | 0.667 (84%) | 0.667 (84%) | 0.667 (84%) | 0.667 (84%) |
| 1.875 | packed run | 5.62 | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) | 0.750 (95%) |
| 3.750 | packed run | 3.75 | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) |
| 4.800 | packed run | 2.70 | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) |
| 6.000 | packed run | 1.50 | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) | 0.500 (63%) |

## The hourglass (p0 asked 2.4/s; then supplied freely)

| layout | p0 drops onto | p0 asked 2.4 | p0 free | c6 / c7 (asked 1.15) |
|---|---|---|---|---|
| (a) stored round 1 | the inner lane of a right turn, behind 4.8/s | 2.200 | 2.200 | 1.00 / 1.10 |
| (b) top row one cell north | a straight, behind 4.8/s (turn one cell on) | 2.200 | 2.200 | 1.10 / 1.00 |

Every other end met in both (p1-p7 at their asks, c0-c5 1.15). The plain bound says 2.4 (2.4 <
room 2.7). Moving the drop off the turn changes nothing at p0; c6 and c7 swap 1.0 and 1.1.

## Conclusion

- **The turn: not confirmed.** A drop onto a turn without traffic is as onto a belt (100%, every
  arm, both turn sides, both hands of turn). With traffic, of 120 cells (3 arms x 8 traffic cases
  x 5 positions against the straight), 108 give the straight's figure exactly, 9 differ by at most
  0.004/s (one item in 15 s), and 3 differ: a basic hand behind a packed run at 3.75/s gets 0.50 on
  a turn (all three turn cases) against 0.75 on a straight, before or after the turn. The hourglass with the drop moved
  one cell off the turn gives p0 the same 2.2/s.
- **The traffic: confirmed, and alone.** A drop onto a lane that already carries items can deliver
  less than the lesser of its rate and the lane's room, on a straight as much as on a turn: a fast
  hand 1.9/s into 2.7/s of room behind fast hands (the hourglass's 2+1.6+1.2), 2.125 into 5.6/s
  behind a quarter-lane packed run, 1.2 into 2.7 behind a packed run; basic and burner hands lose
  less (88-99% behind fast hands, 59-63% behind packed runs at half a lane and more). No traffic
  level is safe for every pattern: 25% made by a packed run already costs a fast hand 15%.
- **The plain fact** (no estimate): *a hand is sure of its own rate only on a lane that carries
  nothing upstream of its drop; onto a lane that already carries items the room is an upper bound,
  not a figure it reaches; whether the lane turns under the drop makes no difference.*
- **F1 rows** (proposed wording):
  - "inserter drop onto a turn, a splitter half or an underground end | as onto a belt: on a turn
    the far lane is the turn's inner lane (a hand cannot reach its outer lane), and it delivers as
    on a straight. An underground exit takes drops from every side"
  - "inserter drop onto a lane that already carries items | the items coming along the lane go
    first: it delivers at most the lesser of its rate and the lane's room left past its drop, and
    can deliver less (a fast hand 1.9/s into 2.7/s of room behind three fast hands); only a drop
    onto a lane carrying nothing upstream of it is sure of its rate"
- **For the router**: avoiding a drop on a turn buys nothing. What would follow the fact without
  an estimate: a driver whose ask must be met is laid onto a lane carrying nothing upstream of its
  drop (its own lane, the lane's head, i.e. the busiest driver first along the lane, or a second
  hand), and the judge reports a drop behind traffic as bounded, not met. In hourglass-uneven the
  busiest driver (p0, 2.4) is the last of four on its lane; first along it, it would drop onto an
  empty lane.
