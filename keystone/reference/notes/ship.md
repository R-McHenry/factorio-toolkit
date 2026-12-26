# The far ship

Written again on 24 December: built round railguns, from flights of a bare test rig (`lua/rig.lua`, `lab/rig.py`: endless rounds, power and fuel, so the demand shows by itself).

## Why railguns
A round does 10,000. Through a huge asteroid's armour that leaves 6,300 against its 5,000 health, and it goes on into what stands behind. One shot kills anything big or huge; a rocket needs eleven
for a big one with no research. A turret fires every 170 ticks, turns 36 degrees either way, reaches 40, and takes **about 10 MJ a shot** (measured: 18,153 MJ for 1,789 rounds, idling included).

## What the last leg takes (Aquilo to the edge, 100,000 km), rig flights
| rig | research beyond the 86 | speed | arrived | lost | railgun rounds | rockets | magazines |
|---|---|---|---|---|---|---|---|
| 40 wide, 8 + 4 railguns, 6 launchers, 14 guns | none | 18 to 22 | yes, 88 min | 10 of 12 railguns, a quarter of the floor | 1,264 | 9,380 | 9,332 piercing |
| 60 wide, 16 + 8, 12 launchers, 26 guns | none | 24 | yes, 70 min | 9 railguns, a tenth of the floor | 1,806 | 12,433 | 13,274 piercing |
| **the same** | **railgun speed 4 and damage 2, damage 4, firing speed 4, explosives 4** | 24 | **yes, 72 min** | **nothing** | 1,789 | 13,492 | 8,968 piercing |
| at full thrust, 14 railguns | none | 190 | no | half its guns in two minutes | | | |

So width with guns to match is worth more than a small target, and some research is the difference between arriving and arriving whole. Now flying: launchers on medium ones only; no
launchers but uranium rounds; and a faster one.

## Ram, our ship (`ship/ram.py`), the whole way from Nauvis by Fulgora and Aquilo
Every gun is fed from the hold by belts that end and stand full. Power (40 MW) and fuel are still stand-ins.

| flight | guns: railguns, guns, launchers | research | speed on the last leg | how it went |
|---|---|---|---|---|
| ram1 | 28, 20, 10 | billed | 40 | whole to 30 % of the last leg; **lost** at about 75 %. One hand loaded all rockets and fell behind |
| ram1n | 28, 20, 10 | none | 39 | **lost** at about 53 %, launchers running dry from 23 % on |
| ram2b | 28, 30, 20, railguns also at medium asteroids | billed and hand stacks | 28 | **lost** at 33 % with not a scratch before: 1,756 railgun rounds gone, the guns empty |
| ram2 | 28, 30, 20 | billed and hand stacks | 28 | whole to 73 %; **lost** at 83 %: 12 railguns dry with 1,490 of 2,200 rounds shot, the other 700 lying on the belts and in the guns |
| ram3 | the same, 4,000 rounds and 12,000 rockets, 31 bays | billed and hand stacks | 28 | **reached the edge in 86 min**, with 23 railguns, 22 guns and 10 launchers left. Used 1,930 railgun rounds, 2,294 magazines, 10,027 rockets |
| ram3b | ram3 again | the same | 28 | **lost** after 54 %: whole to 43 %, then bays and floor went |
| ram3s | ram3, less fuel (6) | the same | 28 | **lost** after 73 %: 15 launchers dry from 63 %, no rockets used after 6,706 |
| ram3f | ram3, more fuel (12) | the same | 40 | **lost** at 75 % with every gun standing, sudden |

So this ship arrived once in three flights at speed 28: it is not reliable.

What that settled: railguns shoot at big and huge only; three hands for the rockets; spares in the hold, since a platform builds again what it has the parts for.

## Ram again (24 December, second session): `ramlw`, the ship as it stands now
`python3.12 keystone/ship/ram.py --bow --spread --walls` draws it; load and research are LLOAD and LKNOW in `loads.sh`.
20 railguns (12 at the bow), 42 guns, 20 launchers, 31 bays, 592 stone walls, 3,780 floor.

