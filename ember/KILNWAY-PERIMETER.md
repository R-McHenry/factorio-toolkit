# Kilnway perimeter

[Interactive map](Kilnway-atlas.html) · [Campaign](kilnway-open.plan) · [Layout generator](kw_rim.py) · [Patrol](kw_patrol.lua) · [Factorio test](kw_rim_test.py)

The map opens on the whole base. Turn on **Construction range** to see the 110-tile squares. Toggle **Interior branches** to see which areas depend on them. The current plan adds coverage for 51,359 dry tiles with these routes. Turn off **Factory** to isolate the four mint rows, orange attack groups and charging stations. In plan view the threat markers show the spider survey at 1h43m55s in `kw_surge136`. The later field views with enemy data show the actual enemies at that tick. The patrol reports live enemy locations after land-mine research.

## Western approach

Choose **Western research to 5h00**, then **West approach** in the [atlas](Kilnway-atlas.html). With **Surveyed enemies** on, pink points show individual units. At 4h16 the four nests near (−235,58) had a large gathering. At 4h18 the survey counted 171 small biters at x −186 to −158 and y 67 to 85. The first pole lost was at (−160,76). Step through 4h19, 4h20 and 4h26 to follow the breach from the iron mine through the workshops to the starter. The game recorded no placed land mines in that run.

The revised plan orders [the pit screen](kw_pitguard.fk) on mine research as soon as the western port stands and the pit has been ordered. The western edge occupies x −161, −160 and −159 at two-tile pitch, within reach of (−106,47). No separate relay is needed. The northern and southern returns cover the ends. The [geometry check](kw_pitguard.py) tests all 76 positions against both campaigns.

Run `python -B kw_pitguard_test.py` for a one-minute Factorio challenge. The test uses the observed formation shifted 20 tiles west to give the biters a run at the armed mines. The target is the actual 157-site pit without repairs or resupply. With no screen the pit lost all 20 drills. The older 65-mine test left two attackers alive and lost one drill. The current screen killed all 171, kept 20 drills and 14 poles, and lost one of 123 belts. It consumed 21 mines. This tests the formation against an installed screen. The placement deadline in the campaign is the other half of the problem.

## Geometry and clearance

The perimeter runs from x −310 to 606 and y −332 to 266. Four chamfered corners form the octagon. The northern edge turns inland at the lake so all four rows stay on dry ground. The west iron and stone, northern copper, southern oil, eastern metals and uranium are inside. Every tile of every planned Nauvis stamp was checked for containment.

* The four closed paths contain **979, 976, 968 and 964** positions. Rows are two tiles apart and staggered. The largest interval including a corner is √10 tiles. The paths contain 3,887 distinct mine tiles.
* The quarry port at (−106,47) reaches a new shared branch at (−156,7). Its eight poles run from the existing line at (−127,54) to (−153,10). The western line then heads for (−206,26) and (−256,26). The northern line reaches (−156,−43) for the 60-mine Hollow attack. Sharing this branch saves two ports and four poles.
* The ring adds **54 ports and 402 small poles** beyond the shared branch. Each port and its power approach fit in the previous port's construction range. Fifty-two charging stations form a closed logistic route using two existing anchors. The remaining ports connect the interior.
* The [nine interior routes](kw_inland.py) bring **31 more ports and 233 poles** online behind the ring. Each starts from a powered perimeter branch and reserves one spare port. A tile-by-tile check excludes water and cliffs and removes the old port at (−7,38). The completed design covers **493,027 of 493,027 land tiles** inside the outline. A port's reach is a geometric prerequisite. Actual attacks also need power, stock and idle robots.
* The design survey found 21 spawners and 17 worms inside. Every one has an attack position within seven tiles. The earlier north, quarry and eastern attacks are joined by 60 mines west of the starter, 64 on the north ridge, 100 by the lake and 50 outside the south edge. Each new attack orders a whole group together with 50 idle construction robots. Each section checks for its own bill plus 100 reserve mines.
* Every 15 seconds after land-mine research the patrol checks the four rows and counts spawners, worms and mobile units inside. A worm within 28 tiles on each axis of a port or flying robot comes first. Then finish worms and nests within 22 tiles of earlier strikes. Fresh nests, other worms and stragglers follow. The patrol reserves a full wave of 50 mines and 50 idle builders for a building and twelve of each for a mobile unit. It checks construction radius for each mine. Ordinary construction robots deliver the materials.
* More than ten pending mines in a 15×15 square around a survivor hold the next strike while those robots arrive. Unrelated jobs on the far side of the perimeter leave the target available. A site outside powered construction coverage still needs the approach ports. `closed` requires all 3,887 mines and zero hostile spawners, worms and units in the boundary.

