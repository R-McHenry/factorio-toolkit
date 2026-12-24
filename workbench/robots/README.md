# How fast construction robots build

Measured in the game (2.1.28) for the plan over time (`scripts/timeplan/robots.py`): one to four roboports with robots and a chest of what is wanted, ghosts of
belts in a block some tiles away, and how many are left twice a second. `build.py` (distance), `more.py speed` (research, cargo), `more.py charge` (crowding).

| Robots, roboports | Tiles of way | Robot speed research | Things a second |
|---|---|---|---|
| 10, 1 | 11.5 / 26.5 / 41.5 | none | 1.44 / 0.62 / 0.42 |
| 25, 1 | 11.5 / 26.5 / 41.5 | none | 3.29 / 1.64 / 1.02 |
| 50, 1 | 11.5 / 26.5 / 41.5 | none | 6.68 / 3.18 / 2.12 |
| 20, 1 | 16.5 / 41.5 | +35% | 2.69 / 0.95 |
| 20, 1 | 16.5 / 41.5 | +75% | 3.54 / 1.19 |
| 20, 1 | 16.5 / 41.5 | +120% | 4.50 / 1.42 |
| 20, 1 | 16.5 / 41.5 | +240% | 7.00 / 2.08 |
| 50, 1 / 100, 1 / 200, 1 | 27.5 | +35% | 3.2 / 3.7 / 3.2 over the whole job |
| 100, 2 / 200, 4 | 27.5 | +35% | 5.3 / 9.6 |
| 50, 1 / 100, 1 | 27.5 | +120% | 4.6 / 4.2 |
| 200, 2 / 200, 4 | 27.5 | +120% | 8.0 / 12.5 |

- **A thing is a flight.** Its time is the way there and back at the robot's speed, 3.6 tiles a second and what research adds, and about a second more.
- **A robot takes one thing a flight.** Cargo research (+1, +3) changed nothing.
- **A roboport charges only so much:** about 1 MW, half of what its four places could give, since robots queue. A tile flown takes 5 kJ. 200 robots over one roboport
  build no faster than 50; with four roboports they build three times as fast.
- **The big run's own sites agree** (`claude/keystone-run`, `keystone/cards.md`): with 190 and 340 tiles of way the rule gives 60 and 127 minutes with 40 robots, built in 57 and 122.
  With 100 and 174 robots it gives 51 and 29 for the second, built in 60 and 40: hopeful for a large swarm.
