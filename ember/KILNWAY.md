# Kilnway | continuous factory plan

Edit [kilnway-open.plan](kilnway-open.plan) from **steady50_ninety**. The plan owns the entire clock from 1h30. Change an earlier decision whenever that gives another factory more time to operate. Git preserves designs. The game renders the current design and FK can reuse a matching prefix automatically.

[Interactive factory atlas](Kilnway-atlas.html) · [Mine loop and patrol](KILNWAY-PERIMETER.md) · [Campaign and field evidence](KILNWAY-FRONTIER.md) · [Sizing arithmetic](FOUNDRY-SIZING.md) · [Supplied factory tests](KILNWAY-LAB.md) · [Midgame equipment](KILNWAY-MALL.md)

## Deploying the factory

The spider scouts while the starter takes over construction supply. The first recovered port goes to (54,0) to connect the red-circuit pickup. The first two new ports connect the western mining district. Its 20 drill sites feed 32 iron furnaces. A local branch supplies 12 steel furnaces. A separate eight-pair mill supplies the starter steel lane. The [port workshop](kw_portworks.fk) taps it ahead of two furnaces that keep supplying the mall. Preserve the working inserter press until both the replacement press and its circuit supply are built.

The [district compiler](kw_districts.py) handles 19,002 placements across 174 FK modules. Sixteen district files contain 142 modules. The other 32 retain their own completion signals. The four releases cover 18,872 placements. The 130 uranium positions follow their own mining trigger. The [atlas](Kilnway-atlas.html) has an **Early supply only** filter and close views of the port press, western iron and inserter wing. **District order** isolates one of the four groups below. Each choice uses the same module assignments as the compiler.

| Parallel order | Release in the continuous plan |
|---|---|
| Starter mall | Make four iron chests at 90m. Give the pole press its arm and supplies, then order the port press at 93m, stamp the furnace press with the quarry, and order the belt-fed machine shop at 95m. The first AM2s supply drills and robot circuits. Release AM1s at 92m30s to build the other shops. Reuse the spent-cell provider for plates at (13,39) and the copper transfer provider for steel and belts at (−73,71). |
| Western supply | Order both western ports after the red pickup connects. Order the mine and fuel mix from 94m. Open both furnace banks, the belt workshop and the underground press. Feed all 12 steel furnaces from one belt with iron and coal on opposite sides. Use the four-belt [pit junction](kw_steelstart.fk) and two filtered yellow arms at the west tap. Keep coal moving to the starter furnaces. |
| Inserter wing | Order the first 27 feed pieces at 96m and the other 146 at 107m. Add the six-machine wing on fast inserter research. Four poles tie it to the bus port. After the first two ports, send two more sets of parts to the original machine while the new press builds. |
| Mining and machinery | Give the drill press 60 boards first. Connect the starter mines with fewer drills. Release seven more when western iron is built, 40 drills have been made since 1h30, or the clock reaches 116m. Move five plastic coal drills into the utility order. |
| 1. Construction supplies (247) | From 96m, release on west quarry coverage or two new ports, by 102m. Keep the eastern coal pit with its shop power line. Leave the long steel row for the next order. |
| 2. Bus ore feeds (1,205) | From 99m, release both metal supplies after the construction order, three ports, quarry coverage and 78 new furnaces, by 109m. Use the [shorter ore routes](kw_headwater.py) and upgrade the first 12 copper furnaces in place. |
| 3. Power, main workshop and lab feed (713) | After the west feed and arm wing power span are built and 1,650 new belts are made, or by 121m |
| 4. Remaining bus, science, oil, nuclear and flight hardware (16,707) | After utilities, on ten ports and 3,000 new belts made, or by 130m |

The [robot shop](kw_hatchery.py) retains four frame machines and both finishers. A dedicated circuit feed serves the robots and returns surplus through the starter. The [equipment shop](kw_ignition_kit.py) uses the existing pole and storage bin beside the drill assembler. It makes chemical plants, pumpjacks, tanks and refineries while the outer districts build.