### Finish the fight

The five-hour surveys showed a worm at (92,−257) with 20 mines nearby and a worm at (−180,−277) with 35. The western worm had a live spawner ten tiles away. The eastern pair near (469,−104) was at the edge of port coverage. The two campaigns recorded 107 and 72 lost construction robots across the whole map. Those totals include every cause.

Run `python -B kw_contact_test.py` to place the three approaches, the 55 existing mines, four worms and one spawner together in a private Oracle. Each test port starts with 120 builders and 600 mines. There is no land-mine damage bonus. The 15-second patrol cleared all five buildings by 120 seconds with 360 builders alive. The test recreates the local geometry with supplied crews. It excludes the rest of the factory's construction queue and roaming attackers.

Run `python -B kw_cleanup_test.py` to check that a surviving worm wins over a fresh nest and an immediate repeat leaves the incoming squad alone. The isolated and competing fights both cleared with all 120 builders. `python -B kw_rim_test.py` also places 24 distant mine jobs before the attack and checks rearming after a breach.

In the **Robot workshops first** run, three worms beside the northern route were gone by 3h20m45s. The 3h30 and 4h surveys each found 46 mines within 22 tiles of (92,−257) and no worms or spawners within 23 tiles. Six mine orders hit occupied worm tiles in the near and far attacks. At 4h the surveyed northern strip from x72 to x126 above y−224 was clear of worms and spawners. The nearest surviving worm was about 126 tiles from a standing port. The whole run recorded five construction robot losses and one lost port across all causes. The final patrol counted **23 spawners and 19 worms inside the perimeter**. The 627 standing mines on the map were local defences and attacks. All 3,887 loop positions were still missing. The atlas marks surviving worms beside fallen nests with gold rings on the relevant surveys.

## Production

| Order | Quantity | Resource demand |
|---|---:|---|
| Perimeter and four additional attacks | 4,161 mines | 1,041 steel, 1,041 coal, 1,041 sulfur, 10,410 water |
| Ring, interior and shared quarry branch | 86 ports | 3,870 each of steel, gears and advanced circuits |
| Power lines including the shared branch | 643 small poles | 322 wood and 644 cable for 644 poles |

The [ordnance shop](kw_ordnance.py) has four AM2s and two explosives plants. In the [supplied production test](kw_ordnance_test.py), the west and east chests each gained 298 mines over minutes 2–7, giving **119.2 mines/min** together. Its 120 mines/min ceiling needs 30 each of steel, coal and sulfur and 300 water/min. The 1,200-mine inventory cap reopens as robots draw stock. All planned attacks, screens and rows total 4,982 mines before replacements, or 41.52 minutes of uninterrupted production. Port production and long robot journeys also determine the finish time.

## Campaign commissioning

The two western approaches are active before land-mine research. In `kw_freehand122`, a nest at (−138,−43) was absorbing pollution at 1h41. The reactor was lost by 1h48. In `kw_westwatch110`, guns on the upper approach killed 43 enemies and the reactor survived, but six furnaces in the western bank were gone at 1h43. In `kw_sentry111`, the group at (−160,−16) grew to 37 units plus others nearby. The spread-out guns killed 29 small biters before all three fell.

[The western guard](kw_approach_test.py) now has four adjacent mounts near (−75,−3) inside a 20-pipe square with 13 additional pipes on its western and northern faces. The engine line supplies these pipes while its input belt refills. The first pair gets 12 magazines apiece. The other two take ten each. This protects the furnaces during the research window. The mine rows and robot attacks handle the wider territory.

