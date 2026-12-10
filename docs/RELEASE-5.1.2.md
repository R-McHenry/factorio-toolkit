# 5.1.2: single machines, Stacks and Buses turn with their own frame (2026-12-09)

Step 4 of the isotropy migration (`assessment-20261208/ISOTROPY-AUDIT.md`, rules 3, 8, 9, 10 and
11).

**This release changes what three kinds of source mean.** Run `fk migrate-frames` on a game
folder before building it with 5.1.2. It rewrites the source so the map stands still, and checks
that it does.

## What reads differently

| what | before 5.1.2 | now |
|---|---|---|
| a single machine at rot 1, 2 or 3 (Chest, Pump, inserter, offshore pump, combinator) | `@(x, y, rot r)`: its turned footprint's top-left tile at (x, y) | turned about its origin like any instance: the top-left corner of its footprint facing north is at (x, y). `p = Pump @(4, 0, rot 1)` covers tiles 2,0 and 3,0 |
| a Stack whose cells grow north or west (every library cell) | cell 0 farthest out, so the Stack kept to +x,+y of its origin | the head, else cell 0, at the origin; the cells grow from there toward the FAR edge, so raising `n` never moves the first cell |
| a Bus's `load=`/`tap=` letters | compass sides of the frame the bus stands in (`e`/`w` for a bus at rot 1 or 3) | the bus's own sides: `s` its right (south at rot 0), `n` its left, at any rot |

A Bus's connection list now places its staircases beside siblings at any rot, in the bus's own
frame. Before, it did so only for a bus running east or south.

Nothing else moves: hints at rot 0, sealed modules, rows, Literals and Stacks that grow south or
east read as before.

## `fk migrate-frames`

```
fk migrate-frames GAME_FOLDER            # every .fk in it, read together; shows the rewrites
fk migrate-frames GAME_FOLDER --write    # writes them
fk migrate-frames FILE.fk [FILE.fk ...]  # or named files
```

- **What it does:**
  - reads the design the old way;
  - rewrites each moved hint (a single machine's `@(x, y, rot r)`, a north or west Stack's
    `@(x, y)`) and each Bus's letters on its own line, in its own file;
  - builds every file both ways (paper: elaborate and place) and compares every entity and
    every instance box.
- **What it prints:** `check: still: the N entities and M instance boxes lie where they lay` per
  file. A file that moved says `check: MOVED ...` and the command exits 1.
- **Libraries:** a file of modules only is read by placing each module whose parameters all have
  defaults.
- **Modules that need parameters:** each turned instance or Stack inside one is read alone, its
  own line placed beside the library. The parameters it takes from the module (`plate=$plate`)
  stand in or are left out, since they don't move it, and its rewrite says `read alone`. One whose
  `n`, `cell` or `head` is a parameter is migrated with the design that places the module.
- **Run it once.** Every file it changes ends with
  `# fk 5.1 frames: hints as 5.1 reads them (fk migrate-frames)`. A second run refuses any file
  that carries the line.
- **What it can't keep still:** a connection-list Bus at rot 2 (its staircases change sides).
  The run names it, and none exists in exp10 or the shipped examples.

**exp10** (`C:\fk-exp\exp10\game`, read on a copy): 6 rewrites in 3 files, and every file's
check says still.

```
cells.fk:64 SmeltColumn.s: @(3, 0) -> @(3, 6) (a Stack growing n grows from its origin; read alone)
cells.fk:148 m7/labs: @(3, 0) -> @(3, 15) (a Stack growing n grows from its origin)
routing.fk:25 InlinePump.pm: @(0, 0, rot 2) -> @(1, 2, rot 2) (a single machine turns about its origin; read alone)
world.fk:181 world/osp: @(975, 962, rot 3) -> @(975, 963, rot 3) (a single machine turns about its origin)
world.fk:218 world/labA: @(1050, 1118) -> @(1050, 1142) (a Stack growing n grows from its origin)
world.fk:219 world/labB: @(1044, 1118) -> @(1044, 1142) (a Stack growing n grows from its origin)
nauvis.fk: check: still: the 316 entities and 319 instance boxes lie where they lay
```

No design of exp10 places `SmeltColumn` or `InlinePump`, so no build checks those two
rewrites. Each Stack moves by (n - 1) cells and the pump by its footprint turned.

Run it once on the game folder, and on any other folder of designs (exp10's `lab\`), with the
build stopped. Committed `.fkp` entity lines, port records and held nets don't move.

## The toolkit's own sources

- **407 rewrites, every check still:** the examples (`agent/docs/examples`), the kickoff
  template's library (`kickoff/template/game`), the router corpus and the test data. Each folder
  was migrated from its 5.0.23 sources.
- **Inline sources:** the same was done for the sources written inside the tests and in
  `tools/route_bench.py` and `tools/rebuild_check.py`.
- **The tests:** three promises changed, in test_bus (rot 1 letters), test_stacks (cell places)
  and test_origins (a single machine at rot keeps its tile: gone). The grove layout test's
  arithmetic follows the new Stack.
- **`fk layout`** places a Stack whose frame reaches behind its origin (it skipped one), and
  writes its hint back as the origin.
- **`fk check`'s Stack line** gives the origin from the turned frame's own corner, so a turned
  Stack that grows north reads right.

## Measured

- **Unit tests:** 3438 run. The same four fail as on main (test_design, test_flow,
  test_stats_graphs and test_build_speed_2126's `_ladder`).
- **New tests** (`tests/test_vector_readings.py`): a pump turning about its origin, a single
  machine where its frame says, cell 0 at the origin whatever n, the Bus's letters turning with it
  and a side along it refused, and `migrate-frames` keeping an old design still and refusing a
  second run.
- **spec_status:** 0 red.

Isotropy suite (`~` equal cost):

| design | 5.0.23 | 5.1.2 |
|---|---|---|
| single-chest, -pump, -pump-alone (source) | entities, boxes ~cover (each rot) | PASS ~cover (each rot) |
| single-offshore (source) | entities, boxes (each rot) | PASS (each rot) |
| sealed-4 (source) | entities, boxes, ports, routes, cover \| entities, boxes, ports, routes ~cover \| entities, boxes, cover ~routes | cover \| cover \| cover |
| bus4 (source, run alone) | bus refused, 4 nets not routed \| staircases moved \| bus refused | PASS ~cover \| PASS ~routes ~cover \| PASS ~routes ~cover |
| library-lines (source, run alone) | | entities, boxes, ports the same at every rot; rot 3's routes and cover differ as in wrap mode |

The wrap-mode rows are as in 5.1.1. The harness's goal for this step is met: every single
machine, Stack and Bus turned by hand lays what it lays turned as a module. What still differs
is the cover's pole ties (step 5) and the router's own choices.
