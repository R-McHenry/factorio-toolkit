# Kilnway | continuous factory plan

Edit [kilnway.plan](kilnway.plan) from **steady50_ninety**. The plan owns the entire clock from 1h30. Change an earlier decision whenever that gives another factory more time to operate. Git preserves designs. The game renders the current design and FK can reuse a matching prefix automatically.

[Interactive factory atlas](Kilnway-atlas.html) · [Mine loop and patrol](KILNWAY-PERIMETER.md) · [Campaign and field evidence](KILNWAY-FRONTIER.md) · [Sizing arithmetic](FOUNDRY-SIZING.md) · [Supplied factory tests](KILNWAY-LAB.md) · [Midgame equipment](KILNWAY-MALL.md)

## Work in parallel

* Build a whole production chain in each revision. Put ore, smelting, materials, assembly and delivery on independent tracks. Order physical expansion while the research queue runs. Give each branch the prerequisites it consumes. Use `done` when the order is sufficient and `built` when an operation needs the installed equipment.
* Put construction capacity online first. Keep independent producers for belts, undergrounds, splitters, arms, AM2s, drills, poles, furnaces, ports and robots. Cap construction stock by item. When jobs pile up, read production, available stock and open orders together. Check input belts, electricity and a blocked arm before assigning another machine.
* Reserve the eastbound spine for high-volume materials. Bring new smelting lines into the spine or directly into a large consumer. Keep gears, sticks, cable, rails and other local intermediates inside the factory that uses them. Let the mall output go straight to the robot network.
* Run research, reactor supply, flight hardware, territorial expansion and bot production concurrently. Concentrate the first mines at each nest. Build the perimeter across cleared land. Use the spider to extend the resource survey in the same run.
* Judge work by what gets installed, what the machines produce and what reaches the next consumer. Deal with a systemic constraint across all consumers. Spend simulation time on answering a concrete question while the next designs compile.

## Edit and check

Work from C:/fk/ember with PYTHONPATH=C:/fk. The Python builders create FK source, literal geometry and compiled layouts. Change the generator and regenerate its outputs together. Reuse the local coordinates and named connections in [the smelter](kw_eastmill_cell.fk), [the frame line](kw_air12.fk) and [the paired purple line](kw_violet12.fk).

```powershell
python -B -m fk sim play kilnway.plan --check
python -B kw_check.py
python -B kw_stores_checks.py
python -B kw_flightpath_check.py
python -B kw_approach_test.py
python -B kw_scholar_check.py
python -B kw_supplement_check.py
python -B kw_rim_test.py
python -B kw_dozen_test.py
python -B kw_cast_test.py
python -B kw_atlas12.py
```

The checks cover scheduling, placement, power, belt paths, research and lab feeds. The supplied tests cover the gate, perimeter, science and steel. The final command refreshes the atlas directly from the FK stamps and spider survey. The atlas shows planned placements including replacements and temporary attacks. Use [the observation runner](kw_window.py) to change just the end time on a separate copy. The original plan stays at four hours. The first command compares the same 15 minutes of three openings. The second starts a bounded replay and keeps a copy of the exact input beside its record. Give each new run a fresh name.

```powershell
python -B kw_window.py kw_lift105 kw_pilot105 kw_guarded105 --start 90 --end 105 --fronts
python -B kw_window.py --play kw_check_defense --end 108 --workshops
```

The runner preserves FK's exit status. Compare the recorded tick against the requested horizon and inspect errors in the log. FK also lists unfinished later orders when it reaches a short observation horizon.

## Reading the field

Use **View** in the [atlas](Kilnway-atlas.html) to compare the construction plan with timestamped campaign surveys. Mint marks standing equipment and amber marks ghosts. Dim shapes have no confirmation in that survey.

1. Run `python -B kw_window.py RECORD --fronts` for the latest complete survey of each construction order. Each row compares standing buildings with the exact items ordered in that replay. A partial map read never replaces a larger survey. Check the timestamps before comparing distant sites.
2. Read the production differences over the window and the installed count at both ends. Check the main grid's `met` ratio and the number of idle builders.
3. Use `--workshops` to locate full machine outputs and outstanding ingredient deliveries. The report uses the most recent survey that covered each site. A requested delivery is an order, so check the inventory in the atlas before counting any of it as on hand.
4. Pair the fix with additional consumers, territory and supply. Check the changed modules together and commit the plan, generators, compiled layouts and concise observations locally.

The earlier opening plans through kilnway_o are preserved at `a2cd3d6`. The earlier field record with three pack machines per colour is reproducible from `3a4d285`. The current design uses twelve per colour. Use the current generators for capacity decisions.
