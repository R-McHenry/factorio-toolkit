# The tree with waiting zones

**The answer.** For rail the suspicion holds: twelve stations carry 34 trips a minute on 1167 tiles, two and a half to three times as much per tile as the brick wall next door, and per tile
the tree is still ahead at 48 stations (9 to 10 trips per 1000 tiles against 5 to 6). For traffic it holds only while the network is small: as many trips as the wall at 12 stations, a tenth fewer at 24. It cannot lock up, for a reason that can be checked on the finished track, if three conditions are kept (question 4).
Beyond that size everything passes one middle. With two tracks there the tree tops out near 70 trips a minute, with four near 80, however many stations hang on it. At 48 stations
the brick wall carries more, for about twice the track.

`trees.png` shows an even, a rough and a blocks network; `large.png` two with 48 stations; `parts.png` the building blocks.

<!--table-->
| Scene | Tree | Trips a minute (sd) | Tiles of track | Signals | Trips per 1000 tiles | Seconds a trip | Trains | Spare | 30 min: standing still, best number / too many trains |
|---|---|---|---|---|---|---|---|---|---|
| even6 | one track, no zone (`h6`) | 23.7 (1.0) | 452 | 60 | 52.5 | 5.0 | 4 |  | 0 of 4 / 0 of 5 |
| even12 | two clusters on one track, a zone between (`h12`) | 34.1 (0.9) | 1167 | 106 | 29.2 | 8.5 | 8 |  | 0 of 8 / 0 of 11 |
| even12 | the same on two tracks, branches 6 apart (`h12 off`) | 37.1 (1.1) | 1686 | 116 | 22.0 | 7.6 | 8 |  | 0 of 8 / 0 of 11 |
| even24 | an H of four clusters on one track (`h24`) | 47.8 (0.7) | 2984 | 282 | 16.0 | 14.6 | 16 |  | 0 of 16 / 0 of 22 |
| even24 | a spine with six clusters (`line24`) | 52.9 (1.8) | 3531 | 324 | 15.0 | 14.6 | 18 |  | 0 of 18 / 0 of 22 |
| even24 | the H on two tracks, branches 6 apart (`h24 off`) | 51.3 (1.1) | 4059 | 272 | 12.6 | 14.1 | 18 |  | 0 of 18 / 0 of 22 |
| even48 | an H of eight clusters, two tracks in the middle (`h48`) | 66.8 (1.8) | 6878 | 590 | 9.7 | 26.7 | 36 |  | 0 of 36 / 0 of 46 |
| even48 | the same, four tracks in the bar (`h48 fat, two lane changes`) | 76.0 (0.5) | 7704 | 624 | 9.9 | 23.0 | 36 |  | 0 of 36 / 0 of 46 |
| even48 | the same, four tracks in bar and legs (`h48 wide`) | 79.8 (0.9) | 8959 | 694 | 8.9 | 21.5 | 36 |  | 0 of 36 / 0 of 46 |
| even96 | four of `h24` on an H with four tracks (`h96`) | 81.2 (2.2) | 16126 | 1274 | 5.0 | 42.3 | 64 |  | 0 of 64 / 0 of 90 |
| rough12s1 | planned | 36.6 (1.2) | 1933 | 126 | 18.9 | 8.7 | 9 |  | 0 of 9 / 0 of 11 |
| rough12s2 | planned | 35.3 (0.3) | 2091 | 139 | 16.9 | 9.3 | 9 |  | 0 of 9 / 0 of 11 |
| rough24s1 | planned | 53.9 (0.3) | 4366 | 292 | 12.3 | 14.4 | 18 |  | 0 of 18 / 0 of 22 |
| rough24s2 | planned | 50.3 (0.2) | 4968 | 306 | 10.1 | 15.5 | 18 |  | 0 of 18 / 0 of 22 |
| rough48s1 | planned, four tracks upright | 60.7 (0.4) | 10870 | 603 | 5.6 | 29.3 | 36 |  | 0 of 36 / 0 of 46 |
| rough48s2 | planned, four tracks upright | 61.8 (2.7) | 10012 | 598 | 6.2 | 28.9 | 36 |  | 0 of 36 / 0 of 46 |
| blocks12s1 | planned | 36.4 (1.0) | 1883 | 130 | 19.3 | 8.7 | 9 | 1.57 | 0 of 9 / 0 of 11 |
| blocks12s2 | planned | 34.6 (0.2) | 2147 | 141 | 16.1 | 9.7 | 9 | 1.53 | 0 of 9 / 0 of 11 |
| blocks24s1 | planned | 53.0 (0.3) | 4420 | 307 | 12.0 | 14.8 | 18 | 1.44 | 0 of 18 / 0 of 22 |
| blocks24s2 | planned | 53.0 (0.9) | 4338 | 316 | 12.2 | 14.7 | 18 | 1.45 | 0 of 18 / 0 of 22 |
| blocks48s1 | planned, four tracks upright | 69.9 (2.9) | 9437 | 634 | 7.4 | 25.6 | 36 | 1.44 | 0 of 36 / 0 of 46 |
| blocks48s2 | planned, four tracks upright | 71.2 (2.4) | 9276 | 598 | 7.7 | 26.1 | 40 | 1.41 | 0 of 40 / 0 of 46 |
<!--end-->

