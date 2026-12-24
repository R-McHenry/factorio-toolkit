# Walls against waves

**Keep the stone 14 to 16 tiles in front of the turrets, two rows thick and unbroken, and put flamethrowers in front of the guns.** Biters stop at the stone; the longest spit reaches 16 tiles, the fire 30. Built so (`FireWall`, 68 raw units a tile
of front, belt, pipes and poles included) a wall held 800 attackers at once at every stage from military science on, and 200 of them cost it 14, 34 and 164 raw units at the three stages. The same turrets with the stone at 6 tiles paid 110, 300 and 730.

**Or build no wall at all: bare mines.** Eight rows of them, one every second tile, cost 6 raw units a tile and hold 800 at chemical science; sixteen rows, 12 a tile, hold 800 at the behemoth stage. They need robots to put them back and a minute between waves.

All of it is measured in the game (2.1.28, headless), in 7,300 fights with 2 million biters, three seeds for each number unless it says otherwise. The front is 64 tiles.
The wave comes as the game's own groups do. A wall **holds** when every attacker is dead within 75 seconds and nothing behind the wall has fallen.
Prices are in **raw units**: an ore, a coal or a stone is 1, a fluid is 0, 4 MJ is a coal. **Toll** is what one wave takes: rounds, mines, repair packs, energy, and what has to be put back.

## What to build, by stage

| Stage, and who comes | Wall | Raw a tile | Holds | Toll of 200 |
|---|---|---|---|---|
| Green science: damage 2, speed 2, yellow rounds; evolution 0.2, small biters only | one row of stone, a gun turret every 4 tiles | 22 | 400 | 228 |
| | the same, a gun every 2 tiles | 35 | 800+ | 194 |
| Military science: damage 3, speed 3, flammables 1, red rounds; evolution 0.45, small and medium | bare mines, 8 rows | 6 | 800+ | 38 |
| | `FireWall` | 68 | 800+ | 14 |
| Chemical science: damage 5, speed 5, flammables 3; evolution 0.7, medium and big | bare mines, 8 rows | 6 | 800+ | 62 |
| | `FireWall` | 68 | 800+ | 34 |
| Utility science: damage 6, speed 6, flammables 5; evolution 0.95, big and behemoth | bare mines, 16 rows | 12 | 800+ | 122 |
| | `FireWall` | 68 | 800+ | 164 |
| | `MinedWall`: the same behind 4 rows of mines | 71 | 800+ | 105 |

800 was the largest wave tried. The game puts at most 200 in a group, so 800 is four groups at one moment. `FireWall` and `MinedWall` are library modules (`fk/library/defence.fk`),
8 tiles each, joined end to end, with the oil pipe and the ammunition belt running through them; their figures come from the compiled layouts of `examples/defence/`, with belt, hands,
pipes and poles in the price and the turrets filled by hand. The screens below price only turrets, stone and mines.

![The kept wall: mines, stone, 15 free tiles, turrets, the Keeper behind](kept_wall.svg)

## Distance

Stone in front of a flamethrower every 8 tiles and a gun every 4 behind it, evolution 0.95, toll of a wave (turrets lost), three seeds (`distance.py`):

| Free tiles, stone to turrets | 0 | 2 | 6 | 10 | 12 | **14** | **16** | 18 | 21 | 25 |
|---|---|---|---|---|---|---|---|---|---|---|
| 200, two rows of stone | 1009 | 790 | 758 | 668 | 499 | **88** | **97** | 117 | 148 | 181 |
| 800, two rows of stone | 3691 (8) | 2875 (5) | 2350 (4) | 1644 (1) | 1105 (0) | **169 (0)** | **210 (0)** | 322 (0) | 431 (0) | 493 (0) |
| 800, one row | lost | 3396 (10) | 2979 (5) | 2164 (3) | 1852 (2) | 1483 (2) | 1074 (0) | 1404 (2) | 1105 (1) | 1767 (2) |
| 800, one row, lasers for guns | lost | 2003 (8) | 1894 (8) | 1169 (4) | 909 (3) | 568 (1) | 333 (0) | 664 (2) | 604 (1) | 800 (2) |

