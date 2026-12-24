# Where the run stands (23 December, 14:17, before the move to the EliteDesk)

**Running on zach:** play `tern` (`ts.plan`, resumed at 2h35, to 5h30), pid 279250, started 14:18:58. Its game is `/home/rory/fk/.game/tern`, the bench `/home/rory/fk/.game/tern-bench`.
Runs live in `/home/rory/fk-runs/tern-*` as frozen copies. Spine's games and `~/fk-linuxmem`, `~/lab-linuxmem` are other people's.

**On this machine from now on:** my wrappers (`lspz.sh`, `look.sh`, `waitt.sh`, `zsync.sh`, `pcs.sh`) say `cd /c/fk/tern`, `PYTHONPATH='C:\fk'` and call `zfk.py` over ssh. On zach
itself the root is `/home/rory/fk`, `zfk.py` is `python3 -m fk`, and nothing has to be brought or pulled: `zsync.sh` falls away, the record is read where it is written
(`.game/tern/plays/ts.jsonl`; `names.py`, `cmp2.py`, `stk.py` take the path). Generators have `C:/fk` in a few places too: `grep -ln "C:[/\\\\]fk\|/c/fk" *.py *.sh *.lua`.

## Changed in the last hour (all in make_plan.py / rockets.py, regenerated into tern.plan)
- the silos get the asking chests of 12,3 and 12,7 (`decon` before `silo:`): two mall programs had put them back, and the silo stood without its feed from 154 to 177m
- `on robots2`: every minute that thirty finished construction robots lie in stock, twenty-five go into the port (308,-26); two hundred had lain in chests. 408 builders by 168m
- a second station (`station()`): silo 1 sends hub S1 and its machines, silo 2 hub S2 (`p2a` on platform-2); then both the ship's half. Starter pack >= 2, crushers and collectors >= 6
- rockets: a hub's launch is tried four times (45, 90, 150, 210 s), a load leaves 110 s after it was ordered: at 2h50 all builders were busy and the pack was not aboard, the
  launch was refused, `p1a` had no platform and the play stopped with `read failed: no surface or force`. Four tries did not help: an order for the silo
  queues behind every ghost (1,500 of them), and the pack was not aboard after 3.5 minutes. So `ready()` in rockets.py now also waits for `robots construction idle >= 10`
  before anything is ordered into a silo. Not proven: the play that has it was started as this was written. Still open: a load that is only partly aboard leaves all the same
- better, and the game's own way: requests on the platform's hub, which the silo fills with logistic robots (they are mostly free) and launches full. Try on the bench first;
  the library's platform.lua says the hand-over of a starter pack does not work by script in 2.1.27, cargo for a standing hub is not tried
- `b_red3` (new, nets): the second field's circuits on to the eight red makers at (143,80), which never had any; half of theirs back to `b_pu2`. Pasted when `pu2` stands
- blue science gets its circuits back: even split at 171m, first call when space packs come. It had made none since 156m, 44 of 46 laboratories stood

## What limits, measured
- advanced circuits: 110 a minute made, wanted: blue 93, first processors 50, second 54, ports and modules. `b_red3` gives about 80 more. More of them (a rib with nets) is the next doubling
- processing units 25 a minute = a rocket in two minutes; the second field (ec2) and `pu2` double it. Builders are the pace of st2, ec2 and pu2 (about 1,500 ghosts at 169m)
- space packs 34 a minute a station; engine 500 and Vulcanus 1000

## Next
1. see S1's hub stand (when builders come free, some time from 3h) and its machines; `siloc.lua` prints silos, cargo and platforms; check each load is whole before it leaves
2. against Rory's targets, still missing on Nauvis: T2 modules, red belts, beacons. The labs have room before the space packs: `logistics-2`, `bulk-inserter`, `speed-module-2`, then
   75 production packs for `effect-transmission` (25 electric furnaces, 25 productivity modules, 750 rails, about 625 steel and 250 red circuits), given to ten laboratories by `carry`
3. spider rockets stand in for the mine campaign Rory described (mines cost robots); say so in the report. Raids end at 206m
4. ship, Vulcanus; then the full replay from start, tips and friction (68 entries), and stop everything of mine
5. the goal Rory set at 14:13: "review my initial tips notes/your notes and continue". The review is done (tips.md read whole against the run; what it showed is 2 and 3 above and
   the block "What limits"); the tips of this stretch are not in tips.md yet: robots finished but in chests, a slot program that takes back a chest, circuits given to one
   user and never given back, an order for a silo queues behind every ghost
