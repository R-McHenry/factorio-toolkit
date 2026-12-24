# timeplan: a factory that builds itself, planned over time

The base game from a bare start to a rocket, as one linear program over time (`model.py`): machines standing, recipes running, hand crafting,
building and research in every step, all from one stock. `sched.py` gives every technology a definite moment to open; `free.py` also solves for
the length of each step, as a run of small linear programs. `show.py` prints a plan. Data: a dump of 2.1.28.

What makes it optimistic: machines are real numbers, nothing has a place, belts and trains take no time, ore patches never run out, no
biters. The table `WITH` (belts, inserters, poles that go down with each machine) and 0.5 s of the player's time per thing placed are guesses.
Productivity modules and beacons are left out, which makes it pessimistic there. Technologies outside the way to the silo are left out too.

**A true bound** (`t3.py`): let technologies open gradually, and let a machine or a technology count for the whole step in which it arrives. No plan in
this model can do better than that, and in 60 minutes it reaches 0.83 of the goal, so 60 minutes is impossible here. 75 is not ruled out.
Plans that keep every rule (`free.py`) are the other side.
