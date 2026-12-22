# Kilnway factory tests

The [paired 12-machine test](kw_dozen_test.py) supplies the six purple inputs and three yellow inputs together. It runs both real layouts in the Factorio Oracle with no research bonuses. From minutes 6 through 10 the bins received 308 purple and 306 yellow packs, or **77 and 76.5 per minute**. The acceptance check measures both bins and requires 72/min each. Run `python -B kw_dozen_test.py` after changing the inputs, the final red-circuit turn or the handoffs.

## Ore to finished inserters

[The full arm workshop fixture](kw_orearms_test.py) joins 1,401 entities in Factorio. Eight iron drills and twelve copper drills feed the long belts. Their outputs pass through the 14 iron and 12 copper furnaces, the eight-furnace steel branch and the six assembly machines. Three eastern roboports are absent from the fixture. The arm relay remains for the workshop’s storage limits. The lab supplies electrical power, ore deposits and 2,000 coal in a chest at the original belt intake. No plates, circuits, gears or starter kits are supplied.

| Coal pickup at (51,26) | First sample with all 34 furnaces fueled | Normal, long and fast arms stored at 12 min | Stored at 24 min |
|---|---|---|---|
| Standard | 20 min | 17 / 16 / 17 | 108 / 107 / 60 |
| Fast | 8 min | 51 / 51 / 19 | 140 / 140 / 51 |

The samples are four minutes apart. These are bin contents with output limits and no external withdrawals. Earlier field measurements in [the military supply test](kw_siegeline.py) found the fast arm emptying the coal belt upstream of grenades. Keep the normal pickup for the first 110 military packs. Upgrade with three fast inserters available. Reproduce with `python -B kw_orearms_test.py` and `python -B kw_orearms_test.py --fast`.

## Shared supply

Use **30 blue packs/min** as the sustained planning allowance for one supplied bay after startup. Reserve 90 green circuits, 90 copper plates, 90 plastic, 30 engines and 15 sulfur each minute at the eastern bus inputs. Supply these before counting any surplus for other consumers. Measure those five inputs at the bus taps in each field run.

## Green circuit reserve

[Bank generator](bank_build.py) · [Connected test](lab_sb_stress.fk) · [Compiled bus](Kilnway-spine.svg)

A single bank delivered 600 circuits/min in each of two one-minute windows at 900 copper and 600 iron/min. The connected 1,852-entity fixture uses both banks and the real y55 return from x142 east. The original southern board shops contribute zero. A continuous sink at (263,52) draws up to one full yellow belt. The other consumers use the upgrade fixture below, including the plastic plants and equipment workshop.

| Four minutes after belt fill | Delivered | Per minute |
|---|---:|---:|
| Extra electronic circuits at processor site | 3,600 | 900 |
| Chemical science | 122 | 30.5 |
| Low-density structures | 94 | 23.5 |
| Productivity modules | 12 | 3 |
| AM3 | 3 | 0.75 |

Each bank drew 810 copper and 540 iron/min during this window. The full 1,200/min combined figure is a design ceiling from two 600/min blocks. The test measured 900/min at the spare outlet while feeding the other machines. Short-window pack counts can exceed the recipe ceiling when buffers drain. All metal inputs are plates supplied at the bank boundary. The extra sink models demand before the processor line is built.

```
python -B bank_build.py
python -B sb_lab.py bank --warm 2 --minutes 1 --windows 2
python -B sb_lab.py stress --warm 12 --minutes 4 --windows 1
```

## Northern plastic route and equipment demand

[Factory fixture](lab_sb_factory.fk) · [Upgrade fixture](lab_sb_upgrade.fk) · [Compiled layout](Kilnway-spine.svg)

Factorio 2.1.28, free power, no research bonuses. The fixtures check entity positions, recipes and directions against the compiled layouts. The three plastic plants, two red-circuit lines, green circuit taps, local cable machines, structure presses and module machines run together. Supply per minute is 135 coal, 2,700 petroleum gas, 180 green circuits, 30 engines, 90 copper at the science end, 540 bulk copper from the north, 48 steel and 15 sulfur. This tests the consumers. Mining, refining, logistics deliveries and swarm construction remain field dependencies.

| Test | Blue packs/min | Structures/min | Speed modules/min at sink | Productivity modules/min | AM3/min |
|---|---:|---:|---:|---:|---:|
| Plastic plants and shared belts, two 2-minute windows after 12 minutes filling | 30.5 | 23.5 | 3 | 3 | — |
| Upgrade workshop consuming speed modules, 4 minutes after 10 minutes filling | 30.5 | 22.75 | Consumed locally | 3 | 0.75 |

The upgrade fixture supplies 1.5 AM2/min to the requester and removes finished AM3s. Its four-minute window delivered three AM3s, 122 science packs, 91 structures and 12 productivity modules. The 30 packs/min recipe ceiling still applies. The module shop has no spare speed capacity with upgrades running continuously. Actual construction demand should let speed modules accumulate once the AM3 stock limit trips.

```
python -B sb_lab.py factory --warm 12 --minutes 2 --windows 2
python -B sb_lab.py upgrade --warm 10 --minutes 4 --windows 1
```

## Earlier measurements

FK Oracle, Factorio 2.1.28, no research bonuses, free power, no enemies or construction delay. Figures are item arrivals at output chests per minute. Each run uses three consecutive two-minute windows after the indicated warmup. Small variations come from batch timing and stored items. Use the recipe ceiling for sustained planning even if one window exceeds it.

