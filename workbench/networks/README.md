# Train networks: a tree with waiting zones, and a wall of bricks

Two studies (`tree/`, `bricks/`, each with its README), and then both layouts built from the toolkit's own library (`toolkit/`). One kind of train (locomotive, wagon,
locomotive, nuclear fuel), one train a station, half the stations load and half unload. All numbers are from the game (2.1.28), traffic seeds 11 to 13, 8 minutes after 2 of warm-up.

## Side by side, on the same sites

Trips a minute, then tiles of track. "With circuits": most stations of the study's walls have two stops of one name, one for each way in. The game would book a train to each, so
the two have to share one booking by a circuit; the bench did that for them.

| Sites | Tree | Wall, no circuit needed | Wall, with circuits |
|---|---|---|---|
| 12, even grid | 34 on 1167 | 35 on 3759 | 32 on 2910 |
| 24, even grid | 53 on 3531 | 58 on 7177 | 60 on 10609 |
| 48, even grid | 80 on 8959 | 86 on 14653 | 105 on 21577 |
| 12 factory blocks of any size | 36 on 1883 | 31 on 3440 | 35 on 3440 |
| 24 factory blocks | 53 on 4420 | 49 on 8371 | 58 on 8371 |
| 48 factory blocks | 70 on 9437 | 64 on 19054 | 95 on 18319 |
| 24 rough sites, lakes | 50 to 54 on 4400 to 5000 | | 48 to 51 on 8600 to 9300 |
| 48 rough sites, lakes | 61 on 10000 to 10900 | | 59 to 64 on about 18000 |

Ground used, over that of the blocks alone: tree 1.4 to 1.6 times, wall 1.8 to 2.0 times. No train stood still for good in 30 minutes in any of these.

- **The tree takes half the track or less everywhere.** It carries as much as a wall at 12 stations, and more than one without circuits on factory blocks.
- **The wall carries more from about 24 stations on,** most on an even grid. A tree ends near 80 trips a minute whatever hangs on it: everything passes one middle.
- **Raised track gained nothing** in a wall; in a tree it was not tried.

## From the toolkit's library (`toolkit/`)

Stations stand where the design puts them, not on the sites above, so these are not the same scenes. Every wall here has dead-end bays, which need no circuit.

| Stations | Tree | Wall |
|---|---|---|
| 12 | 33.9 on 1143 (`examples/rails/tree.fk`) | 35.1 on 2613 (`examples/rails/wall.fk`) |
| 24 | 43.8 on 2539 | 61.9 on 6005 |
| 48 | | 93.8 on 12919 in two courses, 85.2 on 12803 in four |

In runs of 30 minutes with the best number of trains and with too many (8 and 11, 9 and 11, 16 and 22, 18 and 22, 38 and 46), no train stood still for good. With too many, trips fall to
between a third and a half: the trains have no free station to go to.

The junctions are the toolkit's own designs. They let every pair of ways through that signals can, also where side roads stand opposite each other, which the studies had to avoid.

## What to build

1. **A bay is one block, from the stop to its mouth, however long.** The game counts a train at its stop until it has left the stop's block; a signal half way sends the next train too soon (`guard/t_longbay.py`).
2. **Trains wait only on one-way track, as long as a train.** Everything else gets chain signals: a train goes in when its way out is free.
3. **Tree:** up to six stations on one track, then a stretch of road, then the next six. From 48 stations four tracks in the middle.
4. **Wall:** two courses round one middle highway cannot lock up. Every turn at every joint; near turns alone locked in all three long runs. 60 tiles from side road to side road, for one waiting train.
5. **The stations on one side road are of one kind,** so that no train has to go from one to the other.

## Not known

Longer trains, other fuel, several trains a station, a tree with raised track, how two stops share a booking in practice, whether a wall of four courses locks up after hours.
