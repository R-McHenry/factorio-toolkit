# Router 5.0: the module-level state a build writes

Read on `claude/router50-twinleak` (cut from main `5d9bf03`), 2026-12-06. It feeds plan step 7
("the per-call module globals in `route.py` become one settings object passed down"). Line
numbers are that commit's.

Scope: `fkcore/route.py`, `lanesearch.py`, `steiner.py`, `m2m.py`, `ribbons.py`, `pairs.py`,
and the globals of other modules that these six write or that decide what they lay. Module
constants nothing writes (`_HUBS`, `_NEAR`, `_REPAIRS`, `TAPS_MAX`, `SIZING_RUNGS`, `m2m._RUNS`,
`pairs._JOINS`, ...) are left out; the ones a test or a tool patches are in the last table.

## 1. Set for one build, read by the search

| global | what it holds | written by | restored by | read by |
|---|---|---|---|---|
| `route._HANDS` (135) | the short hand and the short-or-long pair a link is laid with | `route_layout` (4285), when `hand` names another short inserter | `route_layout`, its own inner `finally` (4290) | `route` (taps, direct links, the store key's `settings`), `pairs.lane_job` (231-268), `m2m` (472, 641) |
| `route._M2M` (158) | `route --m2m`: False, True or `"left"` | `route_layout` (4251) | `route_layout` `finally` (4292) | `route` (`_mark_m2m`, the store key's `settings`) |
| `route._PINNED` (1070) | the hand the design pinned (`route --hand inserter`) | `route_layout` (4259) | `route_layout` `finally` (4293) | `route._sizing_hand` |
| `route._HAND_SIZE` (1032) | the force's (hand, bulk hand) sizes | `route_layout` (4256) | `route_layout` `finally` (4293) | `route._sizing_hand`, the carry rate (4271) |
| `route._TAPS` (1026) | {(net, machine): inserters a link wants} | `_route_layout` (4620, from `_sizing`); `m2m.route` (684) takes its own net out for one hub search | `route_layout` `finally` (`_restore_sizing`, since `0ff61c3`); `m2m.route` `finally` (693) | `route` (`_grow_attempts`, `_link_k`, the store key's net parts), `steiner` through the sinks it is handed |
| `route._NEED` (1040) | {(net, machine, in or out): items/s} | `_route_layout` (4620) | `route_layout` `finally` (`_restore_sizing`) | `route._link_k`, `pairs.lane_job` (231, 251) |
| `route._HAND` (1041) | items/s of one sizing hand | `_route_layout` (4620) | `route_layout` `finally` (`_restore_sizing`) | `route._link_k` |
| `route._ARMS` (1046) | Bob's adjustable-inserter vectors, or None | `_route_layout` (4619, `arms.of()`, which reads `avail.snapshot()`) | `route_layout` `finally` (`_restore_sizing`) | `route` (taps, direct links), `jobs()` through `flow`'s keep check |
| `steiner.COSTS` (77), which is `route.COSTS` (the same dict, imported by name at 122) | the search's prices, `carry_name`, `carry_rate`, `ug_open` | `route_layout` (4264, 4272: `--cost` and the carry hand); `route._prices` (a `with` block around single searches) | `route_layout` `finally` (4296: clear and refill from a copy); `_prices.__exit__` | `steiner`, `route`, `m2m`, `ribbons` (413 passes its own `max_ug`), the kernel through the job it is handed |
| `lanesearch.COSTS` (55) | the lane search's copy of the prices, plus `ride` and `hand` | `route_layout` (4266); `route._prices.__enter__` (4377) | `route_layout` `finally` (4298); `_prices.__exit__` | `lanesearch`, `pairs` through it |
| `ribbons._UG` (53) | the underground tiers a ribbon may lay, slowest first | `route_layout` (4250, `ug_tiers(cat, ug)`) | `route_layout` `finally` (4291) | `ribbons` (67-71, 413, 559), the store key's `settings` |
| `fluid_route._LAY` (64) | the pipe and pipe-to-ground names | `route_layout` (4243, in place) | `route_layout` `finally` (4294) | `fluid_route`, the store key's `settings` |
| `fluid_route._STANDING` (69) | standing pipes' join tiles and ends | `route_layout` (4246 or 4249, in place) | `route_layout` `finally` (4295) | `fluid_route` (444), `route`'s fluid key (when any) |
| `steiner._SOFT` (127) | the negotiation's soft ground, {tile: extra cost} | `steiner.soft_ground` (a context manager, 134) entered by `route`'s negotiation | `soft_ground`'s `finally` (139) | `steiner.Grid.__init__` (156) |

What is not covered by a restore:

- `route_layout` sets `fluid_route._LAY`, `_STANDING`, `ribbons._UG`, `_M2M`, `_HAND_SIZE`,
  `_PINNED`, `COSTS` and `lanesearch.COSTS` at 4243-4272, **before** its `try:` at 4273. An
  exception in between (`ug_tiers` on an unknown tier word, `lanes.inserter_rate` for the carry
  hand) leaves what was already set. Not seen in a test; read from the code.
- `m2m.route` swaps `route._TAPS` for a filtered copy around its hub search (684-693). It is
  nested inside a `route_layout`, so the outer restore covers it, but two writers of one global
  is the shape step 7 removes.

## 2. Caches and "last call" records

| global | what it holds | written by | restored by | note |
|---|---|---|---|---|
| `route._ENDS` (705) | [the jobs dict first indexed, {tile: nets that end there}] | `_ends_index` (727) on a jobs dict it has not seen | nobody; replaced when a dict more than 6 jobs apart comes | keyed by the dict's identity, else by "at most 6 jobs differ": a later build whose jobs dict has nearly the same length and shares no job reads as "all changed" and rebuilds, so it is safe, but it keeps the last build's jobs alive |
| `route._NEG_LAST` (4593) | the last negotiation's numbers (rounds, settled, routed, failed, why) | the negotiation (4583) | nobody | nothing in `fkcore`, `tools` or `tests` reads it now; it says nothing about which build |
| `route._progress_at` (183), `_progress_net` (186) | when the last progress line was said; the net routing now | `route._progress`; `flow`'s route step (1578-1579) resets both | nobody (reset at the next route step) | only read when `PROGRESS` is set |
| `route.PROGRESS` (181) | the callable progress lines go to | `flow`'s route step (1580) | the same step's `finally` (1625) | |
| `cat._route_ground_memo` (`route._ent_ground`, 653) | {(name, x, y, dir, ug): tiles, fronts, hand tiles} on the Catalog object | every ground build | nobody; lives as long as the Catalog | grows with every entity value ever seen in the process (a long-lived `fk lab` process keeps every build's); the value depends only on the key and the catalog, so it cannot give a wrong answer |
| `grid._native` (`steiner._native_grid`, 906-913) | the kernel's copy of one Grid | first native search on a Grid | dies with the Grid | per object, not process-wide |
| `lanesearch._MOVES` (279) | the physics table as the lane search indexes it | `_moves_of()` on first use | never (a constant of the build) | filled once from `lanephys.table()` |
| `m2m._SIDE` (120) | {(heading, lane): the side an inserter stands on} | `_drop_side` on first use of a key | never | pure function of `lanephys` |

## 3. Outside the six files, deciding what they lay

| state | what it holds | written by | restored by | read by |
|---|---|---|---|---|
| `avail._snapshot`, `avail._notes` | what the game can build now (the last stock read) and the notes of choices made | `flow._run` (3644, `avail.use(root)`: every build); `avail.save` / `install` (`report_bom --stock live`, `fk avail`) | **5.0, this branch:** `flow.run` puts the caller's `_snapshot` back on return (before, nobody: it stayed as the last build's). `_notes` is emptied by `avail.drain` at each step of a build (`flow._run`, 3760) and is not put back | `route._sizing_hand` (1083), `arms.of()` (so `_ARMS`), `expand` (`inserter=any`), `flow` (`--hand any`, `--ug any`, the store's `locked`), `power` |
| `<design folder>/out/frames.json` (`hull.record`) | each sealed unit's achieved hull, stamped with the unit's inside | `_route_layout` (5574) when the build has a store | the next build with a store writes it again | `expand.own_frame`, `frame_shape_of`, so `seal_checks` and placement. The hull a build reads is the last build's (`Resolver`, read once per Flat). **5.0, this branch:** `seal_checks` judges a unit's own carriers by its claim, not that hull; a Flat whose design is not a file on disk (text parsed as `t.fk`) reads and writes none; before, it used `out/frames.json` under the process's working directory |
| `hull._FILES` | frames.json and territories.json by path, with mtime and size | `hull._read_json` | dropped when the file changes or is written | `hull.Resolver` |
| `elaborate._PRELUDES` | a parsed prelude by path and mtime | `elaborate` | re-read when the mtime changes | every elaborate |
| `fkp._net_names`, `fkp._natural_key` (`lru_cache`) | parsed net names and sort keys | first use | never | pure functions of their argument |
| `os.environ` `FK_NATIVE`, `FK_NEGOTIATE`, `FK_LANE_HUB` | kernel on, off or checked; negotiation on; the lane hub off | the caller's shell (`FK_LANE_HUB` is read once at import into `route.LANE_HUB`, 1715) | n/a | `route` (1333, 1392, 1916, 4406), `lanesearch` (1524, 1594), `steiner` (886, 1036, 1443) |

## 4. Knobs a test or a tool patches

| global | patched by | restored by |
|---|---|---|
| `route.WALK_BUDGET` (2172), `route._route_in` | `tests/test_build_speed_2126.py` (67) | the test's `finally` (71) |
| `route._HAND_SIZE` | `tests/test_hand_sizing.py` (107) | the test's cleanup |
| `route.LEVEL_SECONDS` (333) | `tests/test_levels.py` (150, `mock.patch.object`) | the patch |
| `compiled.ROUTER` | `tests/test_compile_once.py` (one test) | the test's `finally` |
| `route.GROUP_BUDGET`, `GROUP_MAX` (149-150) | nobody now: `route_layout`'s `group_budget` and `group_max` arguments carry them | n/a |

## 5. What step 7's settings object has to carry

One object made by `route_layout` and passed down would hold: the hands (`_HANDS`, `_PINNED`,
`_HAND_SIZE`, `_ARMS`), the sizing (`_TAPS`, `_NEED`, `_HAND`), the prices (both `COSTS` dicts),
`_M2M`, the ribbon tiers (`ribbons._UG`), the pipe names and standing pipes (`fluid_route._LAY`,
`_STANDING`), the soft ground (`steiner._SOFT`) and the availability snapshot the hands are
chosen from (`avail._snapshot`, which today reaches the router as a global of another module).
The store key's `settings` part (`_route_layout`, 5201) is already most of that list written as
a tuple, which is the evidence that these are one object: `(_HANDS, ribbons._UG,
fluid_route._LAY, _M2M, price_part())`. The sizing enters the key apart: a `sizing` part
(`unit_parts`, 3992) that is there only when a link wants more than one inserter, which is how
the leaked snapshot gave `test_compile_once`'s module another key (`fa51e5c5` in place of
`1c2813e0`).

The two leaks found on the way (`0ff61c3`: the sizing; this branch: the availability snapshot)
were both a global one function set and another function's `finally` was expected to put back.
