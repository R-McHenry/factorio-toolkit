# The layers

> The whole run is in `SKETCH.md`. These cards hold what was measured of each stage.

F counts up from the kit, B counts back from the win. One layer's needs are its neighbour's goal.
**Measured** means a play showed it, *worked out* means arithmetic on the game's data, and open means nobody knows yet.

## F1. The opening: the kit alone
| | |
|---|---|
| **Gives** | **90 iron and 30 copper plates a minute; 6 electric drills, 4 assemblers in stock and benches for more; 50 building robots; reach over the near iron, copper and coal; the kit's reactor** |
| **Needs, once** | the kit: 34 of 93 medium poles, 8 of 10 requester chests, 10 burner drills, 3 assemblers, 200 stone |
| **Needs, running** | coal, dug by two of its own drills; a fuel cell now and then |
| **Needs, known** | nothing. It learns automation (at 9:30) and electric mining drills (at 13:40) |
| **Shown by** | `opening.plan` from `start`, exit 0, last line at 15:40 of game time, about 40 s of real time |
| **Still standing in** | nothing |

## F2. The shelves: near fields smelt where they lie
| | |
|---|---|
| **Gives** | **187 iron and 94 copper plates a minute, steady, on two belts at the head of the bus (100,96 and 106,94)**; benches for inserters and belts; reach as far as the head |
| **Needs, once** | 17 electric drills, 15 stone furnaces, 36 inserters, 419 belts, 34 medium poles, 3 roboports (the kit's last) |
| **Needs, running** | coal **90 a minute dug, about 20 burnt**; **1.6 MW** |
| **Needs, known** | electric mining drills |
| **Shown by** | `shelf.plan` from F1's save: all of it at 35:30. Rates on the bench `drain-f2`, 11 minutes with drains at both ends, for the first drawing. **Redrawn from modules: the same 187 and 94, 7 minutes steady, standing at 34:40** |
| **Still standing in** | nothing in the layer; the drains were the bench's only |

The slow part is the trunks: 330 belts take 12 minutes from one bench. Kit poles left after F2: about 25, and none can be made before steel.

## F3. The mall on the bus head
| | |
|---|---|
| **Gives** | **stock held at its limits: 515 belts, 52 undergrounds, 33 splitters, 188 inserters, 21 assemblers, 21 drills, furnaces, pipes, wooden poles, 6 labs** |
| **Needs, once** | *24 assemblers, 81 inserters, 232 belts, 24 medium poles* |
| **Needs, running** | *F2's plates, stone and wood by robot* |
| **Shown by** | `lab/chain.sh`: the three plans in one chain from the kit, each exit 0; the mall's own end condition met at 1:05:50 |
| **Still standing in** | nothing |

## F4a. Second shelves
| | |
|---|---|
| **Gives** | **375 iron and 206 copper plates a minute at the head of the bus** |
| **Needs, once** | 16 electric drills, 16 furnaces, 34 inserters, about 120 belts, all from F3's mall; 11 wooden poles |
| **Needs, running** | *coal 42 a minute of the 90 dug*; **2.8 MW** |
| **Shown by** | `lab/chain.sh` from the kit, saved at 1:06:10; rates on the bench `drain-f4a`, 7 minutes steady |
| **Still standing in** | nothing |

## F4. Red and green science and twelve labs
| | |
|---|---|
| **Gives** | **30 red and 30 green a minute into 12 labs, for as long as something is queued; steel researched at 1:25:00** |
| **Needs, running** | **225 iron and 75 copper plates a minute; 3 to 4 MW** |
| **Leaves** | **150 iron and 130 copper plates a minute once the mall is full; no stone at all** |
| **Shown by** | `lab/chain.sh` from the kit, five layers, each exit 0 |

## F5. Steel, brick and stone
| | |
|---|---|
| **Gives** | **30 steel and 30 brick a minute into the mall, stone for the robots; in stock 90 medium poles, 6 big ones, 40 steel furnaces, 42 pipes to ground, better assemblers; a refinery's parts are still to come** |
| **Needs, once** | 10 furnaces, 3 drills, about 300 belts; two requester chests out of F1's yard |
| **Needs, running** | **150 iron a minute** |
| **Costs its neighbour** | **green science falls to 14 to 28 a minute while the mall fills**: there is not iron for all three |
| **Shown by** | `steel.plan` from F4's save, exit 0, saved at 1:51:20 |
| **Still standing in** | nothing |

## F6. Oil, red circuits, the first blue science
| | |
|---|---|
| **Gives** | **29 blue packs a minute on the base** ; red circuits 45 a minute; **roboports** (2 made by 3:03:40, 6 in stock when the base ran on to 4:00) |
| **Needs, running** | iron and copper of the near fields, once the mall is full |
| **Shown by** | `blue.plan` from F5's save, exit 0: `f6a` saved at 2:42:10, `f6` at 3:03:40 with construction robotics known |
| **Still standing in** | nothing |

## M1. The far iron (one skip-ahead trial from F6's save)
| | |
|---|---|
| **Gives** | **26 ore a second and about as many plates at its peak**, for some five minutes, until the belts filled; no layer takes the plates yet |
| **Needs, once** | 1,477 belts, 63 electric drills, 48 steel furnaces, 96 inserters, 51 medium poles, 4 roboports |
| **Time to build** | **57 minutes** with F6's 40 robots, all busy; goods never short |
| **Shown by** | `m1.plan` from F6's save, saved as `m1b` at 4:00:50 and `m1` at 4:15:50 |

## L1. Science at full work
| | |
|---|---|
| **What it is** | 18 more labs beside the twelve, M1's iron onto the old bus, a third copper shelf. `make_l1.py`, `l1_iron.fk`, `l1_labs.fk` |
| **Gives** | red and green 30 a minute, about 30 units of research a minute (before: 12 and 6). **Blue 30 only while the stock of red circuits lasts**: see R1 |
| **Time to build** | **6 minutes** from M1's save |
| **Shown by** | `l1.plan`, saved as `l1b` at 4:22 |

## R1. A robot works, and home's oil put right
| | |
|---|---|
| **What it is** | SwarmWorks at 110,-52 as benched (`out/swarm_works.fkp`), its lines (`r1.fk`), roboports at 95,0, 142,-19 and 167,-47; a hand puts each new robot straight into the last. `make_r1.py` |
| **Gives** | 6 to 8 robots a minute: 78 in all at 4:55, 116 at 5:00, 160 at 5:07, where the hand is taken out; the chest then fills with a hundred more and the works rests |
| **Home's oil** | three wells give 20 crude a second. Basic refining made that into plastic for 12 red circuits a minute where 30 blue packs take 45; the packs came out of stock. R1's one advanced refinery takes all of it, cracks what the robots leave, and sends the gas back into F6's pipe. F6's three basic refineries come out. **With the works at rest: plastic 34 to 102 a minute, red circuits 12 to 45**, on the same wells. While robots are made it stays at 34 |
| **Shown by** | `r1.plan` from L1's save: everything stood by about 4:49, saved as `r1` at 4:59 |

## M0. The reactor's other half
**Played from M2's save: built 50 seconds after the paste.** The oil works' water line hops under the new turbines: `out/m0_hop.fkp`, after three old joints are taken out.

## M2. The raid on the far copper's nests
| | |
|---|---|
| **Why it comes first** | with M3 running on M1's base and the nests standing, **biters destroyed 1,856 pieces within 15 minutes**, the near copper field first |
| **What stands there** | three clusters by the far copper (480,-44; 500,-195; 477,-255: 8 nests, 9 small worms) and one by the far coal that shows once the ground is seen (410,-235). They appear only when their ground is generated |
| **How** | the kit's spider creeps up behind stands of twelve gun turrets (`make_raid.py`), each built by its own ten robots and taken down again |
| **Shown by** | **`m2.plan` from M1's save, from ghosts and on the base's own goods: works, turrets and rounds, two levels of gun damage and speed, then the raid. Saved at 5:35:10, 1 h 20 after M1.** One cluster was left in part. A rehearsal on free turrets cleared all four in 40 minutes |
| **Needs, once** | 56 turrets and 800 magazines aboard the spider, with 24 robots |
| **What does not last** | two hours later nests stood in new places round the far copper |

## M3. The far copper and coal
| | |
|---|---|
| **Gives** | **1,834 copper plates a minute (30.6 a second)** on M1's real base, put down whole and free, with the nests taken away by hand |
| **Needs, once** | 1,815 belts, 80 drills, 48 steel furnaces, 96 inserters, 8 roboports, 12 big poles |
| **Shown by** | **`m3.plan` from M2's save, from ghosts: the ports in 9 minutes, all of it in 2 h 2 min with 40 robots; 1,861 plates a minute for as long as the belts had room** |
| **What went wrong after** | biters: 68 drills and 161 belts lost by 8:03, 26 minutes after it stood |

## M4. Rocket parts on plain machines, and a silo
| | |
|---|---|
| **Gives** | **18 structures and 17 to 19 processing units a minute, rocket fuel to match**, all at once, with the robot works beside them, on M1's real base with M3, put down whole and free; a finished rocket in the silo on the drawing before. Worked out: a rocket every 170 seconds |
| **Draws** | 27 MW for the whole base while it runs |
| **Stood in for it** | the nests gone (M2), 60 MW more (M0, M5), its research |
| **Not known** | how long the base takes to build it, and who makes the silo: concrete and the silo itself have no maker |

## The gap
In outline: `notes/middle.md`, twelve stages between F6 and the ship, all estimates. The late factory is sized in `notes/endgame.md`: 60 packs of each kind a minute, 0.6 rocket parts a second.
In iron ore a second: F6 stands on 6, the late factory wants 65.

## B4. Aquilo's flight and works (open)
Needs *9,000 metallurgic, 8,500 electromagnetic, 12,000 agricultural and 5,500 cryogenic packs* brought to Nauvis's labs or made on the spot.
Spine measured 35, 15, 30 and 5 a minute from its four works. At those rates: *4.3 h, 9.4 h, 6.7 h and 18 h*. **Cryogenic and electromagnetic
packs are the slow ones**, so our works on Fulgora and Aquilo must be several times Spine's.

## B3. Science for the way there
| | |
|---|---|
| **Gives** | the 86 technologies *and 12 of damage research: 1.13M + 0.21M lab-seconds* |
| **Needs, running** | *30 of each pack a minute: 53 iron ore and 40 copper ore a second at full flow, no modules* |
| **Still standing in** | S3 |

## B2. What builds, loads and launches the far ship (open)
Needs *a silo, about 2,000 floor and the ship's bill; for the hold, 10,000 rockets' worth of explosives and plates, magazines, railgun rounds, ice, ore*.

## B1. The far ship: Nauvis to the edge
| | |
|---|---|
| **Gives** | the win |
| **Needs, once** | *about 1,900 floor, 18 gun turrets, 7 railguns, 12 cargo bays, a reactor, and more rocket launchers than the reference ship's four* |
| **Needs, known** | the 86, and damage research: *4, 4 and explosives 6 if our hull is good enough* |
| **Drawn to** | `notes/ship.md`: twelve launchers instead of four, short feeds, ore for oxidizer alone |
| **Shown by** | reference flights with Spine's Albatross. Our own ship is Ram: `notes/ship.md` |
| **Still standing in** | S1 the hold, S2 the ship, S3 the research |

Flights of the reference ship, same hull each time:

| flight | research beyond the 86 | rounds | how it went |
|---|---|---|---|
| path | none | plain | **lost** at 25 % of Fulgora-Aquilo |
| mid | damage 4, speed 4, explosives 3 | plain | **lost** at 79 % of Fulgora-Aquilo, 21 big asteroids round it, 7,400 rockets aboard |
| spine | damage 6, speed 6, explosives 8 | plain | Aquilo unhurt; stalled at 7 % to 25 % of the last leg for want of ore, stopped by me |
| a | damage 4, speed 4, explosives 6 | piercing | Aquilo unhurt; **lost** at 18 % of the last leg with 5,660 rockets aboard and 12 turrets empty |
| b | damage 6, speed 6, explosives 8 | piercing | **lost** at 76 % of the last leg; bow gone from 71 %, 2,770 rockets and 1,844 magazines aboard, 150 small asteroids round it |

What our ship must do better: more launchers, and a short way from the hold to each. In every loss there were thousands of rounds left in the hold.
What b spent on each tenth of the last leg: 450 to 900 rockets, 200 to 350 magazines, 25 to 60 railgun rounds, 180 iron ore, rising outward. **So the whole last leg wants
about 9,000 rockets, 3,500 piercing magazines, 500 railgun rounds and 1,900 ore at that research, and about twice the fire at the bow.**
Spine's own flight of this hull did reach the edge, with 356 rockets left and other loads; ours at the same research did not. One arrival is not a margin.
With piercing rounds brought from home, the ammunition stops eating the oxidizer's ore, and the tanks stay full all the way.
