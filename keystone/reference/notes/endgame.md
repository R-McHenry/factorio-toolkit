# The end game: its research, and the factory it asks for

Counts are from the game's own tree (`lab/endgame.py`, which holds the lists of what is chosen). Hours and factory sizes are **estimates**.

## The bill
| | levels with packs | units | lab-seconds |
|---|---|---|---|
| the shortest way to the edge (86 technologies) | 57 | 21,805 | 1.13M |
| + what the ship leans on: railgun speed 2; damage 4, firing speed 4 and explosives 4; uranium rounds | 75 | 29,205 | 1.52M |
| + what the factory needs: nuclear power, robots, requester chests, beacons, modules to level 3 (productivity) and 2 (speed), assemblers 3, lab speed 6, biolabs, mining 2 | 107 | **39,560** | **1.95M** |

Packs of each kind, whole bill: red 39,560, green 39,130, blue 33,625, space 23,200, yellow 16,950, agricultural 14,300, military 12,020, purple 11,775, electromagnetic 11,500,
metallurgic 9,000, cryogenic 8,500. **Biolabs take half a pack for a unit**, and 24,475 units come after they can be known, so about 12,000 sets less than that have to be made.

## How big
| packs of each kind a minute | research, plain labs | with biolabs for the last part | Nauvis ore for five packs, plain machines | labs |
|---|---|---|---|---|
| 30 | 22 h | 15 h | 53 iron, 40 copper /s | 30, then 30 biolabs |
| **60** | 11 h | **7.6 h** | 105 iron, 79 copper /s | 60, then 60 |
| 90 | 7.3 h | 5.1 h | 158 iron, 119 copper /s | 90, then 90 |
| 120 | 5.5 h | 3.8 h | 211 iron, 158 copper /s | 120, then 120 |

**Chosen: 60 of each a minute, about 7.6 hours of research.** Why:
- *The planets set the pace, not the labs.* One after another and with M6 to M8 side by side, landing, building and starting the four takes 9 to 12 hours (Spine: 2 to 3 hours each). Research
  at 60 fits inside that; at 30 it is the longest thing in the game. Beyond 60 the labs would wait for planets.
- *From 60 to 90 saves 2.5 hours and costs half as much again of everything on five worlds.* Aquilo is the hard one: Spine's works made 5 cryogenic packs a minute, so 60 is already twelve
  of them. What our own layers cost to put up (20 minutes for red and green, 50 for oil and blue) says one more doubling of the home factory is an hour or more.
- *Foundries, electromagnetic plants and productivity halve the ore.* With them 60 a minute is about 55 iron and 40 copper ore a second, two full red belts of each. That is what M9 is for.

## What it means, world by world, at 60
| world | packs a minute | besides | power |
|---|---|---|---|
| Nauvis | red, green, blue, purple, yellow 60; military 30; space 60 from orbit | rocket parts 0.6/s, a launch every 80 s from four silos: 10 iron and 18 copper ore/s with the better machines | 300 MW: the lake's reactors, eight in all |
| Vulcanus | metallurgic 60 | tungsten plate 0.1/s for the ship, foundries, carbide | 60 MW, its own acid steam |
| Fulgora | electromagnetic 60 | superconductor 0.4/s, plants | 100 MW, lightning and accumulators |
| Gleba | agricultural 60 | carbon fibre 0.35/s, biter-egg work for biolabs and modules | 40 MW |
| Aquilo | cryogenic 60 | quantum processors 0.25/s, fusion cells, lithium 0.6/s | 100 MW, a fusion plant of its own |

**Ore.** Home at full flow: about 65 iron and 58 copper a second. The far iron (2.0M) lasts 8 hours of that, the far copper (3.1M) 15; the next iron field (460,-224, 5.2M) comes in during M9.

**Launches: 400 or so**, ten hours at one every 90 seconds.

## What this sets for the middle
Low density structures and processing units 0.6 a second each; rocket fuel 0.6; the science ribs are drawn for 60 from the start, though the first run at 30 on plain machines; ore belts from
the far fields are red and two to a metal.