- **Two things happen at 14.** The spit no longer reaches the turrets, so nothing falls. And the guns, 3 tiles further back, no longer reach the stone: they fall silent, and rounds were most of the toll. They are a reserve for what breaks through.
- **The second row of stone starts to pay there**, because now the stone is what gets bitten. One row lets some through at 800.
- **Further out than 16 is worse again**: less of the fire falls on what stands at the stone.
- **The stone has to be unbroken.** Pieces with gaps, staggered pieces and single teeth at 15 tiles cost 1,000 to 2,000 for 200 attackers: they walk through and meet the guns.
- **Fewer turrets do at that distance.** A flamethrower every 16 tiles and a gun every 8, behind two rows at 15, are 41 raw a tile and paid 120 for 200 attackers and 227 for 400. With no guns at all two of three seeds held at 400.
- **With guns only, stop at 10 to 14.** A gun reaches 18 tiles: at 16 it cannot help the stone, and those walls fell, two rows of stone and all. This is the green science case.
- **Mines belong in front of the stone**, 0 to 10 tiles from it: four rows there took 200 attackers' toll from 724 to 126 to 295 with the stone at 6. Behind the stone they were wasted (747 to 791).
- **Guns further behind the flamethrowers, or in front of them?** Behind: 10 tiles back they are silent too, and the wall paid 115 even with the stone at 6. In front of the flamethrowers they paid 890 to 1,430.

## Bare mines

Raw units a tile, the mines a wave of 200 used, and the largest wave three seeds held (`mines.py`; a row is 2 tiles deep, each shifted by half):

| Rows, one mine every 2 tiles | Raw a tile | 0.45 | 0.7 | 0.95 |
|---|---|---|---|---|
| 2 | 1.5 | 100 | 50 | none of 20 |
| 4 | 3 | 400 (26) | 200 (42) | 20 |
| 8 | 6 | 800+ (25) | 800+ (41) | 100 |
| 12 | 9 | 800+ (26) | 800+ (41) | 200 (84) |
| 16 | 12 | 800+ (26) | 800+ (38) | 800+ (81) |
| 24 | 18 | 800+ (26) | 800+ (41) | 800+ (74) |

- **What counts is mines a tile of front**, not how they are spread: 4 rows with one on every tile and 8 with one on every second did much the same, and so did wider rows.
- **Robots are safe there.** There is no fire. In ten waves of 200 a minute apart 8 rows lost none of 60 robots at 0.45 and at 0.7, and stood all ten. Send them at once: held back until the wave was dead, the 8 rows at 0.95 fell in the second or fourth wave of 100.
- **Behemoths, 200 a minute:** 24 rows stood ten of ten waves in both sieges, 16 rows nine and eight.
- **Waves on each other's heels break it.** With 5 seconds between them, 8 rows at 0.7 stood eight waves of ten, 16 rows at 0.95 two and three. Fire and stone do not care (below).

## A wall that knows when it is attacked

Fire burns the robots that mend, so they have to know when to come. Three detectors in the same 24 fights, from 5 to 200 attackers (`detect.py`):

| Detector | Noticed | When |
|---|---|---|
| **a tank on the wall's own oil** | 24 of 24 | 0.5 to 2.1 s **before** the first kill, and until the last. It falls even with 20 units a second flowing in |
| a laser turret on its own accumulator and solar panel, in front of the flamethrowers | 12 of 12 | 1.4 s before the first kill to the moment of it |
| the same behind the guns | 5 of 12 | the fire kills before it can see |
| a gun turret's magazines | 5 of 24 | mostly late, never when the stone stands far out |

`Keeper` (`defence.fk`) is built on the tank: three combinators count the ticks since its level last fell. Under 900 ticks a power switch joins the lasers to the grid; over 900 a chest with mines, stone and repair packs joins the Keeper's own logistic
network. In 2.1 a chest can take a circuit condition, and a provider chest whose condition is false is not in the network, so the robots have nothing to fly with. Six waves of 200, a minute apart, on `examples/defence/kept_wall.fk`, 25 robots, two seeds (`keeper.py`):

| | Robots lost of 25 | Mines missing at the end |
|---|---|---|
| evolution 0.95, with the clock | **3, 10** | 1, 3 |
| the same, clock off | 25, 25 | 88, 95 |
| evolution 0.7, with the clock | **3, 2** | 0, 0 |
| the same, clock off | 22, 25 | 57, 54 |