| Layout | Input allowance per minute | Warmup | Window rates | Six-minute mean |
|---|---|---:|---|---:|
| Science alone | As above, directly at machine bay | 3 min | 28.5 / 28.5 / 31.5 | 29.50 packs |
| East bus plus science | As above, plastic and sulfur at source chests | 10 min | 30.5 / 30 / 30.5 | 30.33 packs |
| Green circuits, one copy | 90 iron, 135 copper | 3 min | 88.5 / 90 / 90 | 89.50 circuits |
| Engines | 153 iron, 38.25 steel | 10 min | 37.5 / 38 / 38 | 37.83 engines |

The previous south-route test included the 283-entity bay, 181-entity bus extension, 175-entity chemical delivery route and both source chests. The original inserter at (92,101) extracted 51.5 plastic/min, which capped the recipe at about 17.2 packs/min. Replacing it with a fast inserter raised measured plastic delivery to 90/min. With the new pickup, windows starting at minute 6 produced 19.5, 24 and 30.5 packs/min as the belts filled. Engines also took time to fill their line. With the same input rates they averaged 30.17/min starting at minute 3 and 37.83/min starting at minute 10.

Allow both board copies for science plus other consumers. One copy has essentially no surplus for the mall or electric engines. The shared-belt test above measures both banks together. The engine line has roughly 8 engines/min available after blue science, before robot pickup and other uses.

## Ore, fuel and smelting

[sb_metals.py](sb_metals.py) assembles the production layouts in the private oracle, including the two permanent ore splitters. The lab supplies copper ore at 450/min and offers 150 coal/min on a short northbound belt past the pickup at (51,26). The normal test supplies 900 iron ore/min. The mine variant uses the real 32-drill geometry and conveyor to the furnaces with ore under each drill. The expanded test adds a second 900/min iron ore input. All use free power and open output sinks before the bus taps. The extended stack is measured before the x139 merge.

| Test | Warmup | Iron/min after steel | Copper/min | Steel/min |
|---|---:|---|---|---|
| Original yellow arm, 44 furnaces | 6 min | 667.5 / 697 / 715 | 225 / 225 / 265.5 | 18.5 / 19.5 / 18 |
| Fast pickup, 44 furnaces | 6 min | 619.5 / 600 / 600 | 450 / 450 / 450 | 57.5 / 60 / 60 |
| Fast pickup with eastern mine | 8 min | 598 / 599 / 599 | 450 / 450 / 450 | 60 / 60 / 60 |
| Fast pickup, both iron stacks | 10 min | 1447 / 1500 / 1500 | 450 / 450 / 450 | 60 / 60 / 60 |

The original arm admitted 54.5 coal/min and left 14 furnaces without fuel at the last reading. The steel row consumed less iron while starved, inflating the original iron figure. With the fast pickup all 44 furnaces were working at the end. The 68-furnace fixture also finished with every furnace working. Coal enters faster during startup to fill the belts and burner inventories. An input allowance is not a measurement of steady fuel burn.

The field run `kw_wave187` built both eastern iron stacks and delivered 35,892 iron plates by 3h06m50s. The supplied tests above isolate the effect of the belt merge and furnace count. Read the [campaign notes](KILNWAY-FRONTIER.md) for ore coverage and real construction timing.

```powershell
python -B sb_metals.py --arm inserter
python -B sb_metals.py
python -B sb_metals.py --mine --warm 8
python -B sb_metals.py --double --warm 10
```

## Shops

The oracle substitutes steel chests for logistics chests. A powered roboport enables the network-controlled arms, but the oracle removes items at the test demand rates. These are controlled draw tests. The actual network, stock limits, bots, travel times and upstream supply remain outside the test.

* **Mall** offered 450 iron and 135 copper/min. At a draw of 12 belts, 3 drills, 8 inserters and 2 AM1/min, it delivered those rates plus 7 labs in six minutes. The first test roboport missed the lab output arm. Moving the fixture beside the row restored pickup.
* **Oil equipment** offered 90 steel, 120 copper and two separate 180 iron/min feeds. With continuous unrestricted withdrawal it delivered 54.5 pipe and 3.5 tanks/min while the other outputs stalled. Limiting withdrawal to 8 pipe, 4 underground pipe endpoints and 2 tanks/min allowed 17 chemical plants and 3 pumpjacks to reach their bins in six minutes. Keep pipe stock capped and let the internal line back up. The refinery recipe changeover is outside this test.

## Reproduction

Run in C:/fk/ember with PYTHONPATH=C:/fk. The wrappers expose module nets at the top level so the oracle can supply and drain them. The harness compares every production entity, coordinate, orientation and attribute against the compiled layouts before testing. The extra network fixture is excluded from that comparison. Oracle supplies at the named inputs only. It does not manufacture intermediate products for the modules.

```powershell
python -B sb_lab.py --check
python -B sb_lab.py science boards
python -B sb_lab.py east engines --warm 10
python -B sb_lab.py mall oil --stocked
python -B sb_lab.py oil
```

Use --inspect for assembler inventory and selected belt readings. Use --scale to change all input allowances. Recompile changed production layouts first and keep the corresponding lab_sb_*.fk wrapper synchronized. The east fixture explicitly names the two input chest items because generic chests otherwise allow several recipe ingredients.
