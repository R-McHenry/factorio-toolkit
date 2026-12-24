# Bricks: highways across, side roads up and down

**The answer.** Factories of different sizes, in two courses round one middle highway, with every turn built at every joint, carry 35 trips
a minute for 12 stations, 57 for 24 and 90 for 48. Such a wall cannot lock up (section 4), **if each station takes one booking at a time**; see the next paragraph. It gets long. With more courses the
wall is squarer, but its inner side roads must then let trains pass, and have a place where they can wait. That gives about 60 for 24 and 95 to 99 for 48, with a little less track; it could lock up in principle and did
not in 40 minutes. Regular, dense sites carry most: 104 for 48, with a course for every row. Rough ground with lakes is the weak side: 48 to 51 for 24, 58 to 64 for 48, with jams of minutes.

**What that needs: one booking a station.** Most stations here are entered from both ends and so have two stops of one name. The game counts each stop for itself: with a limit of 1 on each, a second train may be
sent to the other stop while the first is still inside. The bench books the two as one, so every trip count and every "cannot lock up" for such a station holds only if both stops share one booking (a circuit), or if the
station has one stop. It touches all twins, through stations and stations on the road itself: `E`, `G`, `S`, all block walls `b...` and the rough ones `R...`. It does not touch the dead-end bays (`Y`).
Without circuits, with one stop a station and all trains coming in from the middle highway (`s2`), the same walls carry less: 31 for 12, 49 for 24 and 64 for 48, still without any circle. Where a circuit is unwanted, dead-end bays
are probably the better choice (57 on even24); they were not tried on blocks.

`walls.png` shows a blocks, an even and a rough network; `blocks.png` 48 factory blocks both ways; `parts.png` the joints and side roads.

## What was built

Highways run across: two one-way tracks side by side, never broken. Side roads run up and down: one track, used both ways, with
the stations on them. The ground between two highways is a *course*, the ground between two side roads a brick.
"Brick" was read as side roads shifted from one course to the next. The person who asked confirmed that and widened it: a side road may
stand anywhere, so that bricks match factories of different sizes. So every side road has a place of its own (`wall.py`); lined-up side roads were built only to
compare. No drawing of the YouTuber's own layout was found, so nothing here is checked against it.

## 1. Final numbers

Measured in the game on traffic seeds 11 to 13, 8 minutes after 2 of warm-up; standing still: one run of 30 minutes, seed 11. Designs and numbers of trains were chosen on seeds 1 and 2 (48
stations: mostly seed 1). Spare ground: all ground over that of the blocks alone. Last column, worked out without the game (`rings.py`): how many trains it takes to fill the smallest circle of trains waiting for each
other. "None": it cannot lock up.