- **Charging is what limits it.** Without robot speed research (the table has what a player has by then), 39 of 50 robots were still in the air a minute after a wave, waiting for one roboport's four chargers, and the next wave caught them.
- **Switching the lasers cost nothing in the fight** in two seeds of three waves: they were on in time. It saves 24 kW a laser in peace.

## What surprised us

The figures from here to "Later turrets" are from walls with the stone 2 or 6 tiles out, before the distances were tried.


- **Stone does little when it stands close.** Spitters come in every wave from evolution 0.25 on. They shoot over the stone at the guns, and the stone often loses nothing. With guns every 4 tiles, one, two or
  three rows, broken, staggered or as single teeth, all held 200 and lost 3 or 4 guns; with no stone at all it was 6. One more row costs as much as a gun every 5 tiles. Six tiles out rather than two moved a wall at evolution 0.95 from holding 400 to holding 800; see Distance for the rest of that story.
- **The order of the turrets matters more than their number.** Flamethrowers in front lost nothing to 200 behemoth-stage attackers; the same turrets with the guns in front lost 5. A flamethrower turret has 1,400 hit points, a gun 400.
- **Lasers alone are poor value.** A double row of them, one every 2 tiles (189 a tile), held 566 at evolution 0.7 where flamethrowers and guns at 52 held 800. Behind flamethrowers they pay in running cost: no rounds, a toll of 26 to 52 where guns there make it 230 to 390 (200 attackers at 0.7).
- **Oil is nearly free.** 200 attackers burn about 130 units of crude. A gun wall's toll is mostly rounds: about 450 raw units for 200 attackers at evolution 0.45, 1,400 to 1,600 at 0.7.
- **Mines are the cheapest killer there is**: 1.5 raw units each, and 50 to 66 of them stopped most of a wave of 200 at every stage.
- **Our own fire kills our robots.** All 21 robots lost in the four fights we looked into died in the flames our turrets had left, most within 5 seconds after the last biter. None died to an enemy. See below.
- **Corners are no weak point** when flamethrowers stand on both sides of them. A closed square of 64 tiles, its corners empty but for stone, lost at most one turret more at a corner than on a side.
- **Gaps of 2, 6 and 12 tiles**, in the stone or through the turrets too, changed next to nothing. The fire reaches 30 tiles, so a belt or a train may pass.
- **Open ends are the weak point.** Attacked from the side and behind, the same wall fell to a wave of 200 at military and chemical science, and of 100 at utility science. Close the ring, or end the wall in water or a cliff.

## Wave after wave

Ten waves, the next 45 or 5 seconds after the last one died, on 64 tiles of front (two seeds). Alone means nobody mends. With robots, two roboports with 60 construction robots stand behind.

| Wall | 10 × 200, evolution 0.45 | 10 × 200, evolution 0.7 | 10 × 100, evolution 0.95 | 10 × 200, evolution 0.95, robots, 45 s | the same, 5 s |
|---|---|---|---|---|---|
| guns, two rows, one every 2 tiles | alone 10, 10 | alone 8, 7; robots 10, 10 | alone 5, 5; robots 10, 10 | | |
| flamethrowers before guns, stone at 2 | alone 10, 10 | alone 10, 10 | alone 9, 9; robots 10, 10 | | |
| stone, 4 rows of mines, guns every 4 | alone 6, 7; robots 10, 10 | alone 3, 4; robots 10, 10 | alone 1, 2; robots 10, 10 | | |
| 8 rows of mines, few turrets (27 a tile) | | | | 10, **9** | **7, 5** |
| 4 rows of mines, flamethrowers, guns every 8 (39) | | | | 10, 10 | 10, **9** |
| two rows of stone at 6, flamethrowers, guns (62) | | | | 10, 10 | 10, 10 |
| the same with lasers for guns (94) | | | | 10, 10 | 10, 10 |

- **Mines need time.** With 45 seconds between waves the robots put back up to 75 mines a wave, with 5 seconds 15 to 40. When waves come on each other's heels a wall that lives by its mines breaks; one of stone and fire does not notice.
- **The robots cost as much as the wall.** Two roboports and 60 robots are 3,500 raw units, 55 a tile on this short front.

### Robots and fire

