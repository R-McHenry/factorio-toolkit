# Hand kinds, `any`, ribbon tunnels and fuels are the build's choice

Where the toolkit makes a choice about the game for the build's author, a missing choice is an
error that lists the options, not a silent default. `tier` works this way (`tier maximize`
without `--allow` stops and names the tiers). Four more choices do too. The toolkit's measures
(rates, `intermittent`, grading) are not game choices and are as they were.

## What fails, and what to write

**1. `hands` without `--allow`.** The step stops the build:

```
hands minimize: allow= is required: the inserter kinds this build may lay as short hands, from
inserter, fast-inserter, bulk-inserter (e.g. allow="inserter,fast-inserter" in a build script,
--allow inserter,fast-inserter in a .fkb or fk command)
```

- **.fkb:** `hands minimize --allow inserter,fast-inserter,bulk-inserter`.
- **Build script:** `b.hands("minimize", allow="inserter,fast-inserter,bulk-inserter")`.
- **`steps.hands(...)` from Python:** `allow=["inserter", "fast-inserter", "bulk-inserter"]`.

The kinds are `fkcore.hands.HANDS`. `maximize` needs the list too: no `hands` mode names a
kind, and `maximize` takes the top of the list, so the list says what the top is. `route --hand
KIND` pins the taps the router lays; it is another step, and `hands` still needs its list for
the rows.

**2. `any` with no stock read.** `inserter=any` (and a row with no `inserter=`), `route --hand
any`, `cover power --pole any` and `floorplan --bridge-power any` choose from the stock read in
`out/avail.json`. In a build with no read, the step stops:

```
hand=any: no stock read (out/avail.json) to choose from: name the hand kind (inserter,
fast-inserter, or another; e.g. inserter=fast-inserter on a row or route --hand fast-inserter),
read the stock (fk avail --save on the game host, or a build's report_bom --stock live), or say
what any takes with no read (unread hand=fast-inserter in a .fkb, b.unread(hand="fast-inserter")
in a build script)
```

`pole=any: ...` names `medium-electric-pole, small-electric-pole` and `cover power --pole` /
`floorplan --bridge-power`. The same holds when a read exists and holds none of the family's
kinds.

The step **`unread`** says what `any` takes with no read:

- **.fkb:** `unread hand=fast-inserter pole=medium-electric-pole`. Wherever the line stands, it
  holds from the first step, as `stop_on` does: a row's `any` is chosen in `place`.
- **Build script:** `b.unread(hand="fast-inserter", pole="medium-electric-pole")` first,
  before `place`.

With a read, `unread` does nothing and its report says so. `unread` runs on every build; it is
never taken from the saved steps, and the steps after it are still saved.

Naming the kind (`route --hand fast-inserter`) pins every tap, so the `hands` step leaves it,
while `any` lets the step lower or raise it. A build that laid a fast inserter and a medium pole
with nothing read keeps that with `unread hand=fast-inserter pole=medium-electric-pole`.

The error is raised inside a build (`script.Build`, `script.run_fkb`, `fk build`). Two cases lay
nothing for the game and take `avail.LIBRARY` (a fast inserter, a medium pole): a library call
outside any build (a unit test calling `expand` or `steps.route`), and `fk check` / `fk rates`
on one file. The choice's note says it is made "outside a build". `avail.DEFAULT` is gone.