The clocks cap the lead given to construction supply. FK counts all production since the map started. The 1h30 opening already includes 3,574 belts, 47 stone furnaces, 34 drills, 27 long arms and 22 AM2s. The ore order uses 125 lifetime stone furnaces. For the belt orders, use 5,224 and 6,574 as the lifetime counts. The early district can still be building when the next one starts. Uranium extraction, attacks, the perimeter and orbital orders have their own prerequisites.

* Edit the operating schedule in [kilnway-open.plan](kilnway-open.plan). Keep the same map in [kilnway.plan](kilnway.plan), which doubles as the component placement list and reference schedule. Use `--plan kilnway.plan` for a reference replay.
* Change an individual module in its own FK source and regenerate its layout. [kw_districts.py](kw_districts.py) uses FK placement, local names and copper links to rebuild the district files. `ZONES` assigns modules to districts. `INDIVIDUAL` keeps the completion signal for actions like replacing a live belt or delivering to one building.
* Run `python -B kw_districts.py --build --orders` after changing placements or a component. Copy the marked district block into the matching region of the operating plan if it changed. Adjust `WAVES` to change priority. The compiler assigns external power links to the later endpoint. Running without `--build` checks the disk layouts, the deployment list and power links. Both schedules use the same surface geometry. The atlas retains the original module names.
* Use `made` for cumulative production across the force and `finished` for a specific machine. Use `have` to check inventory for a small physical change while the factory builds. FK subtracts the entire outstanding bill from `free`. Keep that reservation for mine waves so the same mines cannot fund simultaneous attacks.

## Work in parallel

* Build a whole production chain in each revision. Put ore, smelting, materials, assembly and delivery on independent tracks. Order physical expansion while the research queue runs. Give each branch the prerequisites it consumes. Use `done` when the order is sufficient and `built` when an operation needs the installed equipment.
* Put construction capacity online first. Keep independent producers for belts, undergrounds, splitters, arms, AM2s, drills, poles, furnaces, ports and robots. Cap construction stock by item. When jobs pile up, read production, available stock and open orders together. Check input belts, electricity and a blocked arm before assigning another machine.
* Reserve the eastbound spine for high-volume materials. Bring new smelting lines into the spine or directly into a large consumer. Keep gears, sticks, cable, rails and other local intermediates inside the factory that uses them. Let the mall output go straight to the robot network.
* Run research, reactor supply, flight hardware, territorial expansion and bot production concurrently. Concentrate the first mines at each nest. Build the perimeter across cleared land. Use the spider to extend the resource survey in the same run.
* Judge work by what gets installed, what the machines produce and what reaches the next consumer. Deal with a systemic constraint across all consumers. Spend simulation time on answering a concrete question while the next designs compile.

## Edit and check

Work from C:/fk/ember with PYTHONPATH=C:/fk. The Python builders create FK source, literal geometry and compiled layouts. Change the generator and regenerate its outputs together. Reuse the local coordinates and named connections in [the smelter](kw_eastmill_cell.fk), [the frame line](kw_air12.fk) and [the paired purple line](kw_violet12.fk).

```powershell
python -B -m fk sim play kilnway-open.plan --check
python -B kw_districts.py
python -B kw_infill.py
python -B kw_steelstart.py
python -B kw_westmill.py --check
python -B kw_westcoal.py
python -B kw_techfeed_check.py
python -B kw_crates.py
python -B kw_boxstart.py
python -B kw_machinefeed.py
python -B kw_redpower.py
python -B kw_turbinepair.py
python -B kw_flightready.py
python -B kw_westbelts.py
python -B kw_polefeed.py
python -B kw_casefeed.py
python -B kw_redstock.py
python -B kw_lakeside.py
python -B kw_flightstores.py
python -B kw_cargo.py
python -B kw_check.py
python -B kw_stores_checks.py
python -B kw_amspur.py
python -B kw_relayworks.py --check
python -B kw_headwater.py
python -B kw_hatchery.py
python -B kw_ignition_kit.py
python -B kw_ignition.py
python -B kw_flightpath_check.py
python -B kw_approach_test.py
python -B kw_scholar_check.py
python -B kw_supplement_check.py
python -B kw_rim_test.py
python -B kw_dozen_test.py
python -B kw_cast_test.py
python -B kw_flightstores_test.py
python -B kw_lakeside_test.py
python -B kw_orbit_test.py
python -B kw_atlas12.py
```

