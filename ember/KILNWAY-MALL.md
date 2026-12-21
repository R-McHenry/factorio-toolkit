# Kilnway midgame mall

[Compiled map and machine index](Kilnway-mall.svg) · [Continuous plan](kilnway.plan) · [Layout generator](midmall.py) · [Factorio stock test](midtest.py)

The mall occupies seven eastbound rows south of the launch sites, clear of the cliff line at x342–354. It has 49 AM2s making 47 products. Three machines share the 180-tile platform foundation target. The third feeds the platform starter pack directly. Every other product has a single machine here. The earlier starter, basic construction, oil equipment and AM3 workshops remain in service.

| Row | Products | Local handoff |
|---|---|---|
| Power, y176 | Medium and big poles, substations, panels, heat pipes, heat exchangers, beacons, foundations, pumps | Two foundation machines share the grid materials |
| Production, y166 | Steel and electric furnaces, roboports, repair packs, radar, centrifuges | Bricks and concrete on a shared belt |
| Logistics, y152 | Steel and five logistic chest types, construction and logistic robots, accumulators | The steel-chest assembler keeps supplying blanks even when its bin is full |
| Machines, y142 | AM2s, long-handed, fast and bulk inserters | Bulk inserters take fast inserters from the preceding bin |
| Steam, y132 | Offshore pumps, steam engines, turbines, gun turrets, lamps, magazines and boilers | Uses standard pipes, gears and plate feeds |
| Transport, y118 | Underground belts, splitters, fast belts, fast undergrounds and fast splitters | Both upgrade machines draw their basic parts from adjacent bins |
| Space, y108 | Foundations, starter pack, landing pad, cargo bays, asteroid collectors, crushers, thrusters and silos | Separate steel input for the heavy space recipes |

## Construction and supply

The common layout is ordered when the launch spine is issued. The 29 recipe groups are released independently as their technologies become available. The plan does not queue every late technology. Equipment bins use storage chests. The mall can supply its early products without requester chests. Stock limits count the connected network, including existing stock elsewhere. Ingredient buffers can hold materials beyond the finished stock target.

The seven rows and their bus junctions take 1,974 surface belts, 166 underground endpoints, 22 splitters, 188 small poles, five roboports, 85 regular arms, 50 long arms, 36 fast arms, 49 AM2s and 49 storage chests. Include this demand in the starter supply budget. Two parallel feeds run south at x264 and x265. Underground crossings leave y39, y42, y44, y50, y55 and y66 free. The extra roboport at (276,100) joins the launch district to the hall.

Three live branches in the compiled layout draw steel at (253,66), green circuits at (257,55) and advanced circuits at (260,50). The y52 reserve reaches x263. Future extension across the two drops will need an underground crossing. Extra red circuit production is needed for sustained simultaneous module and mall demand. The original 30/min northern line was already allocated to modules.

[Plate feeders](mall_feed.py) take the unused ends of y60 and y63 south at x234 and x233. The hall gets ordinary iron and copper on splitters. Two AM2s make gears and three more make cable, pipe and sticks from the same plate lanes. This adds 418 transport belts, eight underground endpoints, two splitters, 15 small poles, two roboports, 12 fast inserters and five AM2s. Brick and concrete enter from the east beside the stick assembler.

| Remaining supply points on Nauvis | Items in coordinate order |
|---|---|
| (303,184), (303,183) | Bricks, concrete |
| (298,105) | Dedicated space steel |
| (369,176), (357,155), (357,157) | Engines, flying frames, batteries |
| (327,145), (327,147), (351,132), (332,122) | AM1s, inserters, stone furnaces, yellow belts |
| x357 at y103, 105, 108, 111, 113 | Processors, electric engines, pipe, low-density structures, cable |

These 15 inlets still need upstream connections. Keep the reserved launch area clear when routing them. The three connected bus taps also require a working factory upstream.

## Stock test

The 2,659-entity fixture checks every placed machine, arm, belt, pole, bin and port against the compiled layouts, including the bus junctions. It runs the production recipes with free power and no withdrawals. The test temporarily disables FK's steel-chest substitution for this paste so that real storage chests and five powered ports control stock. No toolkit files are changed. All recipes are available. Feed ceilings are 450 items/min per input and 900/min for the separate space steel feed. These generous lab ceilings isolate the layout from supply shortages.

After 21 simulated minutes, all 49 bins held products. The three foundation bins held 109 tiles total, the fast belt bin held 146 and the centrifuge bin held four. The other 44 product types reached target, including two silos and a starter pack. This measures an initial stock build. It does not establish sustained output rates or production on the 90-minute save.

The combined fixture includes the plate feeders and checks 3,121 entities. Iron enters at up to 900/min, copper at 450/min, and the other outside inputs retain their earlier ceilings. At 21 minutes 46 of 49 bins had stock. All 12 roboports, 48 AM2s, 64 storage chests, two silos and one starter pack were present. Gun turrets, fast splitters and fast belts had yet to stock. The first version with one gear assembler and half a belt of iron stocked 41 bins over the same interval. The current version increases both gear capacity and iron input. The test still supplies the 15 open inlets externally.

From C:/fk/ember with PYTHONPATH=C:/fk, rebuild the launch spine before the mall. The check-only command validates the fixture without launching Factorio.

```
python -B launch_build.py
python -B midmall.py
python -B mall_feed.py
python -B spine_check.py
python -B -m fk sim play kilnway.plan --check
python -B midtest.py --check
python -B midtest.py 300 960
python -B midtest.py --feed 1260
python -B midmap.py
python -B spine_map.py
```
