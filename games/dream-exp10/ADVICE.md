# exp10, dreamt: plan advice

2026-12-09. This dreams exp10's plan, played to its measure: 50 flying robot frames. It uses
Factorio 2.1.26's tech tree, exp10's kit and its patches. The stages come from `game/stages.py`
(22:03) and the ramp from `plan/SIZING.md`.

- Model: `exp10.template`, with `variants.py` for the variants.
- Numbers: `results.txt` (`python games/dream-exp10/variants.py --seeds 20`).
- Dream time is with every defect off. p10/p50/p90 are at realism 1 over 20 seeds.

**Read the times as a ranking, not a forecast.** The profile is unfitted. Two of its numbers
are guesses: the free poles, and the share of poles the tick-0 grid saves. The dream's base
reaches logistic science at 0:56, where exp10's plays reached it at 0:28, so the dream is
harsher than the game early on. The walls it finds are the same ones exp10 hit: poles,
inserters, robot-fed coal, and the mall.

## What the research costs

The path to `robotics` on the 2.1.26 tree:

- 1,450 red, 1,315 green and 250 blue packs;
- 32,825 lab-seconds, which is 27 minutes on 20 labs;
- about 13,000 iron and 5,000 copper, which matches SIZING's 13,300.

The 50 frames themselves need about 1,100 iron. The race is science-pack throughput, and
before that, whatever lets the base grow.

## The ladder

Each row keeps the changes above it.

| variant | dream | p50 | p90 | logistic sci | EED1 | chem sci | robotics |
|---|---|---|---|---|---|---|---|
| base (exp10 as planned, 16 free poles) | never | never | never | 0:56 | - | - | - |
| 40 free poles | 1:40:00 | 2:02:40 | 2:28:30 | 0:41:40 | 0:50:20 | 1:11:10 | 1:31:00 |
| + research steel, logistic, EED1 first | 1:37:00 | 2:00:20 | 2:28:40 | 0:37:50 | 0:46:30 | 1:07:20 | 1:27:40 |
| + first iron column before the red block | 1:32:00 | 1:59:50 | 2:18:30 | 0:33:30 | 0:42:10 | 1:03:00 | 1:22:50 |
| + retire the burner cells when the columns run | 1:31:10 | 2:00:50 | 2:18:40 | 0:33:30 | 0:42:10 | 1:02:50 | 1:22:10 |
| + circuits x3 (2 circuit, 3 cable makers) | 1:30:20 | 2:00:50 | 2:18:30 | 0:38:00 | 0:46:40 | 1:05:40 | 1:21:40 |

One change at a time, from the top row:

| change | dream | p50 | note |
|---|---|---|---|
| 30 labs (from 20) | 1:27:30 | 1:58:50 | the best single change after the ladder |
| 11 labs | 1:40:40 | 2:12:00 | 10 minutes lost |
| 1.5x red and green makers, 30 labs | 1:29:40 | 2:00:40 | more packs cost more build |
| blue makers x2 | 1:35:20 | 2:05:30 | the build competes with everything else |
| assembler cap 12 (from 6) | 1:37:20 | 2:01:40 | assemblers sit in stock, not in pieces |
| 16 or 30 free poles | never | never | the pole wall |
| 60 free poles | 1:30:20 | 1:57:50 | no better than 40 |
| coal belted to the burner cells at 0:03:30 | never | 1:37:50 | 17 of 20 seeds stall |
| robot coal to the first iron column | never | never | it needs 4 requesters, and none are left |

## The advice

1. **Poles are a cliff, and exp10 is standing on it.**
   - Medium poles need `electric-energy-distribution-1`: 120 units × 30 s, red and green.
   - Small poles need wood, and the kit has none.
   - So everything before EED1 runs on the kit's 93 poles, and 77 of them go into the tick-0
     grid.
   - In the dream, 16 or 30 free poles never finish and 40 do. That matches exp10's mall
     having "0 medium poles free".
   - Do: count how many of the 77 tick-0 poles are needed before 0:30. Free about 25 of them
     for the first column, the red block and the mall, and build the rest of the backbone
     after EED1. EED1 is worth its 3,600 lab-seconds early.
2. **Research steel → logistic science → EED1 straight after automation and the electric
   drill.** Move logistics and fast-inserter after EED1. This saves 3 minutes (1:40 → 1:37).
3. **Paste the first electric iron column before the red block.**
   - From 0:10 to the first column, the base makes about 86 iron a minute: the burner cells
     plus the kit ore.
   - The column costs about 570 iron; 106 of its belts are its coal trunk.
   - Everything early is paid in iron. Iron first saves 5 minutes (1:37 → 1:32), and logistic
     science comes 4 minutes sooner.
4. **Coal: don't belt it to the burner cells early. Retire the cells once the columns run.**
   - Belting coal to both burner cells at 0:03:30 takes about 160 of the kit's 200 belts
     before anything makes belts. 17 of 20 seeds stall.
   - Robot coal is fine while it is small. It saturates the 50 logistic robots as it grows,
     which is exp10's "coalcu" play from 0:33.
   - A robot carries one item; at about 115 tiles that is roughly 80 seconds a trip.
   - Taking the cells up once the columns run saves a minute here and frees the fleet.
5. **There are 10 requester chests for the whole run.**
   - In Space Age, `requester-chest` comes with `logistic-system`, which needs space science.
   - Every bus piece must be belt-fed. Robot-fed columns fail; the dream refuses them for want
     of chests.
   - Take the boot cells up as soon as the bus stands, to get their chests back.
6. **Labs: 20 is about right, and 30 is a little better.** 30 labs save 3 more minutes
   (1:30 → 1:27:30). 11 labs cost 10 minutes. After EED1 the research is lab-bound: 32,100
   lab-seconds on the oil and blue path, 27 minutes on 20 labs.
7. **Circuits are not the wall the dream sees once the bus stands.** Tripling the circuit cell
   gains under a minute. What binds before 0:45 is iron and poles; after 1:05 it is lab time
   and blue.
8. **Blue: don't add makers; give the frames their own engine makers.** Blue runs at 6–7 a
   minute with 8 makers, because the 4 engine makers also feed the frames. Doubling the blue
   makers is 5 minutes worse, because their build competes with everything else.
9. **The boot's recipe swaps are where realism costs most.**
   - Each swap of the three boot assemblers to a new recipe in place carries about 5 minutes
     of expected delay (a 40% chance an inserter holds the old ingredient). There are three.
   - Clear inputs on a swap, or give the boot separate cells.
10. **SIZING's 1:24 for 50 frames is a few minutes optimistic.** The dream's best is 1:27:30 at
    realism 0, and about 2:00 at p50 with today's unfitted constants. The 30-minute gap to the
    realized times is the knob's estimate of routing and deadlock costs. It shrinks as the
    profile is fitted on exp10's own plays.

## How far to trust it

- **Exact:** recipe rates and research costs (the recipes are 2.0.77's catalog; techs are
  2.1.26's).
- **Estimated:** belts, inserters, chests and poles per piece. Robot trips use straight-line
  distance with one item per trip; robots go maker → user directly.
- **Guessed for exp10:**
  - poles at a third of a bare build (the tick-0 grid runs through the head, bus and columns);
  - one requester or provider per four machines;
  - 16 free poles.
- **Not modelled:** roboport coverage, robot charging, the circuit network, undergrounds and
  splitters, and belt lanes.
- **Next, to calibrate:**
  - replay exp10's mall-under play and fit the craft constants on its readings (logistic
    science at 0:28 and EED1 at 0:33 in the game, against 0:41 and 0:50 here);
  - read the true pole count of the tick-0 grid.