The checks cover scheduling, placement, power, belt paths, research and lab feeds. The supplied tests cover the gate, perimeter, science, steel, ship stores, nuclear station and orbital flight. The final command refreshes the atlas directly from the FK stamps and spider survey. The atlas shows planned placements including replacements and temporary attacks. Use [the observation runner](kw_window.py) to change just the end time on a separate copy. The original plan stays at four hours. The first two commands compare 20 minutes from the same start. The third starts a bounded replay and keeps a copy of the exact input beside its record. Give each new run a fresh name.

```powershell
python -B kw_window.py kw_expansion132 kw_fuelmain110 kw_supplyline110 --end 110 --fronts
python -B kw_acceptance.py kw_supplyline110 kw_expansion132
python -B kw_acceptance.py kw_span124 kw_foundries124 --end 124
python -B kw_window.py kw_span124 kw_foundries124 --end 124 --fronts
python -B kw_acceptance.py kw_harvest118 kw_encore118 --end 118
python -B kw_acceptance.py kw_fuel112 --end 112
python -B kw_window.py kw_harvest118 kw_encore118 --start 90 --end 118 --fronts
python -B kw_window.py kw_fuel112 --end 112 --fronts
python -B kw_window.py --play kw_check_defense --end 108 --workshops
```

The runner preserves FK's exit status. Compare the recorded tick against the requested horizon and inspect errors in the log. FK also lists unfinished later orders when it reaches a short observation horizon.

## Reading the field

Use **View** in the [atlas](Kilnway-atlas.html) to compare the construction plan with timestamped campaign surveys. In **All districts**, blue shows accepted orders and mint shows sites confirmed built at least once. In a single survey, mint marks standing equipment, amber marks ghosts and dim shapes have no confirmation. [kw_acceptance.py](kw_acceptance.py) compares distinct new sites by position and entity type. An accepted stamp can contain structures still waiting for their first builder. A completed FK stamp or a matching survey confirms construction.

1. Run `python -B kw_window.py RECORD --starter --fronts` for the latest complete survey of each construction order. Each row compares standing buildings with the exact items ordered in that replay. A partial map read never replaces a larger survey. Check the timestamps before comparing distant sites.
2. The starter report lists the core stamps and inspects the original lab belt for stray construction parts. Check the two copper junctions, the underground crossing and the western inserter line together. Read the production differences over the window and the installed count at both ends. Check the main grid's `met` ratio and the number of idle builders. FK counts jobs beyond construction range separately from jobs in range waiting for robots. Material shortages can overlap both.
3. Use `--workshops` to locate full machine outputs and outstanding ingredient deliveries. The report uses the most recent survey that covered each site. A requested delivery is an order, so check the inventory in the atlas before counting any of it as on hand.
4. Pair the fix with additional consumers, territory and supply. Check the changed modules together and commit the plan, generators, compiled layouts and concise observations locally.

The construction range overlay uses planned ports on the plan and only observed ports on an individual survey. A weakly powered port has an orange outline. Use the cumulative orders view for the actual range alert count at the end of a replay. Run `python -B kw_look_test.py` for paused-tick, heading, multi-surface and failed-command parity checks against FK.

The earlier opening plans through kilnway_o are preserved at `a2cd3d6`. The earlier field record with three pack machines per colour is reproducible from `3a4d285`. The current design uses twelve per colour. Use the current generators for capacity decisions.