**3. `route --ug any` and the tier list.** Ribbon tunnels follow the build's tier list. `--ug
any` (the default) takes the fastest tier of the `tier --allow` list whose undergrounds the
network can build (sixteen of them), else the slowest tier the list allows.

Route reads the list from the script's next `tier` line (a `.fkb`, whose lines are known ahead),
else from a `tier` step that already ran. When neither gives a list, it stops:

```
route --ug any: ribbon tunnels follow the build's tier --allow list, and none is known at route
time (a .fkb's tier line after the route, or a tier step run before it): name the fastest tier
they may take, from yellow, red, blue, turbo (e.g. ug="yellow" in a build script, --ug yellow in a
.fkb or fk command)
```

This stops a build script (Python) whose `tier` step comes after its route, and a `.fkb` with no
`tier` line. Write `--ug yellow` (`ug="yellow"`). `--ug` also takes a list (`--ug yellow,red`),
chosen as `any` chooses from the tier list. `script.to_python` writes a `.fkb`'s `--ug any` as
its tier line's list, so the converted script lays what the `.fkb` lays.

**4. `fuel=` where more than one fuel fits.** Where a burner's fuel categories hold more than
one fuel, `fuel=` is required, and elaborate reports a `malformed` finding:

```
smelt = SmelterRow: fuel= is required: the fuel its stone-furnace burns, from biter-egg, carbon,
coal, jelly, jellynut, jellynut-seed, nuclear-fuel, pentapod-egg, rocket-fuel, solid-fuel,
spoilage, tree-seed, wood, yumako, yumako-mash, yumako-seed (e.g. SmelterRow<..., fuel=coal>)
```

This holds for `SmelterRow` and `SmelterArray` of stone or steel furnaces,
`Machine<entity=stone-furnace|steel-furnace>`, `MinerRow<drill=burner-mining-drill>`, `Boiler`
and `Reactor<machine=heating-tower>`. Where one fuel fits it is not a choice and is taken: a
biochamber burns nutrients, a captive spawner bioflux, a nuclear reactor a uranium fuel cell.
The prelude's `Furnace` says `fuel=coal` itself.

A source that gains `fuel=coal` writes `fuel=coal` on its `inst` line in the `.fkp`. The
instance's signature and every entity row stay as they are.

## Callers changed

Each caller names the choice that lays what it laid before.

- **The template and the default build:** `kickoff/template/game/nauvis.build.fkb` and
  `fkcore/default_build.py` have the `unread` line, `--allow
  inserter,fast-inserter,bulk-inserter` on `hands` and `--ug yellow` on `route`.
  `kickoff/upgrade_run.py` inserts its `hands` line with the list.
- **Library scripts:** `fkcore/alone.py` (a module built alone: `unread`, `--ug yellow`) and
  `fkcore/compact.py` (`unread`; its `route --ug any` follows its `tier --allow
  yellow,red,blue` line).
- **Game folders:** every `games/*/*.build.fkb` has `unread`, and `--ug yellow` where it has no
  `tier` line; `games/redgreen` names its `hands` list. Every `games/*/*.fk` with a burner row
  says `fuel=coal`, and the stored `.fkp` beside it carries `fuel=coal` on that row's `inst`
  line.
- **Examples:** `agent/docs/examples/` (`bus4.fk`, `busbase.fk`, `shared-belt.fk`,
  `smelter-array.fk`, `smelting.fk`, `patch.build.fkb`, `build-ladder.py`, `build-power.py`,
  `build-stages.py`) and EXAMPLES.md.
- **Corpus:** `corpus/smelter-stack/design.fk` says `fuel=coal` (its build stops without it);
  no other entry's design changes. `corpus/smelter-stack/layout.fkp` is byte for byte as
  admitted, so its `inst` line has no `fuel=`.
- **Test data:** `tests/golden/live-*/world.fk` and `world.fkp`, `tests/library/*.fk`,
  `tests/data/bad_sushi.fk`, `tests/data/red_green.fk`.
- **Tools:** `tools/build_cases.py`, `isotropy.py`, `reverse.py`, `laptop_server.py`,
  `route_bench.py`, and `corpus.py`, whose bare hands step names all three kinds.
- **Tests:** the inline scripts and sources of 71 test modules. A script that gains the
  `unread` line counts one more step in its `[k/N]` expectations (`test_build`,
  `test_background`).
- **The script surface:** `tests/data/contract-surface.json` records `Build.unread`.

`tests/golden/steps.json` is retaken. The 55 cases built before and after
(`tools/steps_golden.py snapshot --dump`) keep every exit code, entity count and verdict. The
30 `.fkp` files that differ (bus4, busbase, shared-belt, smelter-array, smelting, nauvis's boot
and main, and the drills, pair_lanes and smelter_cell bench jobs, each in three builds) differ
only by `fuel=coal` on a row's `inst` line.

## Docs

`agent/docs`: TOOLKIT (the `unread` line, `hands --allow`, `--ug`), LANGUAGE (`fuel=`,
`inserter=any`, the row and burner kinds, `--ug any`), BUILDING (hand kinds and fuels are
named) and START (the template's log and the lists).

## Tests

- `test_build.BuildTest.test_hands_without_allow_lists_the_kinds`
- `test_build.BuildTest.test_any_with_no_read_and_no_unread_line_names_the_options`
- `test_build.BuildTest.test_route_ug_any_follows_the_tier_line_or_lists_the_tiers`
- `test_steps.FindingsAreData.test_a_burner_with_several_fuels_names_its_fuel`
- `test_avail.ChooseTest.test_no_read_at_all_is_the_builds_unread_line_or_an_error` and
  `test_ribbons.TunnelTest.test_route_ug_option` hold the library side of 2 and 3.