<!--table-->
| Scene | Design | Trips a minute (sd) | Track | Signals | Trips per 1000 tiles | Seconds a trip | Trains | Spare ground | Standing still after 30 minutes | Trains that fill a circle |
|---|---|---|---|---|---|---|---|---|---|---|
| even6 | `Y6` | **20.2** (0.8) | 1539 | 94 | 13.2 | 6.6 | 4 |  | 0 | none; 6 if 1000 tiles longer |
| even12 | `Y12` | **34.6** (0.7) | 3759 | 236 | 9.2 | 9.5 | 9 |  | 0 | 6 |
| even12 | `E12 q40` | **32.3** (0.3) | 2910 | 170 | 11.1 | 10.1 | 9 |  | 0 | 6 |
| even24 | `G24 t2` | **59.7** (0.7) | 10609 | 832 | 5.6 | 12.7 | 18 |  | 0 | 8 |
| even24 | `Y24` | **57.5** (1.1) | 7177 | 436 | 8.0 | 13.1 | 18 |  | 0 | none; 6 if 100 tiles longer |
| even24 | `S24 o8 n2` | **55.6** (0.4) | 7719 | 580 | 7.2 | 13.3 | 18 |  | 0 | none; 6 if 1000 tiles longer |
| even48 | `G48 t2` | **104.5** (2.2) | 21577 | 1756 | 4.8 | 16.6 | 40 |  | 0 | 8 |
| even48 | `Y48` | **85.5** (1.0) | 14653 | 904 | 5.8 | 20.8 | 38 |  | 0 | 6 |
| even48 | `S48 o8 n2` | **74.8** (1.5) | 13053 | 986 | 5.7 | 23.6 | 38 |  | 0 | none; 6 if 1000 tiles longer |
| blocks12s1 | `b12s1 c2` | **34.9** (1.1) | 3440 | 222 | 10.2 | 9.8 | 9 | 1.85 | 0 | none |
| blocks12s1 | `b12s1 c2 s2` | **31.4** (0.4) | 3440 | 222 | 9.1 | 11.3 | 9 | 1.85 | 0 | none |
| blocks12s2 | `b12s2 c2` | **34.5** (0.4) | 3544 | 240 | 9.7 | 9.9 | 9 | 1.86 | 0 | none |
| blocks24s1 | `b24s1 c2` | **58.4** (0.3) | 8371 | 544 | 7.0 | 12.9 | 18 | 1.86 | 0 | none |
| blocks24s1 | `b24s1 c3 w9` | **57.3** (0.5) | 8032 | 496 | 7.1 | 13.4 | 18 | 1.88 | 0 | 10 |
| blocks24s1 | `b24s1 c2 s2` | **48.6** (0.7) | 8371 | 544 | 5.8 | 16.4 | 18 | 1.86 | 0 | none |
| blocks24s2 | `b24s2 c3 w9` | **60.1** (0.3) | 7925 | 488 | 7.6 | 12.6 | 18 | 1.78 | 0 | 10 |
| blocks24s2 | `b24s2 c2` | **56.6** (1.3) | 8607 | 550 | 6.6 | 13.4 | 18 | 1.9 | 0 | none |
| blocks48s1 | `b48s1 c4` | **98.9** (2.5) | 16424 | 1068 | 6.0 | 17.5 | 38 | 1.97 | 0 | 4 |
| blocks48s1 | `b48s1 c4 w9` | **95.3** (2.8) | 18319 | 1138 | 5.2 | 18.2 | 38 | 2.02 | 0 | 9 |
| blocks48s1 | `b48s1 c2` | **91.5** (0.5) | 19054 | 1262 | 4.8 | 19.3 | 38 | 1.91 | 0 | none |
| blocks48s1 | `b48s1 c2 s2` | **63.5** (1.1) | 19054 | 1262 | 3.3 | 29.5 | 38 | 1.91 | 0 | none |
| blocks48s2 | `b48s2 c4 w9` | **94.9** (1.6) | 18667 | 1142 | 5.1 | 18.4 | 38 | 1.93 | 0 | 11 |
| blocks48s2 | `b48s2 c2` | **89.5** (0.7) | 19730 | 1278 | 4.5 | 19.9 | 38 | 2.02 | 0 | none |
| rough12s1 | `R12s1 c2` | **31.9** (2.0) | 3659 | 196 | 8.7 | 10.4 | 9 |  | 0 | none |
| rough12s2 | `R12s2 c2` | **35.0** (0.4) | 4039 | 228 | 8.7 | 9.7 | 9 |  | 0 | none |
| rough24s1 | `R24s1 c3 w2` | **51.0** (1.4) | 8565 | 482 | 6.0 | 15.4 | 18 |  | 0 | 13 |
| rough24s2 | `R24s2 c3 w2` | **47.6** (1.4) | 9300 | 480 | 5.1 | 16.5 | 18 |  | 0 | 5 |
| rough48s1 | `R48s1 c5 w3 a2` | **64.2** (5.9) | 17870 | 930 | 3.6 | 25.1 | 32 |  | 0 | 4 |
| rough48s2 | `R48s2 c4 w3 a1` | **58.5** (4.2) | 18377 | 932 | 3.2 | 27.5 | 32 |  | 0 | 7 |

