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

## The earlier flights
Four with Spine's Albatross, all lost: `cards.md`. Their lesson holds: thousands of rounds were left each time; launchers were at their ceiling and one ring belt starved the guns.