In `kw_bastion112` the 1h45 survey found three guns loaded with 12, 12 and 10 magazines and 13 of 20 pipe positions occupied. The northwestern group reached 55 visible biters near the nest at 1h46. By 1h48 the force had killed 62 small biters. One gun was lost. No factory buildings, robots or belts were lost through 1h52. The extension to 2h02 in `kw_bastion122` exposed a second wave. The two remaining western guns fell at 1h53 and the attackers reached the factory. This led to reserving all four positions ahead of the northern guns and reinforcing the barrier.

The [opening orders](kilnway.plan) collect rounds every 15 seconds and dispatch each gun separately. The military science equipment starts at 1h38m20s. The opening research queue puts military science, explosives and mines ahead of circuit networks and the second robot speed upgrade. Robots deliver four ingredients to separate slots at (−4,−42) and collect both explosives plants from the press. The plant press produced both in `kw_launchpad118` by 1h45m50s. Use the patrol's row counts and `closed` from a campaign record to verify live closure.

The reinforced campaign run `kw_fortress116` reached **1h56**. In the [atlas](Kilnway-atlas.html), select **1h43m30s · West gate** under **View**. The four guns held 44 magazines and all 33 pipes were standing. At 1h55m55s the guns held 84 magazines with all 33 pipes intact. The run recorded zero kills and zero losses. This checks installation and resupply in a quiet window. The three-wave test below checks combat. At 1h56 explosives research was at 46% and mine production had yet to start.

In the next opening, `kw_transfer105`, the campaign recorded 12 small biter kills and zero losses by 1h45. At 1h44m55s all 33 pipes and four guns stood with 41 magazines. The [atlas](Kilnway-atlas.html) keeps this observation under **First transfer test**. The **Direct pickups** run reached 1h45 with the guard loaded with 44 magazines and no kills. All five military science machines and their 13 handling pieces were standing.

The longer `kw_share121` run made four military packs by 2h01. The quarry had one active stone drill, and three other drill sites and the output chest were ghosts. Explosives research held at 54%. The [seven-drill quarry](kw_nearstone.py) and dedicated [furnace press](kw_stonepress.py) address that shortfall. The ring's campaign test requires all four patrol counts and an empty interior.

## Verification

The [western approach test](kw_approach_test.py) challenged three guns with separate waves of 50 and 36 small biters. Both tests passed. The sustained test then sent three groups of 64 at all four guns. The fixture reloaded ammunition before each wave and left all damage in place. With one barrier layer the third wave destroyed a gun. With the reinforced barrier all 192 attackers died, all four guns and all 27 furnace and belt pieces survived, and 28 of 33 pipes remained. The lowest gun health was 386/400.

The [offline check](kw_perimeter_shift.py) verifies the shared branch against both plans, including electrical reach, mine coverage, known ore and the twenty western drills. The [isolated Factorio test](kw_rim_test.py) now expects 85 new ports and five anchors on one network. The following results came from the earlier 87-port layout with five anchors and 4,626 entities. The patrol counted 3,887 mines and no enemies. The test then checked three events.

1. A new spawner in the western hollow triggered a 50-mine wave. The next observation 90 seconds later found no spawner or units inside.
2. A roaming biter appeared in the meadow beyond the original coverage. The patrol reported an open perimeter and sent two 12-mine waves. The second 90-second check found no survivors.
3. A biter at (−310,26) tripped a mine. The outer row fell from 979 to 978 and returned to 979 within 90 seconds. All four rows were full again.

The supplied lab has its own robots, stock and research. The campaign builds every port, pole and mine from the base economy.

```powershell
python -B kw_perimeter_shift.py
python -B kw_rim.py
python -B kw_inland.py
python -B kw_approach_test.py
python -B kw_rim_test.py
python -B kw_ordnance_test.py
python -B kw_atlas12.py
```

Edit `OUTLINE` and the ring routes in `kw_rim.py`, then recompile with `--build --plan`. Rebuild the interior routes with `kw_inland.py --build` and replace both generated blocks in `kilnway.plan`. The checks verify placement, electrical joins, the closed route, interior coverage and the plan fragments.