Measured in the game with `bench.py`, traffic seeds 11 to 13, 8 minutes after 2 of warm-up. Designs and numbers of trains were chosen on seeds 1 and 2 (some on 1 to 3).
`spare`: ground taken over that of the blocks alone. Last column: trains that stood on the road for 3 minutes or more at the end of one run of 30 minutes
(`results/long.json`; the bench looked only every 2 seconds there, so its trips are not to be compared with the table).

## How to build one

1. **Group stations in clusters of about six on one track**, a branch place every 26 tiles, a bay on each side. No waiting inside.
2. **Put one waiting zone between clusters**: two tracks, one for each direction. Cut it into blocks a little longer than a train (24 to 28 tiles).
3. **From 12 to 48 stations the trunk between clusters has two tracks**, with room to wait between any two places where something branches off (50 tiles from branch to branch).
4. **On a trunk of two tracks, put opposite branches 4 to 8 tiles apart, not in line**, and let both load the same kind of thing. Then the signals can part the
   two directions, and 15 pairs of ways can run at once instead of 8. An A straight opposite a B makes the whole place one block: 0 pairs.
5. **From about 48 stations the middle has four tracks**, and a T whose right turns have a track to themselves.
6. A station takes a booking only while its bay is empty. The game's train limit of 1 does that by itself.
7. The signal at the mouth of a bay stands at most 60 tiles from the stop, even if the branch is longer.

## The questions

### 1. Where should trains be able to wait?

Twelve stations, 8 trains, seeds 1 to 3 (`q1.py`; the first rows on the first version of the signals, all alike):

| Trunk | Tiles | Trips a minute | Trains held at a signal |
|---|---|---|---|
| one track, no zone | 1197 | 19.2 | 54% |
| **one track, one zone in the middle** | 1315 | **35.0** | 9% |
| one track, places 78 tiles apart, a zone in every gap (out of reach of the even sites) | 1608 | 32.6 | 5% |
| two tracks, no waiting allowed | 1802 | 17.5 | 58% |
| two tracks, waiting allowed in the middle | 1802 | 31.6 | 17% |
| two tracks, places 52 apart, waiting in every gap | 1906 | 32.5 | 8% |
| the same, waiting in the middle only | 1906 | 27.0 | 27% |

- One zone in the middle does nearly everything: 118 tiles more track for 16 more trips a minute. A second track without permission to wait brings nothing.
- Without any zone single trains starve: they wait for a whole free way while others keep slipping in (up to 5 minutes, traffic goes on).
- **Length:** a zone for one train is enough on small trees, but only if its blocks are short. The same zone of 106 tiles as one block: 32.4 trips; as four blocks: 34.9. With 24 stations
  and all zones uncut: 33.6 against 49.3 (`q1b.py`). A train may enter a block only when the last one has left it whole.

### 2. The trunk

- One track driven one way passes about 17 to 20 trains a minute, not 60: at full speed a train books the next 190 tiles, its braking way. In an even tree a quarter of all trips cross the middle
  each way, so two tracks there end near 70 trips a minute. This is worked out from the braking way and agrees with where the networks stop gaining.
- What widening costs, for each extra trip a minute: from none to one zone, 7 tiles (12 stations). From two to four tracks in the middle, 35 tiles for 48 blocks (54.7 to 70.2 trips
  for 440 to 550 tiles), about 90 for the even 48 (66.8 to 76.0 for 830).
- At 24 stations four tracks bring nothing (53.1 against 53.4 trips) and cost 1200 tiles.
- **Wider still hardly pays:** four tracks in the legs of the big H as well (`h48 wide`) give 4 more trips a minute for 1255 tiles. With two tracks and set-off branches in every cluster on top (11077 tiles) nothing more comes. What is full then is the T in the
  middle itself, where the two left turns cross.

### 3. The shape

Even scene of 24, 18 trains, seeds 1 to 3: a long spine with six short branches 52.8 trips a minute on 3531 tiles; a star of four 50.3 on 3517; a balanced H 47.8 to 48.8 on 2946 to 2984;
the same H with two tracks all through and opposite branches set off, 53.3 on 4059. The spine is fastest because most trips go straight on at each junction and only few turn. The H
has the least track. The differences are small; the best middle is wherever half the stations lie on each side.