Names: `c2`, `c3` that many courses; `w9` every inner side road has a free track down and one up (`w2`, `w3`: that many a course). `Y`: dead-end bays across a free side road. `G`: a course for every row, one
station a side road and a free track beside it. `E`: two stations side by side on each side road, `q40` drawn 40 tiles together. `S`: two courses however many rows, the stations one after another
beside a free side road, and joints that also lead straight over. `s2`, `s1`: one stop a station, entered from the middle highway only, left either way. `b48s1 c4`: trains pass through other stations where they must.

## 2. The rules that came out

1. **Build all four turns at every joint.** With near turns only, joints are smaller and faster, but every trip goes round bricks and the trains lock up.
2. **Leave room for one waiting train between joints: 60 tiles from side road to side road.** At 50 a third of the trips are lost. More than 60 adds nothing.
3. **A side road above the highway and one below it: 4 to 8 tiles apart, or 60 and more.** In line they lose a tenth, 12 to 26 apart as much or more.
4. **The two stations on one side road are of one kind** (both load, or both unload), and so are side roads that meet a highway less than 26 tiles apart. Trains cannot
   go directly between them, and with one kind they never need to.
5. **Two courses if you can.** All stations then touch the middle highway, no train changes highway, nothing can lock.
6. **With more courses, open the inner side roads and give trains a place to wait on them.** One open side road for a whole course is a bottleneck.
7. **Raised track is not worth it.**

## 3. The parts

### Joints

Pairs: routes that can run at once, of all pairs. Trains a minute: `t_joint.py`, 40 trains always going round, two copies of 5 minutes. First every way out equally likely, so most trains
want the side road; then going on along the highway four times as likely as any other way (two ways in are then busy instead of three or four, so compare down the column, not across; the second column varies more).

<!--joints-->
| Joint | Highway, tiles | Track | Signals inside | Pairs at once | Both highway tracks at once | Trains a minute | most going on along the highway |
|---|---|---|---|---|---|---|---|
| T, every turn | 26 | 133 | 2 | 3 of 15 | yes | 26.2 (1.1) | 35.2 (1.4) |
| T, near turns | 26 | 91 | 0 | 3 of 6 | yes | 37.0 (1.7) | 32.0 (0.6) |
| T, far turns | 26 | 95 | 2 | 1 of 6 | yes | 29.6 (2.5) | 33.8 (0.6) |
| T, in near, out far | 26 | 95 | 1 | 2 of 6 | yes | 28.9 (0.7) | 30.4 (0.0) |
| T, far turns under the near track | 82 | 306 | 4 | 5 of 15 | yes | 25.3 (1.0) | 30.4 (0.6) |
| in line, every turn | 26 | 214 | 10 | 8 of 45 | **no** | 30.1 (1.6) | 18.2 (0.6) |
| in line, every turn and over | 26 | 236 | 0 | 0 of 66 | **no** | 22.3 (1.0) | 22.6 (0.6) |
| in line, near turns | 26 | 129 | 0 | 9 of 15 | yes | 43.7 (1.6) | 30.3 (7.2) |
| in line, near and over | 26 | 159 | 2 | 9 of 28 | yes | 28.1 (1.0) | 39.1 (1.0) |
| in line, over only | 26 | 82 | 2 | 1 of 6 | yes | 32.4 (0.0) | 32.4 (0.0) |
| 4 apart, every turn | 30 | 222 | 14 | 15 of 45 | yes | 35.3 (2.1) | 27.5 (1.6) |
| 8 apart, every turn | 34 | 230 | 12 | 15 of 45 | yes | 35.7 (2.7) | 26.8 (7.4) |
| 12 apart, every turn | 38 | 238 | 9 | 8 of 45 | **no** | 27.7 (2.7) | 16.9 (3.5) |
| 16 apart, every turn | 42 | 246 | 6 | 12 of 45 | yes | 30.6 (2.5) | 26.4 (5.4) |
| 24 apart, every turn | 50 | 262 | 6 | 12 of 45 | yes | 29.9 (0.1) | 20.6 (0.3) |
| 22 apart, every turn and over | 48 | 258 | 6 | 12 of 45 | yes | 31.1 (1.0) | 22.4 (2.8) |

