# Kilnway | continuous factory plan

Edit [kilnway-open.plan](kilnway-open.plan) from **steady50_ninety**. The plan owns the entire clock from 1h30. Change an earlier decision whenever that gives another factory more time to operate. Git preserves designs. The game renders the current design and FK can reuse a matching prefix automatically.

[Interactive factory atlas](Kilnway-atlas.html) · [Mine loop and patrol](KILNWAY-PERIMETER.md) · [Campaign and field evidence](KILNWAY-FRONTIER.md) · [Sizing arithmetic](FOUNDRY-SIZING.md) · [Supplied factory tests](KILNWAY-LAB.md) · [Midgame equipment](KILNWAY-MALL.md)

## Deploying the factory

The spider scouts before the single 1h36m release. That block contains 14 FK districts and 25 independently addressable components. It orders east and west resources, the smelting rows, both halves of the bus, the mall, science, oil, nuclear supply and ground launch hardware. Only the uranium mine in this set waits for its mining technology. The robots can build wherever material and coverage coincide. Attacks, the mine loop and the orbital stages retain their own orders.

* Edit the operating schedule in [kilnway-open.plan](kilnway-open.plan). Keep the same map in [kilnway.plan](kilnway.plan), which doubles as the component placement list and reference schedule. Use `--plan kilnway.plan` for a reference replay.
* Change an individual module in its own FK source and regenerate its layout. [kw_districts.py](kw_districts.py) uses FK placement, local names and copper links to rebuild the district files. `ZONES` assigns modules to districts. `INDIVIDUAL` keeps the completion signal for actions like replacing a live belt or delivering to one building.
* Run `python -B kw_districts.py --build` after changing placements or a component. Running without `--build` checks the disk layouts, the deployment list and power links. Both schedules use the same surface geometry. The atlas retains the original module names.
* Use `have` to check inventory for a small physical change while the factory builds. FK subtracts the entire outstanding bill from `free`. Keep that reservation for mine waves so the same mines cannot fund simultaneous attacks.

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
python -B kw_lakeside.py
python -B kw_flightstores.py
python -B kw_cargo.py
python -B kw_check.py
python -B kw_stores_checks.py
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

The checks cover scheduling, placement, power, belt paths, research and lab feeds. The supplied tests cover the gate, perimeter, science, steel, ship stores, nuclear station and orbital flight. The final command refreshes the atlas directly from the FK stamps and spider survey. The atlas shows planned placements including replacements and temporary attacks. Use [the observation runner](kw_window.py) to change just the end time on a separate copy. The original plan stays at four hours. The first two commands compare 10 minutes from the same start. The third starts a bounded replay and keeps a copy of the exact input beside its record. Give each new run a fresh name.

```powershell
python -B kw_acceptance.py kw_cleanhand100 kw_reach110 --end 100
python -B kw_window.py kw_cleanhand100 kw_reach110 --start 90 --end 100 --fronts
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
