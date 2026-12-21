# Kilnway midgame mall

[Compiled map and machine index](Kilnway-mall.svg) · [Continuous plan](kilnway.plan) · [Layout generator](midmall.py) · [Factorio stock test](midtest.py)

The mall occupies seven eastbound rows north of the launch sites. It has 49 AM2s making 47 products. Three machines share the 180-tile platform foundation target. The third feeds the platform starter pack directly. Every other product has a single machine here. The earlier starter, basic construction, oil equipment and AM3 workshops remain in service.

| Row | Products | Local handoff |
|---|---|---|
| Power, y30 | Medium and big poles, substations, panels, heat pipes, heat exchangers, beacons, foundations, pumps | Two foundation machines share the grid materials |
| Production, y20 | Steel and electric furnaces, roboports, repair packs, radar, centrifuges | Bricks and concrete on a shared belt |
| Logistics, y6 | Steel and five logistic chest types, construction and logistic robots, accumulators | The steel-chest assembler keeps supplying blanks even when its bin is full |
| Machines, y−4 | AM2s, long-handed, fast and bulk inserters | Bulk inserters take fast inserters from the preceding bin |
| Steam, y−14 | Offshore pumps, steam engines, turbines, gun turrets, lamps, magazines and boilers | Uses standard pipes, gears and plate feeds |
| Transport, y−28 | Underground belts, splitters, fast belts, fast undergrounds and fast splitters | Both upgrade machines draw their basic parts from adjacent bins |
| Space, y−38 | Foundations, starter pack, landing pad, cargo bays, asteroid collectors, crushers, thrusters and silos | Separate steel input for the heavy space recipes |

## Construction and supply

The common layout is ordered when the launch spine has been issued and the eastern mine port is built. The 29 recipe groups are released independently as their technologies become available. The plan does not queue every late technology. Equipment bins use storage chests. The mall can supply its early products without requester chests. Stock limits count the connected network, including existing stock elsewhere. Ingredient buffers can hold materials beyond the finished stock target.

The district itself takes 1,716 surface belts, 146 underground endpoints, 22 splitters, 173 small poles, four roboports, 85 regular arms, 50 long arms, 36 fast arms, 49 AM2s and 49 storage chests. Include this demand in the starter supply budget. This is a substantial order. Actual field placement, terrain and construction timing remain unverified.

Three live branches in the compiled layout draw steel at (253,66), green circuits at (257,55) and advanced circuits at (260,50). The y52 reserve continues through to the processor site. Extra red circuit production is needed for sustained simultaneous module and mall demand. The original 30/min northern line was already allocated to modules.

| Remaining supply points on Nauvis | Items in coordinate order |
|---|---|
| y37 at x281, 283, 289, 291, 293, 295, 297, 299 | Iron plates, gears, copper plates, cable, pipe, iron sticks, bricks, concrete |
| (298,−41) | Dedicated space steel |
| (369,30), (357,9), (357,11) | Engines, flying frames, batteries |
| (327,−1), (327,1), (351,−14), (332,−24) | AM1s, inserters, stone furnaces, yellow belts |
| x357 at y−43, −41, −38, −35, −33 | Processors, electric engines, pipe, low-density structures, cable |

These 21 inlets still need upstream connections. Keep the reserved launch area clear when routing them. The three connected bus taps also require a working factory upstream.

## Stock test

The 2,365-entity fixture checks every placed machine, arm, belt, pole, bin and port against the compiled layouts, including the bus junctions. It runs the production recipes with free power and no withdrawals. The test temporarily disables FK's steel-chest substitution for this paste so that real storage chests and four powered ports control stock. No toolkit files are changed. All recipes are available. Feed ceilings are 450 items/min per input and 900/min for the separate space steel feed. These generous lab ceilings isolate the layout from supply shortages.

After 21 simulated minutes, all 49 bins held products. The three foundation bins held 117 tiles total, the fast belt bin held 132 and the centrifuge bin held five. The other 44 product types reached target, including two silos and a starter pack. This measures an initial stock build. It does not establish sustained output rates or production on the 90-minute save.

From C:/fk/ember with PYTHONPATH=C:/fk, rebuild the launch spine before the mall. The check-only command validates the fixture without launching Factorio.

```
python -B launch_build.py
python -B midmall.py
python -B spine_check.py
python -B -m fk sim play kilnway.plan --check
python -B midtest.py --check
python -B midtest.py 1260
python -B midmap.py
python -B spine_map.py
```