- In line, the far turns leave no room for the signals that part the two highway tracks, so trains going opposite ways block each other. 4 or 8 tiles of offset give that back.
- "Over" (straight across from one side road to the other) ties all four corners together and costs more than it brings.

**How far apart?** In a whole network (`E24`, 18 trains), trips a minute:

| Side road above and below, tiles apart | 0 | 4 | 8 | 12 | 20 | 26 |
|---|---|---|---|---|---|---|
| Trips a minute | 43.9 | 49.3 | 48.3 | 42.3 | 44.4 | 40.9 |

**Which turns?** Even scene of 24, one kind a side road, side roads in line, 18 trains:

| Turns | Trips a minute | Trains that fill a circle | Standing still at the end |
|---|---|---|---|
| all four | 39.0 | none | 0 |
| all four, courses shifted by 4 | 46.6 | none | 0 |
| all four, and straight over | 34.8 | none | 0 |
| all four, only near turns on the outer highways (shifted by 4) | 47.9 | none | 0 |
| near turns and straight over | 46.7, until it locks | 2 | **6** |
| near turns, three free side roads for passing | 12.8 | 6 | 2 |

Leaving out the far turns on the two outer highways only is harmless and saves 6 % of the track.

### Stations

| On the side road | even12, 9 trains | even24, 18 trains |
|---|---|---|
| one station | 28.8 | 53.9 |
| two side by side (twin) | 33.2 | 49.9 |
| one, and a free track beside it | 33.5 | 59.9 |
| two dead-end bays across it | 34.3 | 55.6 |

- **Signals.** A station is a block of its own with a rail signal at each end facing in. Between it and the highway, and through the whole joint, there are only chain signals. So a train on the one-track part always
  has its way out, and never meets another head on.
- **Two stops of one name**, one for each way in, stand where a train is just clear of the end it came by. A train leaves by either end.
- **Short cuts.** The game charges 2000 tiles for each foreign stop on a way, so trains pass through a station only where there is no other way. On 48 blocks in four courses (`b48s1 c4`) that did as well as free tracks, for a
  tenth less track. But four trains could then block each other; it was not seen.
- **Free track for short cuts helps only if trains can wait on it.** `b48s1` in four courses, 32 trains:

| Way through the inner courses | Trips a minute |
|---|---|
| one free track in one side road a course, no waiting | 43 |
| in two side roads | 66 |
| in two, where a train may wait, whichever way it goes | 39 |
| in two, one track down and one up, both to wait on | 77 |
| in all, one track to wait on | 90 |
| in all, one down and one up | 91 (98 with 38 trains) |

  Without a place to wait, a train holds up its highway until the whole way to the next one is clear.
- Longer platforms gave 5 more on even24 and 5 fewer on 24 blocks. Not understood; not used.

### Highways

24 stations as twins in two courses, only the spacing changed (`P24`), 18 trains:

| Side road every ... tiles | 50 | 60 | 80 | 100 | 130 | 160 | 200 |
|---|---|---|---|---|---|---|---|
| Trips a minute | 39.9 | 64.5 | 65.3 | 64.1 | 61.6 | 59.9 | 57.9 |
| Per 1000 tiles of track | 8.4 | 12.8 | 11.6 | 10.3 | 8.6 | 7.5 | 6.3 |

- Courses shifted by half a brick instead of by 4: the same (64.1 at 100, 59.6 at 160).
- Signals: the first one 24 tiles after a joint, so that a waiting train is clear of it, then one every 12. At 160 tiles that is worth 1.6 trips over one signal only; on even24 (gaps of 70) 2 to 4.
- Extra joints are dear where they leave less than 24 tiles: three side roads for passing took even24 from 39.0 to 23.9.

## 4. Lock-ups

