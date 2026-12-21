# Kilnway perimeter

[Interactive map](Kilnway-atlas.html) · [Campaign](kilnway.plan) · [Layout generator](kw_rim.py) · [Patrol](kw_patrol.lua) · [Factorio test](kw_rim_test.py)

The map opens on the whole base. Turn on **Construction range** to see the 110-tile squares. Turn off **Factory** to isolate the four mint rows, orange attack groups and charging stations. The threat markers show the spider survey at 1h43m55s in `kw_surge136`. The patrol reports live enemy locations after land-mine research.

## Geometry and clearance

The perimeter runs from x −310 to 606 and y −332 to 266. Four chamfered corners form the octagon. The northern edge turns inland at the lake so all four rows stay on dry ground. The west iron and stone, northern copper, southern oil, eastern metals and uranium are inside. Every tile of every planned Nauvis stamp was checked for containment.

* The four closed paths contain **979, 976, 968 and 964** positions. Rows are two tiles apart and staggered. The largest interval including a corner is √10 tiles. The paths contain 3,887 distinct mine tiles.
* The perimeter adds **56 ports and 414 small poles**. Each port and its power approach fit in the previous port's construction range. Fifty-two charging stations form a closed logistic route using two existing anchors. The remaining ports connect the interior.
* The design survey found 21 spawners and 17 worms inside. Every one has an attack position within seven tiles. The earlier north, quarry and eastern attacks are joined by 60 mines west of the starter, 64 on the north ridge, 100 by the lake and 50 outside the south edge. Each new attack orders a whole group together with 50 idle construction robots. Each section checks for its own bill plus 100 reserve mines.
* Every 90 seconds after land-mine research, the patrol counts each row, remaining spawners, worms and mobile units inside. It orders one 50-mine wave against a surviving nest or worm when a powered port can reach all the sites and its network has the mines and idle bots. It places construction ghosts only. Ordinary construction robots deliver the materials. `closed` requires all 3,887 mines and zero hostile spawners, worms and units in the boundary.

## Production

| Order | Quantity | Resource demand |
|---|---:|---|
| Perimeter and four additional attacks | 4,161 mines | 1,041 steel, 1,041 coal, 1,041 sulfur, 10,410 water |
| New ports | 56 | 2,520 each of steel, gears and advanced circuits |
| Power line | 414 small poles | 207 wood and 414 cable |

The [ordnance shop](kw_ordnance.py) has four AM2s and two explosives plants. In the [supplied production test](kw_ordnance_test.py), the west and east chests each gained 298 mines over minutes 2–7, giving **119.2 mines/min** together. Its 120 mines/min ceiling needs 30 each of steel, coal and sulfur and 300 water/min. The 1,200-mine inventory cap reopens as robots draw stock. All planned attacks, screens and rows total 4,982 mines before replacements, or 41.52 minutes of uninterrupted production. Port production and long robot journeys also determine the finish time.

## Campaign commissioning

The 2h05m replay `kw_supply125` finished with 147 builders, five new ports, 38 new drills and zero recorded player losses. The coal requester moved to (4,−42). The 2h03m50s survey found 54 coal and 10 steel in it. The chemical-plant press had 10 pipes, 10 steel, 10 gears and three of its ten circuits. The sulfur plant held 50 units behind a missing inserter. This replay had produced no mines. Worker robot speed 2 was still in progress ahead of land-mine research.

The revised orders prebuild the five military-science machines at 1h38m20s and set their recipes after the unlock. The plant press uses explicit inventory slots for all four ingredients. Robots recover 13 spare pipes and ten circuits from (7,−1) at 1h40. They also collect sulfur directly from (8,−24) twice as the explosives shop starts. These changes pass the layout and plan checks. Use the patrol row counts in `kw_window.py` to measure campaign deployment.

## Verification

The isolated Factorio test powered the complete ring and five anchor ports. All 61 joined one network. The patrol counted all four rows. One new spawner in the western hollow triggered 50 construction orders. The next observation 90 seconds later found no nest or units inside. A second test put a biter at (−310,26). The outer row fell from 979 to 978 and returned to 979 within 90 seconds. The test used a supplied lab surface and separate robot stock. Its inventory and research do not enter the campaign.

```powershell
python -B kw_rim.py
python -B kw_rim_test.py
python -B kw_ordnance_test.py
python -B kw_atlas12.py
```

To change the shape, edit `OUTLINE` and the named branches in `kw_rim.py`. Recompile with `--build --plan` and replace the final perimeter block in `kilnway.plan`. Rebuilding synchronizes the patrol’s coordinate runs. The checker verifies the compiled entities, pole chains, closed route, attack coverage, stock counts and exact plan fragment.