**What killed the older ones**, seen by looking every 20 seconds:
- **The hub.** A big asteroid that gets past the bow meets nothing until the hub (5,000 health). Two took it to 265 and the next ended the flight, with nearly every gun standing. That is the "sudden" loss of ram1, ram3f and others.
- **The bays.** They hang on one another; when one goes, those behind it go too *with what they hold*. Ram3's 7,000 missing rockets were lost that way, not stuck on a belt.
- **The bow guns stood nine rows back**, so their 18 cells reached 9 beyond the bow.
- **Our own railguns.** A shot hits everything of ours in its line (measured, `lua/friendly.lua`): nothing may stand before one. Beside one, level with its front, is safe at the widest angle.

**What cured it:** guns between the bow's railguns; stone wall before the hub, before the bow's guns and along the flanks (an asteroid seems to lose to each thing it breaks what that had in health; nobody measured it alone); and spares that last.

| flights | change | arrived |
|---|---|---|
| g28 | launchers out, uranium guns instead (74), old bow, old research | lost at 87 % |
| g66 | the same, damage 6 and speed 6 | lost at 60 % |
| h66, h66b, h66c, h66d, sp1 | new bow, 86 guns, no launchers | none of 5: 93, 36, 52, 85 and 89 % |
| h66slow | the same at half the fuel | arrived a wreck, 5 railguns left. Slower is not safer |
| p66 | the same, piercing rounds (7,700 used) | lost at 96 %, railgun rounds gone |
| l1, l2 | new bow, launchers back | lost at 44 %; arrived whole |
| w1 to w3 | walls before the hub | 2 of 3; the hub of w1 and w2 was never hit |
| x1 to x3 | walls at the bow too, 12,000 rockets | 1 of 3 (x1 stopped by me at 93 %, a ruin; x2 lost at 90 %); both had run out of floor and railguns to rebuild with |
| **y1 to y3** | spares: 3,500 floor, 14 railguns, 30 launchers, 70 guns, 1,000 walls | **3 of 3**, 99 to 100 % of the floor |
| v1, v2 | the whole voyage from Nauvis | v1 **arrived in 88 min**, hub unhurt; v2 failing at 72 % when I stopped it: its hold had no room for spare splitters and undergrounds, and bigs came in by the flank, which had no wall yet |
| **v3, v4** | the whole voyage, walls along the flanks, a load that fits | **2 of 2**, 86.5 min each: every railgun, gun and bay, the whole floor, hub unhurt |
| **pi1 to pi3** | the last leg alone, piercing rounds in the guns (PLOAD, 9,000 aboard) | **3 of 3** whole; about 3,700 magazines used, 8,000 rockets, 1,700 railgun rounds |
| le1 to le3 | the same on a lean hull (`--lean`: floor only under what stands) | thrusters gone at 20 to 40 %: the open middle lets things through to them. le3 lost, the others stopped by me |
| lf1 to lf3 | lean, with a wall before each engine, 6,000 magazines | 3 of 3, but hurt: 9 to 12 of 20 railguns left. The lighter ship also flew faster (57 minutes at most while its engines lasted) |

Used by v1 over the whole way: 10,077 rockets, 1,842 railgun rounds, 2,199 uranium magazines. About 900 railgun rounds more lie on belts and in guns.
Tried without a gain that showed over the noise: more damage research (rockets 6, bullets 7 and 8); other orders of target. Power: railguns lacked a shot's 10 MJ in under one gun of 20 on average, at 40 MW as at 100.

**A quick test:** `lab/duel.sh TAG 0.7 0.88 SHIP SHIP SHIP` starts at 70 % of the last leg and takes 40 seconds for three ships. Runs differ a lot: compare three of each at least.

**Weight.** A rocket lifts 25 uranium magazines and only 20 uranium-238, so pressing them aboard saves nothing. Railgun rounds: 5 finished, or about 50 as steel, cable and explosives. Rockets: 25 finished, or about 250 as plates and explosives.

## The earlier flights
Four with Spine's Albatross, all lost: `cards.md`. Their lesson holds: thousands of rounds were left each time; launchers were at their ceiling and one ring belt starved the guns.