A train may stand only behind a rail signal: on a highway or in a station. `rings.py` draws an arrow from each such place to the next one on every shortest way, and on every way up to 100 and 1000 tiles longer. If the
arrows make no circle, no number of trains can lock. This rests on a station taking a booking only after the last train has left. The game does that by itself for each *stop* (`../../guard`), not for two stops of one name. So for stations with two stops (twins, stations on the
road itself, all through stations) the "none" needs a circuit that shares the booking. With one stop it needs nothing: dead-end bays, and the walls marked `s2`. Those keep the second stop under a name no train is sent
to, because a stop on the way costs 2000 tiles and so keeps other trains out of the station; without it (`s1`) 12 trains could fill a circle on ways 100 tiles longer.

- **Two courses: no circle.** Trips use one highway in one direction, then their station. Nothing waits for something behind it.
- **One open side road between any two neighbouring highways: no circle**, since a circle must come back by another one. 59 a minute on one set of 24 blocks, 48 on the other; 39 on even48.
- **More open side roads: circles, but large ones**, 8 to 13 trains in most of the final walls, all in one ring and all wanting to go on round it. Two open side roads close together with one free track used both
  ways can lock with two trains, head on; so one track down and one up, or 200 tiles between them.
- The state search (`states.py`, 6 stations) agrees: no locked state with one kind a side road (up to 5 trains, 20 million states) nor with bays (4 trains); 2888 when a twin holds both kinds (4 trains; there a
  station may be booked while its last train is still leaving).
- **In the game** two kinds of wall locked: near turns only, and an even wall with joints too close together, `E24 r1 q40` (4 trains fill a circle; 9 of 18 stood after 25 minutes). No wall without a circle ever did.
- A circle does not mean that it happens: walls with circles of 4 to 13 trains ran 25 to 40 minutes without locking. That is evidence, not proof.

<!--long-->
| Long runs | Trains | Minutes | Longest trip, s | Stood still for good |
|---|---|---|---|---|
| `G24 t2` (even24) | 18 | 40 | 34 | 0 |
| `G24 t2` (even24) | 22 | 40 | 20 | 0 |
| `G48 t2` (even48) | 40 | 40 | 58 | 0 |
| `b48s1 c4 w9` (blocks48s1) | 38 | 40 | 52 | 0 |
| `b24s1 c3 w9` (blocks24s1) | 20 | 40 | 38 | 0 |
| `Y12` (even12) | 9 | 40 | 24 | 0 |
| `Y24` (even24) | 18 | 40 | 46 | 0 |
| `E12 q40` (even12) | 9 | 40 | 184 | 0 |
| `Y48` (even48) | 38 | 40 | 82 | 0 |
| `b48s1 c4` (blocks48s1) | 38 | 40 | 58 | 0 |
| `R48s2 c4 w3 a1` (rough48s2) | 32 | 25 | 413 | 0 |
| `E24 r1 q40` (even24) | 18 | 25 | 600 | **9** |
| `e24 near+over` (even24) | 14 | 30 | 45 | **4** |
| `e24 near+over` (even24) | 14 | 30 | 34 | **4** |
| `e24 near+over` (even24) | 18 | 30 | 84 | **8** |
| `D24 o4` (even24) | 18 | 30 | 49 | 0 |
| `b24s1 c2 s1` (blocks24s1) | 18 | 30 | 54 | 0 |

## 5. Raised track

`lifted.py`: the near highway track goes over the far turns. 82 tiles of highway instead of 26, two ramps, two supports, 306 tiles of track instead of 133. More routes run at once (5 of 15 pairs instead of 3), and
it is worth nothing in a network:

<!--raised-->
| Network | Trains | Flat | Lifted | Track, flat and lifted |
|---|---|---|---|---|
| `b24s1 c2` | 18 | 58.2 | 56.6 | 8371, 8888 |
| `P24 p200 o100` | 18 | 57.1 | 56.2 | 9503, 10250 |
| `b48s1 c2` | 38 | 88.5 | 85.9 | 19270, 20649 |