Robots left of 60 after ten waves of 200 (two seeds). A robot is 36 raw units. The mending was held back by taking the robots out of their ports until so many seconds after the last biter died.

(`MinedWall` and `FireWall` here and in the next section stood with one row of stone at 6 tiles.)

| Wall | They fly at once | When the wave is dead | 15 s later | 30 s later |
|---|---|---|---|---|
| `MinedWall`, evolution 0.95 | 0, 0 | 0, 0 | **59, 60** | 1, 19 |
| `FireWall`, evolution 0.95 | 0, 15 | 51, 53 | **60, 60** | 58, 59 |
| `MinedWall`, evolution 0.7 | 34, 31 | 31, 42 | **57, 60** | 45, 45 |
| `FireWall`, evolution 0.7 | 59, 58 | 60, 60 | | |

- **Sent at once at the last stage, the mined wall burns 60 robots or more in ten waves**, 220 raw units a wave at the least, beside its toll of 150. After 15 seconds of waiting the loss is nothing.
- **30 seconds were too long** for the mined wall: the waves here come a minute apart (45 seconds in the first two columns), and the robots were still laying mines when the next one came.
- **How few are enough** when they fly at once: at evolution 0.7, 12 robots for ten waves on `FireWall`, one lost. At 0.95, 24 ran out on both walls, and one siege of the four was lost; with 120, 54 to 68 were left on `FireWall` and 3 to 15 on `MinedWall`.
- **How a player holds them back:** the `Keeper` above. This test reached into the ports.

## Behind on research, and the later turrets

| Research of | Biters of evolution | `FireWall` holds | `MinedWall` holds |
|---|---|---|---|
| green science, plus the turrets | 0.45 and 0.7 | 800+ | 800+ |
| military science | 0.7 | 800+ | 800+ |
| military science | 0.95 | 200, losing 15 turrets | 800+, unhurt by 200 |
| chemical science | 0.95 | 400 | 800+ |

So the wall is safe one stage behind, and behemoths are what research is for. At the last stage, one row of stone at six tiles before each:

- **Fire carries every good wall.** Behind a flamethrower every 8 tiles, guns, lasers, rocket turrets and tesla turrets all held 800. Without the flamethrowers, a rocket turret every 8 tiles (87 raw a tile) lost to
  100 attackers in all three seeds, and a tesla turret every 8 (82) in two of three. Rocket turrets cannot shoot nearer than 15 tiles.
- **Lasers or teslas behind the fire bring the toll of 200 to 134 and 124**, from 776 with guns, for 84 and 76 raw a tile.
- **Uranium rounds help guns, not enough.** A gun every 4 tiles held 100 instead of 50, two rows of one every 2 tiles 400 instead of 283. Behind fire they saved a third of the magazines at more than twice the price each.

## Fed by its own pipe and belt

`FireWall` as it was, with one row of stone at 6 tiles, oil and rounds coming in at one end only, ten waves of 200 straight after each other, nothing mended, two seeds (`supply.py`). At evolution 0.7 unless it says otherwise.

| Supply | Time to fill | Front | Waves held of 10 |
|---|---|---|---|
| as much as it takes | 200 s | 64 | 10, 10 |
| as much as it takes | 200 s | 192 | 10, 10 |
| oil 5 a second, 1 magazine a second | 200 s | 64 | 10, 10 |
| all the oil it takes, 1 magazine in 10 seconds | 200 s | 64 | 10, 10 |
| **oil 1 a second**, 1 magazine a second | 200 s | 64 | **4, 4** |
| **oil 0.2 a second**, 1 magazine a second | 200 s | 64 | **1, 1** |
| oil 5 a second, 1 magazine a second | **20 s** | 64 | **0, 0** |
| as much as it takes, evolution 0.95 | 200 s | 64 | 9, 5 |

- **Oil decides, not rounds.** With up to 14 turrets empty at a time for want of magazines it still held everything; short of oil it fell.
- **Fill it before you need it.** 64 tiles hold about 3,200 units of oil, and a new wall whose pipes are not full yet is no wall. A tank at the wall would help; that is a guess.
- **Behemoths need mending**, however well the wall is fed: alone it lasted five to nine waves.

## Is a spawned wave a real one?