**A second bay at every site** (`twins.py`, twice the trains) shows what a tree can carry when stations are not the limit: 12 sites 37 trips a minute instead of 35, for 48% more track; 24 sites
48 instead of 49. So these trees are nearly full with one bay a site. With two tracks and set-off branches the 12 reach 42 and the 24 reach 57.

### 4. Lock-ups

**Why it cannot.** A train only ever stands in a bay or in a zone. A zone has one direction and holds a train whole. A train is let out of its zone only when every
block up to the next zone or its own bay is free, and then it holds them all, so it never stops in between. It sets out only for an empty bay. So a waiting train waits for a zone further
along its own way, or for trains that are moving. Follow these waits from train to train: every step goes on through a zone in the zone's direction, never back.
In a tree such a walk never comes back to where it began. So the waits form no circle, and the first train in line can move. It may have to wait its turn: a chain signal keeps no order.

**Three holes, all real:**

1. **A zone shorter than a train.** The tail stays in the junction and blocks the other direction.
2. **A bay booked while a train is still in it.** The game's train limit of 1 does not do that (measured in `guard`).
3. **A long bay.** This one was found in the game: with 36 trains on a rough scene of 48, 28 stood locked for good. Some bays were up to 168 tiles long. A train that wants to leave drove up to the signal at the
   mouth and waited there, so far from its stop that the station counted as free (45 tiles in the bench), and the next train was sent to the full bay. Now a bay ends at most
   60 tiles from its stop, and the rest of the branch is track to pass, not to stand on. The same run then had no train standing, and 65.9 trips a minute instead of 44.9.
   In a real base the game's own limit may spare you this: `guard` saw a stop count its train until it had left the bay. That was on short bays; long ones were not tried.

One-track stretches used both ways and junctions of several zones are not holes. `t_flight.py` goes through every state the trains can reach (no game):

| Network | Trains | States | Locked |
|---|---|---|---|
| one track, 6 stations, no zone | 5 | 0.5 million | 0 |
| three zones meeting at a T, 6 stations | 4 | 7.4 million | 0 |
| two tracks, branches 6 tiles apart, 8 stations | 3 | 0.7 million | 0 |
| four tracks in the middle, trains free to take either, 8 stations | 3 | 15.7 million | 0 |
| all A left, all B right, 8 stations | 4 | 0.9 million | 0 |
| the same, a bay may be booked while a train is still in it (2 and 3) | 4 | 1.6 million | **6400** |
| three zones at a T, zones shorter than a train (1) | 4 | 5.5 million | **682** |

- `autosignal.py` only makes zones and bays that meet the conditions, and `verify` reads them off the finished track again.
- A tree has no second way round. If one train is stopped by hand, everything behind it stops.
- In the game: no train of any network in the table stood still for good in 30 minutes, neither at the best number of trains nor with far too many (last column).

### 5. Growth and rough ground

- **Rough scenes cost the tree nothing.** `siteplan.py` lays one to three level lines and one upright over the field and slides each branch place along its line until it reaches its site, misses the lakes and suits
  its neighbours. It counts the load on every stretch exactly. 24 rough stations carry as much as 24 even ones. 48 rough ones carry 61 trips against 76 to 80: bays are longer and lines run round the lakes' edges.
- It does not bend lines round lakes. With 48 sites and 6 lakes it needs long searches to find two lines that miss them all.
- **Blocks:** `blockplan.py` packs blocks on both sides of the lines, bays along the block edges. Ground 1.4 to 1.6 times that of the blocks.
  Weighing the mean way of a trip three times as much as ground gave the most trips. Asking only for little ground gave 1.35 instead of 1.44, 5% fewer trips and 11% more track.

### 6. Where the tree stops being better

Compared with the table in `../bricks/README.md` as it stood when this was written (same scenes, same bench):

| Scene | Tree: trips, tiles | Wall: trips, tiles |
|---|---|---|
| 12 even | 34 to 37, 1200 to 1700 | 32 to 35, 2900 to 3800 |
| 24 even | 48 to 53, 3000 to 4100 | 56 to 60, 7200 to 10600 |
| 48 even | 67 to 80, 6900 to 9000 | 75 to 105, 13100 to 21600 |
| 24 blocks | 53, 4300 to 4400, ground 1.45 | 57 to 60, 7900 to 8600, ground 1.8 to 1.9 |
| 48 blocks | 70 to 71, 9300 to 9400, ground 1.4 | 90 to 95, 18300 to 19700, ground 1.9 to 2.0 |
| 24 rough | 50 to 54, 4400 to 5000 | 50 to 51, 8400 to 9300 |