## Ram whole: `ramx`, with her own engine room (24 December, evening)
`python3.12 keystone/ship/ram.py --bow --spread --walls --engine --pierce; python3.12 keystone/ship/make_ramx.py`; flown by `lab/ramfly.sh BENCH TAG from=nauvis to=fulgora,aquilo,solar-system-edge`.
- Nothing borrowed any more: one reactor, two exchangers, four turbines (23 MW; the worst stretch flown at 23 lost no more than at 40), 11 fuel cells for the way; the engines' fluids by the advanced recipes out of some 130 carbon, 130 ore and 223 calcite; ice melted for both.
- A hand takes nothing out of a cargo bay, only out of the hub's own 32 edge cells. So the ten presses stand on a ring belt that two hands keep at what a combinator lists, as on Spine's Albatross, and their goods come back on a second belt.
- A dead ship cannot start: the hands that feed the reactor need power. Six solar panels wake it over Nauvis. One ice melter without modules fell behind a full load by one water in twenty, and everything went dark; three speed-2 modules.
- **rx5: from Nauvis to the edge**, 12 railguns, 42 guns, 16 launchers, 31 bays, four engines and the whole floor left. Used 1,866 railgun rounds, 4,600 piercing magazines, 10,190 rockets.
- rys1, rys2 (the same load): both arrived, one with 20 railguns, one a wreck (2 railguns, 2,676 of 4,020 floor). In all three flights the 6,000 magazines were gone at the end and most guns empty.
- **rzs1 to rzs3, with RLOAD** (9,000 magazines, 13,000 rockets, 3,100 railgun rounds, 3,500 ice): **3 of 3**, each with all 20 railguns, 42 guns, 31 bays, four engines and the whole floor; launchers 13, 9 and 9 of 20 for want of more spares. The hold's railgun rounds were just gone at the end (some 700 more lie on belts and in guns): the presses should go on the way with what is left of their steel and cable.
- **From her own yard** (24 December, `lab/rambench.py`): floor, hull, load and voyage by `ram.plan` on the base M11 leaves, only Aquilo's and Gleba's goods and the studies lent. Hull 40 minutes after its paste; the presses made 22,000 steel, 35,000 cable and 20,000 explosives into 3,500 railgun rounds, 13,200 rockets and 9,800 magazines in some five hours; **the edge reached 92 minutes after Nauvis with the whole floor, 42 guns, 19 of 20 railguns and 11 of 20 launchers**. In the hold: no railgun round, no spare gun, 280 floor, but 3,500 magazines and half the ice. The load has been shifted since: 2,900 rounds, 7,500 magazines, 2,800 ice, and steel for the presses on the way.
- What nearly kept her at home: a fixed hour at which her raw goods stopped (the presses were not done), a hold so full that no rocket would come up (ten slots must be free), spare railguns asked for from Aquilo while she hung over Nauvis. She leaves by what is aboard, item by item, now.
- On a bench with `lua/peace.lua` no ship fires: the asteroids are of the enemy's force. The first flight was lost that way.

## Ram in the chain (`raid3`, 25 December)
| flight | load | how it went |
|---|---|---|
| ch1, hour 162 to 165 | 2,890 railgun rounds, 12,500 rockets, 7,500 piercing; 20 railguns, eleven of them taken aboard over Aquilo in 28 minutes, **two spare**; bullets 6 and 6, explosives 6 | home to Aquilo with nine railguns: no harm, 1,370 rockets and 620 magazines used. Whole to 0.68 of the last leg, then a railgun lost every few minutes with none to put in its place; engine room hit at 0.95, thrust gone, drifted back, **lost**. 360 rounds and 2,300 rockets were left |
| **ch2**, hour 158.4 to 161.1 | the same from home; ten spare (Aquilo had no more), railgun speed 1 and damage 1 | **reached the edge**: 55 minutes over the last leg, hub unhurt, all 20 railguns and three spares left, 1,416 floor; but 279 railgun rounds, 678 rockets and 2,134 magazines. An hour and more over Aquilo waiting for guns had cost 1,300 rockets: the plan now lets her sail when 34 are made |
| clean, hour 130.0 to 130.5 | 2,911 railgun rounds, 11,200 rockets, 6,344 piercing, 2,500 floor, the first load a play from the kit earned itself; **no railgun aboard**, all 36 lay on Aquilo; railgun speed 1 and damage 1 not studied | past Fulgora whole; on the way to Aquilo 456 floor gone at 0.30, 1,889 at 0.53, all of it at 0.71, then **lost**. ch1 and ch2 had flown this leg with nine railguns. **The cause is not known.** Railguns are made on Aquilo, so no ship may need them to get there, and Albatross flew this leg several times on guns and rocket turrets alone. To compare with her: width, speed (Ram 29 to 44), launchers that bear forward, how fast rockets reach them |

The map these plays run on carries no script of the game's own, so nothing calls the run won there; the ship stands at the edge.