The one track of the side road is the limit at a joint, not the crossing, and trains stood at signals for only 4 % of their way to begin with. Not built: a side road that passes over a highway without touching it. No
trip in the best walls needs one.

## 6. Growth, blocks, rough ground

- **Blocks** (`yard.py`): pairs of one kind with a side road between, 10 tiles wide. The pairs are sorted into courses by height, then moved about until trips are short and joints well apart. Ground: 1.8 to 2.0 times the blocks.
- **Even**: at 48 the middle highways fill up, so more highways carry more: 75 with three, 86 with four, 104 with seven.
- **Rough** (`field.py`): straight highways on rows without lakes, side roads where the sites need them, a dead end where none fits between two lakes. The sites bring joints closer than rule 2 allows, so trains stand 17 to 21 % of their way
  at 24 and over 40 % at 48. No plan without a circle was found for 24 or 48.
- **Beyond 48** (one run each): 96 blocks in six courses, 133 a minute with 66 trains and 141 with 76, on 39 296 tiles; 96 even sites with a course a row, 155 with 66 trains and 166 with 76, on 44 295. No train stood still. Circles were
  not looked for.

## Limits

- One kind of train: 21 tiles, double-headed. A longer one needs longer gaps, or rule 2 breaks.
- How far round the game sends a train in heavy traffic was not traced; "none" in table 1 holds for ways up to 1000 tiles longer than the shortest.
- The last runs (`b24s1 c2 s2`) used a copy of the toolkit's last commit, as its folder was in the middle of a merge. The game and the bench were the same.
- Plans come from annealing (four starts), not proved best. Another plan of the same blocks moves the result by a few trips.
- `stuck` means "has stood for 3 minutes at the end". On crowded networks that can be a long wait, not a lock-up.

## The bench: faults and changes (own copy only)

- **A station counts as free once its train is 45 tiles away**, even if the train still stands in it. No train here can wait that far from its stop: 24 tiles at most in the even and blocks walls (30 in `E12 q40`), 42 in the
  rough ones. Before this was known, single stations on long side roads took the whole road (up to 150 tiles); now they are 64 long. Remeasured for that reason: all rough rows, and the table of turns.
- **`stuck` counted trains only just sent off.** The fix from `../tree` is in `bench.py`, for all 30-minute runs, the rough rows and the table of turns. The 8-minute rows of the other walls are older. All had 0, which the
  fix cannot change.
- **`game.build` refused sound signals** because of their order. Handled here from the start: a refused signal is asked for again when the rest stand. Surfaces are also 6000 wide, not 3000, for the walls in two courses.
- The bench acts once per sample, so a run sampled every 2 s shows fewer trips than one sampled every second. Table 1 is all sampled every second; the 40-minute runs are not (`every` in `long.jsonl`).
- `bench.py` also counts where trains are held (`holds`). `kit.py`: rail signals inside a module, one-way modules.

## Scripts

Start: `. ./env.sh; python3.12 -m fk sim start --kickoff --folder ./gamefolder`.

| Script | Gives |
|---|---|
| `final.py`, `t_long.py 30 --each NAME:TRAINS:11`, `table.py` | table 1 (`final.json`, `results.json`, `long.jsonl`) |
| `lab.py NAME ...` | any design tried, by name (runs in `lab.jsonl`); `designs.py` and `t3.py` list the names |
| `near.py`, `t_joint.py` | joints: pairs by offset, trains a minute (`joints.json`) |
| `rings.py NAME`, `states.py` | lock-ups, without the game |
| `ways.py` | tiles from station to station |
| `logs/`, `plans/` | what the runs printed; the plans of block and rough walls, found once and kept |
| `fill.py` | puts the measured tables into this file |
| `draw_walls.py`, `draw_parts.py`, `shot.js` | the pictures |
| `wall.py`, `evens.py`, `yard.py`, `field.py`, `lifted.py` | the layout; even scenes; blocks; rough scenes; the raised joint |
