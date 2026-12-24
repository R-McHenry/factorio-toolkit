# timeplan: a factory that builds itself, planned over time

The base game from a bare start to a rocket, as one linear program over time (`model.py`): machines standing, recipes running, hand crafting,
building and research in every step, all from one stock. `sched.py` gives every technology a definite moment to open; `free.py` also solves for
the length of each step, as a run of small linear programs. `show.py` prints a plan. Data: a dump of 2.1.28.

What makes it optimistic: machines are real numbers, nothing has a place, belts and trains take no time, ore patches never run out, no
biters. The table `WITH` (belts, inserters, poles that go down with each machine) and 0.5 s of the player's time per thing placed are guesses.
Productivity modules and beacons are left out, which makes it pessimistic there. Technologies outside the way to the silo are left out too.

With technologies that open gradually, 60 minutes is not enough and 90 is: no plan under these assumptions beats a time in between.
