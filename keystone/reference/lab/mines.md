# Mines and ground against nests

Four benches from one save (the play from the kit at hour 16.9, evolution 0.57: twelve nests with big worms had settled at 0,205, thirty cells south of home's line). `mine_bench.plan`, `lua/sow.lua`, `make_mines.py`.

| What was done | Turrets lost | Mines used | The nests |
|---|---|---|---|
| nothing | 390 an hour | - | grew |
| a strike by turret stands, in the play itself | some 200 in twenty minutes, 12 left in store | - | thinned |
| mines beside the nests in reach (lent) | 330 an hour | 1,500 an hour | the near ones gone, big worms too, in two minutes; nine out of reach stayed |
| the same, and eight rows sown across the south | 340 an hour | 2,700 an hour | idlers of the nine nests ate the field, waves walked round its open west end |
| the same, **two ports further out**, mines again, then one mine to 4 x 4 cells | **50 an hour, all but a few at the wells** | **193 in all** | none left in eight minutes, two or three robots lost |
| the whole of it from the base's own store, wells, east and north too | **none from hour 17.6 to 18.7** | 1,000 an hour, at the edges | see below |

- No spawner stood in smoke in any of the three plays. Turrets die where a nest has settled within some 45 cells, and nowhere else: two plays at evolution 0.8 whose neighbours live further off lost none in six hours.
- So ground is what counts, and mines are how it is taken and kept. A field with a living nest just behind it only feeds the nest's idlers: step out, clear, then sow.
- At the edges in the wells', the east's and the north's reach nests 6 to 30 cells outside still ate a thousand mines and a hundred robots an hour. Five more outposts (`MORE`) are in the plan for that; not yet seen at work.
- The works: a plant, two benches: 600 mines in ten minutes measured. A mine is a quarter of a steel, half an explosive.
- Mines on a grid of four leave no room for a port: outposts first, then the sowing.
- What a wave does to rows of mines, stone and fire is measured on the branch `claude/combat` (`combat/README.md`): eight rows hold 800 attackers at evolution 0.7 for 6 raw units a tile of front.

## What the replay from the kit made of it (`.game/full2`, by its plan alone)

| | Turrets lost to hour 17.1 | Mines an hour, hour 16 on | Builders lost an hour |
|---|---|---|---|
| strikes by turret stands (the plan before) | 799 | - | some 50 |
| mines sown as far as the robots reach | 147, none after hour 14.4 | 800, by hour 26 3,600 | 100, by hour 26 200 |
| **the field ends 20 cells short of their reach, and an hourly look lays mines beside what has settled in the strip** | **116, none after hour 13.5** | **60 while nothing is new** | **none while nothing is new** |

- Sown to the limit, the next nest sits 8 to 18 cells past the last mine, where no builder gets at it. With a free strip inside the reach it sits down in the strip and costs four mines at the next look.
- Mines laid beside a nest are taken up when the nest is gone, unless they lie in the field: left out there they are laid anew for ever.
- A Lua file run without arguments has no `ARGS`: the first hourly look failed for two hours, and only the unchanged count told.

## Gleba (`pent_bench.plan`, from the play `full` at hour 68.4; goods lent)

| Guard | Three staged waves: small, small, medium |
|---|---|
| eight gun turrets (the plan before) | all gone in the first; the wave lost nobody |
| those and mines, one to 9 cells or one to 4 | gone in the first; strafers shoot over the field, stompers walk through; the mines do kill most of the wave |
| 12 rocket turrets | both small waves without a loss, the medium one through |
| 20 to 30 rocket turrets and mines, one to 9 | both small ones without a loss; the medium one costs from nothing to all the labs, by luck |

- Nobody sent such waves by himself: with 30 rocket turrets, the ring and an hourly look all stood seven and a half hours on, from the save after which the play lost everything.
- Nine nests stood within 80 cells, nearly all outside the spores. Clearing them *before* the turrets stood woke one at 37 cells, and in five minutes there was no base.

## How early (26 December)
- `land-mine` hangs on red and green packs and a hundred military ones: 845 red, 690 green, 100 military over the whole way down to it. No blue pack. It wants steel, coal, sulfur and water: 1 steel and 2 explosives for four mines.
- The kit has a hundred construction robots. So mines can follow the first oil (hour 3 of the play from the kit); in it they came after hour 12 because their study stood behind `logistic-system`.
- What is dear is the roboport, 45 steel, 45 gears and 45 red circuits: a hundred and more mines' worth of work each.

## How fast land is taken (`land_bench.plan`, `land2_bench.plan`, `lua/landpush.lua`), from hour 14.47 of the play from the kit
Land held there: 255 thousand cells, 2.9 times the 88 thousand built on (cells of 8 x 8 with a building of ours, mines, poles and ports left out).

| first order given (ports whenever one lay in store, fields before strikes) | land held, best | nests and worms killed | builders | mines unused at hour 17.2 |
|---|---|---|---|---|
| nothing lent | 310 thousand cells, 3.5 times | 40 | 301, to none at the lowest | 2,000 |
| ports lent | 351, 4.0 times | 42 | 301, to 2 | 2,000 |

- It stood still after an hour: fields ate the mines, ports were opened beside nests nobody could strike, and the builders died one by one renewing mines in their shadow. With 150 builders free and mines in store one look cleared 7 to 18 for 20 to 70 mines.
- So: strike all in reach at once, call off mines beside what is not struck, step out only when nothing in reach lives (second order, running).

Second order (strike first), 1.75 hours on: 53 thousand cells more with nothing lent, 84 with ports lent, 93 and 96 killed, some 330 builders lost: **three and a half builders a kill**, no standstill.

### Before anybody has settled (`land3_bench.plan`, hour 4.26; ports, poles, mines and their study lent, forty builders of the base's own)
Nests and worms on all ground made by then, in the play from the kit: hour 4.26 none, 5.1: 14, 6.3: 27, 8.1: 67, 9.6: 94, 12.2: 195. Evolution 0.12 to 0.49.
In the first half hour 134 thousand cells more (57 to 191) by 48 ports, no builder, port or mine lost: some 270 thousand an hour against 30 to 48 at hour 14.5.
To hour 6.76: 398 thousand cells (16 times what the base of that hour is built on, 4.5 times what it is built on at hour 14.5), by 128 ports and 2,300 mines; 34 nests and worms killed, 10 builders and 65 mines lost, **0.3 builders a kill** against 3.5. Then the bench's reactor stood full of burnt cells and all went dark: nothing after that hour counts.
**The first two benches by their second order**, to hour 18.7: best 314 thousand cells (3.6 times) with nothing lent, 356 (4.0 times) with ports lent; 115 and 154 killed. The first then stood three hours behind two nests its mines did not touch (its order waited for the whole edge), the second at 20 to 45 builders.
(The benches first printed 1.0 to 1.3 times: the count of what is built on had taken trees and cliffs for buildings.)

**Again with the reactor kept, to hour 10.5** (`land3_bench.plan`): 455 thousand cells at hour 8.26, 5.2 times what the play had built on by hour 14.5, on 144 ports and 2,500 mines. By then 32 of the forty builders were gone (44 killed: 0.7 a kill; none are made there), and nothing was mended after. Two hours and a quarter on, with three builders, it still held 430; one port, 116 mines and no turret lost in all. What is lost is lost at the edge: 41 nests and worms within a hundred cells at the end, 36 of them where a mine could have been laid.

What the play itself had for it, nothing lent:

| hour | builders | steel an hour | red circuits an hour | ports made an hour | nests and worms |
|---|---|---|---|---|---|
| 4.26 | 40 | 1,200 | 1,330 | 8 | none |
| 5.09 | 54 | 1,620 | 1,330 | 9 | 14 |
| 6.28 | 504 | 3,600 | 870 | 9 | 27 |
| 8.06 | 729 | 10,600 | 2,280 | 8 | 67 |

- At hour 6.28 military packs are studied, 304 walls and 76 grenades lie in store, coal, sulfur and steel flow. Two studies are missing for mines, explosives and land-mine: 200 red and green packs and 100 military.
- Builders are no question from then on. Ports are: 48 an hour took the land above, 8 or 9 are made. 48 ports take 2,160 red circuits an hour.
- Next: from hour 6.28 with nothing lent, the two studies first, the mine works, and red circuits for ports before anything else.

### Arms or a grid (`land4_bench.plan`, as `land3_bench.plan`; `lua/landpush3.lua gain=60 look=4`)
| hour | grid: land, thousand cells | new ports | arms: land | new ports |
|---|---|---|---|---|
| 4.76 | 191 | 48 | 221 | 37 |
| 6.01 | 326 | 104 | 393 | 77 |

- **4,400 cells a port in arms, 2,800 in a grid**, and more land an hour. 9 builders and 92 mines lost to hour 6, no port, no turret.
- An arm reaches ground nobody has seen: with the rule of the grid (45 cells ahead seen) it opened hardly any site. In a play it wants a radar at its head; the bench's order sees nests in the dark, a player does not.
