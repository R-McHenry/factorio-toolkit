# 5.0.14: settings-only pastes for trigger switches (2026-12-09)

A staged play's recipe, request and cap switches can fire as triggers, without waiting behind
unrelated stage gates (exp10: logistic science was done at about 0:28, and the green switch waited
until 0:42).

```
on g1 when researched:logistic-science-pack do paste st/g1.fkp @0,0 as base settings-only
```

- **What it writes:** `paste FILE @X,Y as NAME settings-only` (in a play, a trigger, or
  `fk sim ... paste`) changes only rows of FILE that stand as placement NAME pasted them. Its
  settings are recipe, requests and chest limit, logistic and `if` conditions, filters, and `cb.` /
  `bp.`. Circuit wires between standing rows are added where missing, never cut, never copper.
- **What it never does:** place, order out, upgrade, re-lay or turn anything. A row that doesn't
  stand, or stands turned, `dnp`, or as another placement's, is skipped and named. Any ghost or
  deconstruction mark the game made anyway is taken back and reported.
- **Records:** the placement record is unchanged, and a later cumulative paste of NAME diffs as
  before.
- **Building the file:** `stage.settings_of(layout, keys)` gives the rows of some makers, plus their
  wires, to save as the settings file.
- **A cumulative paste writes its file's settings back.** Stage files after a switch should carry
  the new settings.
- **Recipe swaps:** a recipe swapped here leaves the input hands as they stand (5.0.10).

Live check (`fk sim` from exp10's start.zip):
- the trigger fired on research and wrote 3 settings;
- it skipped a row that didn't stand, and changed nothing else;
- the next stage paste placed only its new ghost, wrote nothing and ordered nothing out.

Tests: test_settings_only (10). Passing: test_sim, test_apply, test_paste, test_ghost_wires,
test_examples_docs, test_contract, test_stage_cut. router_tests: 861 of 861 on the branch.
