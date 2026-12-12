# Retire .fkb: a build is a Python script, its options are values (unreleased, branch claude/retire-fkb-1f40c1)

SPEC part 10 says a build script is Python that imports the toolkit (B1) and each step is a
function from documented data to documented data (B7, B8). Under that the engine was still the
`.fkb` line format: every step method of `script.Build` turned its keywords back into `--key
value` words and the step parsed them as strings, the build's values lived on the `Build`
object, and a player got Python only through `fk script`. In play that cost: a run played on
`.fkb` could not reach the calls that were Python-only and wrote its own script shelling out to
`fk build`; new features kept landing as line options; a Python script could not pass a real
value into a step; two template options (`place --keep pinned`, `run_models --stale`) did
nothing, unnoticed.

Now the Python script is the only build.

**Changed, and what to write**

- **A build script is plain Python** (`fkcore.build`). It calls step functions and holds what
  they return: `d = read_surface(game, "nauvis")`, `d = place(d)`, `d = route(d, only="stale")`.
  Each step returns new step data (`build.Draft`: the netlists, layouts, ask tables, verdict,
  findings so far, and the step's own result, report and findings) and never changes what it
  was given, so a script may hold candidates and pass on the one it chooses (SPEC B12, B13,
  B19).
- **Options are Python values**: `hands(d, "minimize", allow=["inserter", "fast-inserter"])`,
  `place(d, overlap=[("a", "b")])`, `route(d, again=["coal"], area=(0, 0, 40, 40),
  cost={"belt": 2})`. A misspelt or retired option is the call's `TypeError`; a value a step
  does not take is a `StepError` naming what it takes (B16). No step parses option words: the
  judge's caps are values too (`steps.Cap`), read in a net's `why` as `route(hand='inserter')`,
  `hands(allow=['inserter'])`, `tier(allow=['yellow'])`.
- **`fk build SCRIPT.py [--fresh] [-- ARGS]`** runs the script as `python SCRIPT.py GAME
  [--fresh] ARGS` would, with a run context around it (`fkcore.buildrun`, SPEC B20, B21): each
  step's result saved as it returns and taken again when its inputs are as they were (B17, U3),
  a summary line and a report for every step, a stop request taken before a step and between
  nets (B6), each patch that misses and every finding reported (B14, B15, B10), and the build's
  last line the verdict, the last result judged when the script called no judge (J5). The
  context holds no build data; a script run with plain `python` gets the same results and
  nothing is saved or said.
- **The default build** (`fkcore\default_build.py`, 51 lines) and the kickoff template's
  `game\nauvis.build.py` (a copy of it) are such scripts. Every shipped game's script is a
  `<surface>.build.py`.
- **Patches are calls placed after the step they follow**: `d = patch(d, fn, after="route",
  module="main/belts", at=(0, 2), kind="inserter")`. A patch that finds nothing, finds another
  kind, or stands after another step than it names is a `patch` finding by name, every build.
- **The game is not the script's** (B2, B3). A build reads no game; `diff`, `apply` and the
  live stock are the commands `fk diff` (`--stock`), `fk apply`, and `fk apply --diff-first`
  (the diff, the live stock, the paste of what is stale; a hand edit holds it unless `--yes`).
  `fk alone` and `fk lab` build their workspace's script, then paste and diff with those steps
  (`togame.lines`).
- **`fk route NET`** drops each named net's route (`fk unroute`) and builds; in a script,
  `route(d, again=["NET"])`.

**Gone, with the line to write instead**

| gone | write |
|---|---|
| a `.fkb` file | a Python build script: copy `fkcore\default_build.py` beside the source as `<surface>.build.py`. `fk build X.fkb` (and the run's `fk build` with only a `.fkb` in `game\`) refuses with one line saying so |
| `fk build --with 'route --effort high'` | `route(d, effort="high")` in the script |
| `fk build --reroute NET` | `route(d, again=["NET"])` in the script, or `fk route NET` |
| `fk build SCRIPT --with 'route --compile M'`, `fk compile` | `route_compile(d, "M")` in a script |
| `route --try X,Y:X,Y` | `route_try(d, (x, y), (x, y))`: its report is the answer |
| `fk to-python`, `fk script` | nothing: the script is Python already |
| `fk apply --script`, `fk diff --script`, a script's `GAME` or `diff`/`apply` lines | `fk diff [--stock]`, `fk apply [--diff-first]` |
| `later:` | `report_rates(d, later=True)` |
| `stop_on CODE` anywhere | `d = stop_on(d, "CODE")` after `read_surface` (from that step on) |
| `unread hand=X pole=Y` | `read_surface(game, "S", unread={"hand": "X", "pole": "Y"})` |
| `fk alone/lab --with ...` | the workspace's (or the source's own) `<surface>.build.py` |
| `script.Build`, `script.run`, `run_fkb`, `calls`, `to_python`, `write_python`, `fkcore.fkb` | `fkcore.build` steps; `buildrun.run(path)`, `buildrun.call(fn, root)` |

**What a run on `.fkb` writes instead**

A run whose `game\` holds `nauvis.build.fkb` and no `.py`: its `fk build` stops with `fk:
nauvis.build.fkb is a .fkb, which is no build script any more: write game\nauvis.build.py, a
Python build script (copy .toolkit\fkcore\default_build.py and change it; docs\TOOLKIT.md, "The
build script")`. Copy the default build and carry the `.fkb`'s lines over by the table in
`docs\STEP-DATA.md` ("A build as a script"). The template's, before and after:

```
# nauvis.build.fkb (before)
unread          hand=fast-inserter pole=medium-electric-pole
read_surface    nauvis
read_terrain    map
run_models
elaborate
size
report_rates
asks
place
route           --only stale --retry-failed changed --failed keep --effort normal --hand any --ug yellow
hands           minimize --allow inserter,fast-inserter,bulk-inserter
tier            minimize --allow yellow
judge
cover robots logistic
cover power     --pole any
floorplan
report_checks
write_layout
stop_on         malformed
later:
report_rates
```

```python
# nauvis.build.py (after; its docstring and comments left out here)
import os
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game, fresh=False):
    d = read_surface(game, "nauvis", fresh=fresh,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "map")
    d = run_models(d)
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = asks(d)
    d = place(d)
    d = stock(d, "before_route")
    d = route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
              hand="any", ug="yellow")
    d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "minimize", allow=["yellow"])
    d = judge(d)
    d = cover_robots(d, "logistic")
    d = cover_power(d, pole="any")
    d = stock(d, "after_cover")
    d = floorplan(d)
    d = checks(d)
    d = write_layout(d)
    report_rates(d, later=True)
    return d


if __name__ == "__main__":
    game = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    build(game, fresh="--fresh" in sys.argv[2:])
```

`stop_on malformed` has no line: `malformed` always stops. The stock lines the `.fkb` reader put
before the route and after the last layout step are the two `stock` calls. `--fresh` reaches the
script as its argument and the script passes it to `read_surface`.

**What stayed the same**

- The golden: `python tools/steps_golden.py check` builds 55 cases three times each (first,
  second on the first's history, fresh) and every `.fkp` file and verdict line is as
  `tests\golden\steps.json` has it (`identical`).
- The report files keep their names (`out\route.txt`, `out\report_checks.txt`); their first
  line names the call (`# route(only='stale', ...)   (step 10 of nauvis.build.py)`) and the
  summary line is `[10] route(...)  ...`.
- A build that stops marks the reports an earlier build left for the steps it did not reach
  `not run` (the `.fkb` runner, which knew the script's lines ahead, wrote a `not run` report
  for every later line, even one no build had written).

**Decided here, and why**

- **Game lines are commands, not calls in the script** (B2: a script never reads or writes a
  game; B3: applying is a separate command). `fk apply --diff-first` is the diff, the live stock
  and the paste on one read, as the template's game lines were.
- **A patch is a call** placed after its step, naming the step (`after=`), not a registration on
  the run context: B14 reads "script code placed after a named step", and a call keeps the
  context free of the build's data.
- **What the run context keys by**: a step's result carries a content key made from its input's
  key and its options (a layout by its `.fkp` text, a function by its source). A draft the
  script changes with `dataclasses.replace` has no key, and the steps it feeds run every build
  (the steps before are still taken); `take` is the keyed way to put the script's own layouts
  in. The route step's result is keyed by what it laid as well, since it reads net files that
  are not in its key.
- **The closing judge reads the last result back from the store** (results with no content key
  are kept too, the last few), so the context holds no layout.
- **`--fresh`** is the script's argument: the default build passes it to `read_surface`. A script
  of its own that ignores it builds as it says.
