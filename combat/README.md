# Walls against waves

**Put flamethrower turrets in front of the guns.** One flamethrower every 8 tiles, two gun turrets behind it and one row of stone six tiles out cost 56 raw units a tile of front and
held 800 attackers at once at every stage from military science on. Guns alone at about the same price (60) held 566 once big biters came and 283 against behemoths. Four rows of
mines before that wall add 3 a tile and take 70 to 80 percent off what a wave costs at the late stages, as long as robots put the mines back.

All of it is measured in the game (2.1.28, headless), in 3,100 fights with 800,000 biters, three seeds for each number unless it says otherwise. The front is 64 tiles.
The wave comes as the game's own groups do. A wall **holds** when every attacker is dead within 75 seconds and nothing behind the wall has fallen.
Prices are in **raw units**: an ore, a coal or a stone is 1, a fluid is 0, 4 MJ is a coal. **Toll** is what one wave takes: rounds, mines, repair packs, energy, and what has to be put back.

## What to build, by stage

| Stage, and who comes | Wall | Raw a tile | Holds | Toll of 200 |
|---|---|---|---|---|
| Green science: damage 2, speed 2, yellow rounds; evolution 0.2, small biters only | one row of stone, a gun turret every 4 tiles | 22 | 400 | 228 |
| | the same, a gun every 2 tiles | 35 | 800+ | 194 |
| Military science: damage 3, speed 3, flammables 1, red rounds; evolution 0.45, small and medium | `FireWall` | 56 | 800+ | 110 |
| | `MinedWall` | 59 | 800+ | 84 |
| Chemical science: damage 5, speed 5, flammables 3; evolution 0.7, medium and big | `FireWall` | 56 | 800+ | 303 |
| | `MinedWall` | 59 | 800+ | 90 |
| Utility science: damage 6, speed 6, flammables 5; evolution 0.95, big and behemoth | `FireWall` | 56 | 800+ | 732 |
| | `MinedWall` | 59 | 800+ | 150 |

800 was the largest wave tried. The game puts at most 200 in a group, so 800 is four groups at one moment. `FireWall` and `MinedWall` are library modules (`fk/library/defence.fk`),
8 tiles each, joined end to end, with the oil pipe and the ammunition belt running through them; their figures come from the compiled layouts of `examples/defence/`, with belt, hands,
pipes and poles in the price and the turrets filled by hand. The screens below price only turrets, stone and mines.

![Half of the mined wall](mined_wall.svg)

## What surprised us

- **Stone does little.** Spitters come in every wave from evolution 0.25 on. They shoot over the stone at the guns, and the stone often loses nothing. With guns every 4 tiles, one, two or
  three rows, broken, staggered or as single teeth, all held 200 and lost 3 or 4 guns; with no stone at all it was 6. One more row costs as much as a gun every 5 tiles. Stone earns its price only against big and behemoth biters, and six
  tiles out rather than two: at evolution 0.95 that alone moved a wall from holding 400 to holding 800.
- **The order of the turrets matters more than their number.** Flamethrowers in front lost nothing to 200 behemoth-stage attackers; the same turrets with the guns in front lost 5. A flamethrower turret has 1,400 hit points, a gun 400.
- **Lasers alone are poor value.** A double row of them, one every 2 tiles (189 a tile), held 566 at evolution 0.7 where flamethrowers and guns at 52 held 800. Behind flamethrowers they pay in running cost: no rounds, a toll of 26 to 52 where guns there make it 230 to 390 (200 attackers at 0.7).
- **Oil is nearly free.** 200 attackers burn about 130 units of crude. A gun wall's toll is mostly rounds: about 450 raw units for 200 attackers at evolution 0.45, 1,400 to 1,600 at 0.7.
- **Mines are the cheapest killer there is**: 1.5 raw units each, and 50 to 66 of them stopped most of a wave of 200 at every stage.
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
- **The robots cost as much as the wall.** Two roboports and 60 robots are 3,500 raw units, 55 a tile on this short front. How few would do was not tried.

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

- **Worms**, artillery, rocket, tesla and railgun turrets, uranium rounds, light oil: not tried. Demolishers and Gleba's enemies neither.
- **The ground is bare and flat.** Trees and cliffs in the way, and fire spreading in a forest, are not in it.
- **Turrets in the study are filled by hand each second.** The library's wall held 200 at evolution 0.45 on its own belt and pipe too (a test does it); longer fights on the belt were not tried.
- **Every flamethrower had full pipes.** What a long wall does when the oil runs low was not tried.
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
| `library.py` | the library's walls through the toolkit's own waves |
| `results/` | a line for each fight |