- **In trips: between 24 and 48 stations, at about 55 to 70 trips a minute.** From there on a wall carries more. On rough ground the tree holds out longer, probably because its few lines miss lakes more easily (not looked into).
- **In track: not up to 48.** The wall takes about twice the track in every scene, and more ground.
- 96 stations carry 81 trips on 16126 tiles: twice the track of 48 and hardly more trips, because the middle is no wider. A tree that is to grow on needs a middle that grows with it: each doubling of the trips doubles the tracks there
  and asks for a larger junction, which we do not have. That is the point to close rings.

## The small calculation

`load.py` works out, for each block, how long all trips together hold it, from the ways and the measured speeds (`t_speed.py`). It finds the right piece: the one block of two branches in line, the T in the middle at 48. Trunk and Ts are
full at 1.0 to 1.25 of the time by this count (48 and 96 stations; the 24s stop gaining at 0.8 to 0.95, the 12s at 0.65 to 0.9, for want of trains and stations). A branch place that is one block goes on
to 1.3 to 1.6. So it ranks designs but does not predict trips (`predict.py`: up to 28% off). It was used
to choose what to try, never for a number here.

## Tried and dropped

- Two tracks inside a cluster with branches in line: 32.9 trips on 1640 tiles against 34.9 on 1147. With branches set off by 6 tiles it does pay: 36.7 on 1686.
- The split from two tracks to one inside the first branch place: 34.4 on 1274, no gain over a plain split.
- Four tracks in the middle driven west, east, west, east, so that the two left turns no longer cross: the calculation promised 30% more, the game gave 76.8 against 77.2 at 48 stations and nothing at 48 blocks. The places where trains change track fill up instead.
- Three lines with a four-way crossing for 48 rough sites: 54 and 53 trips. Two lines and four tracks upright do better.
- A pure one-line plan for 24 blocks: 46.5 trips on 4251 tiles, two lines 50.1 on 4545.
- Outer branches on one track: with 12 blocks it costs 2 to 3 trips, with 24 nothing (200 to 300 tiles saved), with 48 2 trips (800 tiles saved for the last four places of each arm).

## Changes to the bench (for the other side)

- `game.build` refused some signals that stand well in the finished network. While only one signal of a two-way pair stands, the game takes the track for one-way and refuses others further on. My copy asks again
  after the rest is placed. Counts and traffic are as before.
- **A station counts as free once its train is 45 tiles away. A train can be that far away and still stand in a long bay.** Any network whose trains wait to leave more than 45 tiles
  from their stop can lock up in the bench for this reason alone. The rule is as before; my bays are now short enough.
- `stuck` counted a train that had long waited in its bay for a free station and had just been sent off when the run ended (1 of 46 once, with too many trains). My copy starts the count when the train is sent off.
  A train that starves at a busy junction still counts, so stuck is not always a lock-up.
- `model.Graph` finds all ways from a stop in one search (faster, same result).

## Limits

- One kind of train (21 tiles, nuclear fuel), one train a station. Busy stations are hardly busier than others here, because a station is booked from the moment a train sets out for it.
- No raised track. A flyover for one left turn in the middle T is the next thing to try.
- The router was used only for the star. Lines run level and upright; no diagonal track.
- The even networks are hand-drawn shapes with the stations matched to the bays by program; rough and blocks come out of their scenes by themselves.
- The machine was shared and busy; the game's ticks do not depend on that.

## Scripts

`. ./env.sh`, then `python3.12 -m fk sim start --kickoff --folder ./gamefolder` (and `sim stop` after). `queue.sh LOG command` waits for the game to be free.

| Script | What it does |
|---|---|
| `autosignal.py` | rails and stops in, zones and signals out; `verify` |
| `parts.py`, `tree.py` | branch places, splits, four-track parts; clusters, matching of stations to bays |
| `evens.py` | the even networks by name |
| `siteplan.py`, `site.cpp`, `roughplans.py` | the planner for given sites; plans in `results/roughplans.json` |
| `blockplan.py`, `pack.cpp`, `makeplans.py` | the planner for blocks; plans in `results/plans.json` |
| `designs.py`, `final.py`, `table.py` | the networks of the table; scans, final and long runs; the table |
| `even12b.py` with `q1.py`, `q1b.py` | question 1 |
| `q3.py`, `twins.py`, `pickb.py` | shapes and widths; two bays a site; block plans tried in the game |
| `t_taps.py` | which ways through a branch place run at once (no game) |
| `t_flight.py` | every state of small trees (no game) |
| `load.py`, `predict.py`, `t_speed.py` | the small calculation |
| `agree.py` | blocks and signals in the game against the compiled track |
| `pic.py`, `pic_parts.py` | the pictures |
