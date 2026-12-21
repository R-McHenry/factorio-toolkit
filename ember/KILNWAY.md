# Kilnway | continuous factory plan

Edit [kilnway.plan](kilnway.plan) from **steady50_ninety**. The plan owns the entire clock from 1h30. Change an earlier decision whenever that gives another factory more time to operate. Git preserves designs. The game renders the current design and FK can reuse a matching prefix automatically.

[Interactive factory atlas](Kilnway-atlas.html) · [Campaign and field evidence](KILNWAY-FRONTIER.md) · [Sizing arithmetic](FOUNDRY-SIZING.md) · [Supplied factory tests](KILNWAY-LAB.md) · [Midgame equipment](KILNWAY-MALL.md)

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
python -B kw_dozen_test.py
python -B kw_cast_test.py
python -B kw_atlas12.py
```

The first two commands check the schedule, placement, power and connections. The next two run isolated supplied tests for science and steel. The final command refreshes the seven district views directly from the FK stamps. The atlas shows planned placements including replacements and temporary attacks. In the field, vary the last `end` line in a working copy, keep every later order, and give each trial a unique record under ../.game/ember/plays. Use the last recorded game tick and the order log to distinguish future actions at the horizon from a failed command. Restore the full campaign horizon in the tracked plan.

## Reading the field

1. Read the production differences over the window and the installed count at both ends. Check the main grid's `met` ratio and the number of idle builders.
2. Match ghost debt to the producers and to the inputs in the nearest full site read. Trace the first empty belt or disconnected pipe upstream. Apply that fix where the shortage begins.
3. Pair the fix with additional consumers, territory and supply. Check the changed modules together and commit the plan, generators, compiled layouts and concise observations locally.

The earlier opening plans through kilnway_o are preserved at `a2cd3d6`. The earlier field record with three pack machines per colour is reproducible from `3a4d285`. The current design uses twelve per colour. Use the current generators for capacity decisions.
