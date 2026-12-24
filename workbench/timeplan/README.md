# timeplan: a factory that builds itself, planned over time

The base game from a bare start to a rocket, as one linear program over time (`model.py`): machines standing, recipes running, hand crafting,
building and research in every step, all from one stock. `sched.py` gives every technology a definite moment to open; `free.py` also solves for
the length of each step, as a run of small linear programs. `show.py` prints a plan. Data: a dump of 2.1.28.

What makes it optimistic: machines are real numbers, nothing has a place, belts and trains take no time, ore patches never run out, no
biters. Two settings say what kind of run it is: `ACT`, seconds for each thing placed, and `INFRA`, what goes down with a machine: `lean` (one
inserter for each input or output it does not handle itself, belts shared by two rows, counted on paper), `full` (looser) or `none`.
Productivity modules and beacons are left out, which makes it pessimistic there. Technologies outside the way to the silo are left out too.

**A true bound** (`t3.py`): let technologies open gradually, and let a machine or a technology count for the whole step in which it arrives. No plan in
this model can do better than that, and in 60 minutes it reaches 0.83 of the goal, so 60 minutes is impossible here. 75 is not ruled out.
Plans that keep every rule (`free.py`) are the other side.

## Results (30 steps, `lean`, each still a little above its best)

| seconds for each thing placed | rocket after | things placed |
|---|---|---|
| 0.5 (a person) | 101 min | 8,400 |
| 1/60 (one a tick) | 59 min | 46,700 |
| 0, and items move for free | 45 min | does not matter |

All three have settled for this order of technologies and 30 steps; another order or finer steps could still beat them. With no build time and free movement the plan uses
burner drills only (24,700 of them, half fed by hand at no cost): the bare drill is the cheaper one. At one thing a tick it uses electric drills only (2,970).

**Burner against electric drills.** Early plans built only burner drills. First cause: they got their belts for free. Second and real cause: the
electric drill has a technology of its own that the silo does not need, so the plan did not have it (`EXTRA` in `free.py` now adds it). With it the
plan has 537 electric drills and 159 burner drills, and is 7 minutes faster (108.5 to 101.3).
For 1 ore a second, belts and inserters included: burner 58 iron, 20 stone, 6 copper ore, 12 things to place, 0.15 coal an ore; electric with its
share of a steam engine 57 iron, 9.5 copper ore, about 7 things, 0.045 coal an ore. Without the inserters and belts the burner drill is the cheaper one (36 iron against 53).

**The least belt, without a layout** (`beltbound.py`): a joined belt that touches n machines of w x w has at least n (w^2 + 1) / (2w + 2) - (2w + 3) tiles,
any shape, no undergrounds. 100 assemblers: 116; straight rows need 150, double that with inputs and outputs on belts of their own. A second limit is carrying: items a
second x distance / 15. It grows faster than the number of machines, so big factories are ruled by it. The carrying limit is not in the plan yet.

Next: whole machines and whole inserters; the carrying limit; other technologies that pay for themselves (robots, modules, mining productivity).