Yes, as far as we could tell. Nests were fed with pollution and their first attack was set against the same units spawned, on two walls at four stages (22 attacks, three copies of each).
Real attacks came in one group of up to 200, all within 3 to 6 seconds, and so do ours. The real ones cost 3.0 turrets on average, the spawned ones 3.3, and every real one fell within one turret of the range
of its copies. Behind the flamethrower wall both cost almost nothing. A polluted nest sent the next attack after about a minute, which is why the sieges matter.

**How far the seeds spread.** In 52 of 1,026 settings the seeds disagreed on whether the wall held. Where turrets fell, the best and the worst of three seeds were typically 2 apart, at most 20 (a wall at its limit). So sizes are good to about one step of the ladder.

## The screens, in full

`python3.12 combat/report.py screen2 blue` prints any of them. The best and the plainest at the two late stages, sizes tried up to 800:

| Turrets, from the enemy inwards | Raw a tile | Holds at 0.7 | Toll of 200 | Holds at 0.95 | Toll of 200 |
|---|---|---|---|---|---|
| stone, gun/4 | 22 | 141 | - | 50 | - |
| 8 rows of mines, flame/16, gun/8 | 27 | 800+ | 94 | 800+ | 159 |
| stone, gun/2 | 35 | 200 | 1957 | 100 | - |
| 4 rows of mines, flame/8, gun/8 | 39 | 800+ | 150 | 800+ | 360 |
| flame/8, gun/4, no stone | 42 | 800+ | 390 | 400 | 1597 |
| stone at 6, flame/8, gun/4 | 52 | 800+ | 306 | 800+ | 776 |
| 4 rows of mines, stone, flame/8, gun/4 | 55 | 800+ | 102 | 800+ | 328 |
| stone, laser/4 | 55 | 141 | - | 71 | - |
| stone, gun/2, gun/2 | 60 | 566 | 1619 | 283 | 6185 |
| 2 rows of stone at 6, flame/8, laser/4 | 94 | 800+ | 52 | 800+ | 151 |
| stone, laser/2, laser/2 | 189 | 566 | 371 | 283 | 2471 |

`gun/4`: one every 4 tiles. In screen 2 the largest size at 0.95 was 566, and the ladder has steps of 1.4 there, of 2 in screen 3.

## Ask it of your own wall

    python3.12 -m fk compile examples/defence/fire_wall.fk --research none
    python3.12 -m fk oracle waves examples/defence/fire_wall.fk examples/defence/out/fire_wall.fkp --research all --waves 100,200 --evolution 0.7
    python3.12 -m scripts.hold examples/defence/fire_wall.fk examples/defence/out/fire_wall.fkp --research all --evolution 0.7 --ammo gun-turret=piercing-rounds-magazine --fluid crude-oil

## What is not known

- **Worms**, artillery, railgun turrets, light oil: not tried. Demolishers and Gleba's enemies neither.
- **The ground is bare and flat.** Trees and cliffs in the way, and fire spreading in a forest, are not in it.
- **Turrets in the screens are filled by hand each second.** The section on pipe and belt is the check on that, for one wall at two stages.
- **Where between 1 and 5 oil a second the line runs**, and walls longer than 192 tiles, were not tried.
- **Repair packs are counted at 600 hit points each**, which is a guess; they are a small part of every toll.

## What is here

| File | What it does |
|---|---|
| `facts.py`, `facts.json` | what the game says of enemies, turrets and war research |
| `stages.json` | the research and rounds of each stage |
| `bench.py`, `designs.py`, `price.py` | many fights at once in one game; walls as data; what things cost |
| `real.py` | nests against spawned waves |
| `screen1.py`, `screen2.py`, `screen3.py` | what stone, guns, lasers, fire and mines are worth |
| `places.py`, `siege.py`, `siege2.py` | corners, gaps and ends; wave after wave with robots |
| `supply.py` | the wall on its own pipe and belt, well and badly fed |
| `later.py` | behind on research, later turrets, how many robots and when |
| `distance.py`, `distance_report.py` | how far apart things stand |
| `mines.py`, `mines_fast.py` | bare mines, in one wave and in ten |
| `detect.py`, `keeper.py` | what notices an attack; the robots that wait for it |
| `library.py` | the library's walls through the toolkit's own waves |
| `results/` | a line for each fight |
