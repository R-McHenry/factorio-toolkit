# Dream Factorio: the prototype (branch `claude/dream-prototype`, 2026-12-09)

Rory, 2026-12-09: a version of the game with the game removed. Agents play the same kind of
plan; geography and discrete items are replaced by estimates; a knob turns design defects off,
prices them, or samples them; every run says how far the plan is from being real. The design is
the doc "Dream Factorio: a speedrun planner with the game removed". Stage one, asked for here: a
functional prototype.

```
python -m fkcore.dream run games/dream-opening/opening.dream           # realism 1, 20 seeds
python -m fkcore.dream run SCRIPT --realism 0                         # the ideal only
python -m fkcore.dream run SCRIPT --channel route=priced --channel deadlock=off
python -m fkcore.dream run SCRIPT --json out.json                     # everything, per minute too
python -m fkcore.dream lua                                            # the tech dump to run on a game
python -m fkcore.dream fit samples.json --source exp10-layout-b       # craft constants from modules
python -m unittest tests.test_dream                                   # 34 tests, about a second
python tools/dream_techs.py FACTORIO_DATA --version 2.0.77           # rebuild the game's tech tree
```

From Python, step by step (an agent playing turn by turn): `d = Dream(Script(text))`,
`d.act("paste smelt")`, `d.advance(60)`, `d.snapshot()`, `d.act("when built smelt")`.

## What the prototype does

- **Exact, from the catalog and facts:** recipe rates (`Catalog.recipe_rates`), mining rates
  (mining speed over the resource's mining time), footprints, electric draw and drain, burner
  fuel (coal at 4 MJ), generator output, stocks as amounts, ore left per patch, research
  (units x time per unit over labs, packs per unit).
- **The game's tech tree** (`techs game`): `fkcore/data/dream-techs.json`, 275 techs read
  from Wube's factorio-data at 2.0.77 (base, elevated-rails, quality, Space Age, with Space
  Age's edits to base techs) by `tools/dream_techs.py`, which parses the Lua as data and never
  runs it. Recipes a tech unlocks are locked until it is done (a machine on one stands idle);
  recipes no tech unlocks are open, except the nine the game disables outright. The 32 trigger
  techs are done when their trigger fires: craft-item and craft-fluid count what is made from
  the moment the tech is available (kit stock does not count), mine-entity fires on the first
  ore of that resource, build-entity on the first active module with that machine. The other
  trigger kinds (capture-spawner, create-space-platform, scripted) are declared with
  `researched`. Queued research skips trigger techs, and a tech after one waits for it. A short item is shared among its users
  in proportion to appetite, as `rates` does for a short net.
- **Estimated, from the profile:**
  - area = `pack` x footprint;
  - belts: per net that stays inside a module (`belts_per_side` x sqrt(area) + `belts_per_net`),
    every net for a `local` module, and lanes x distance for a `belt ... from ZONE` trunk;
  - inserters per crafting machine; requester and provider chests for what a robot-fed module
    trades; poles from the area of what draws power or is fed by inserters (a stone furnace
    too, a burner drill not) over the pole's supply square; water is free (profile `free`);
  - building: the construction fleet carries the bill from storage, an item costing
    (2d + overhead) / speed robot-seconds;
  - delivery: robots carry an item straight from the modules that make it to the modules
    that use it (surplus to storage, shortfall from it), flying straight, one item a trip; a
    fleet short of the total slows the rows that wait on robots alike. What a module makes
    and uses itself stays on its belt, and a belted item costs no robots;
  - stand-ins (profile `substitutes`): a fast or long-handed inserter fills a bill's
    inserter, and comes back as itself on a take-up;
  - route risk per module from its nets and trunks; hazards found in the script (recipe swap
    after a take-up, uncapped mall output that several modules use, a by-product nobody uses).
- **The knob:** channels `route`, `deadlock`, `carriers`, `robots`, each `off`, `priced` or
  `sampled`; `--realism` scales the sampled rates. Route and deadlock only add time (a module
  late, a module stopped). Carriers and robots are estimate uncertainty and go both ways, so a
  sampled play can beat the dream time.
- **The report:** dream time (all off), realized p10/p50/p90 over seeds, why the seeds that
  missed the goal missed (a module short of an item, a gate never true, an item run out), the
  timeline, and the ledger: per paste its area, nets, belts, route risk, trip length, hazards and
  expected delay.
- **Profiles:** `fkcore/data/dream-profile.json` (physics shared, craft per player); a script can
  name its own (`profile FILE`); `fit_carriers` fits `pack`, `belts_per_side`, `belts_per_net`
  from routed modules.

## The example (`games/dream-opening`)

v16's kit on exp10's patch positions, played to electric drills and automation researched. At
realism 0 it takes 0:13:00 on the game's tree (0:22:30 before robots went maker to user in a
straight line, 0:22:20 on the old sample tree): steam-power and electronics fire from the kit
furnaces' first plates, the lab trigger 10 s after the science cell stands. At realism 1 over
30 seeds, p50 is 0:21:40 and 10 never get there: a belt estimate a little over the median
leaves the kit's 200 belts short, the same squeeze v16 met at 196 of 200.
Writing it, the dream caught three faults of the plan before any play: plates hauled 141 tiles by
robot starved every robot-fed cell (fixed by belting ore home and smelting at the kit), the labs
needed an 11th requester chest from a kit of 10 (belt-fed labs, as v16 did), and a trunk from the
patch's centre was 2 belts over budget (drills on the patch's near edge).

## exp10, dreamt (`games/dream-exp10`)

exp10's kit, patches and stages on 2.1.26's tree, played to 50 robot frames: `ADVICE.md` has
the ladder of changes and the advice, `results.txt` the numbers, `variants.py` the knobs.
Writing it found the engine changes above (direct robot routes, straight flight, a cell's own
items off the robots, stand-ins, poles for inserter-fed machines), and the plan's walls: the
93 kit poles until EED1, the kit's 10 requester chests for the whole run, robot-fed coal, and
early iron.

## Not in the prototype yet

- **The constants are guesses.** Nothing is fitted yet: route risk, hazard rates and carrier
  constants are placeholders until phases 2 to 4 fit them on v16 and exp10.
- **Two game trees:** `techs game` is 2.0.77 (the catalog's version), `techs game-2.1.26` is
  2.1.26's (277 techs; 2.1 moves recycling into a recycler mod and writes mine-entity triggers
  as entity lists). The recipes, rates and entities are still the 2.0.77 catalog's. Another
  version: rebuild from its tag (`tools/dream_techs.py`), or dump it from the game
  (`python -m fkcore.dream lua`). Not read:
  the barrel recipes base generates in data-updates (fluid-handling unlocks them).
- **No `.fk` modules yet.** Modules are written inline as rows. Reading `.fk` through `elaborate`
  and `size`, and a `.fkp` layout as an exact bill (the hybrid level), are next.
- **No `strict` mode, no gates on `plan.sim`'s own grammar** (this public tree's `play_lines` has
  no gates; v16's runner on the laptop does).
- **Fluids:** a fluid net is billed as pipes (no inserters for an all-fluid machine), a fluid
  trunk as pipe per tile per 1000/s, and a module whose fluid would go by robot is refused. A
  pumpjack gives 10/s at 100% yield; for crude oil the zone's `ore` amount is the wells'
  average yield in %. `belt ITEM` (no `from`) is the far end of a trunk the other module pays.
- **Not modelled:** storage capacity, roboport coverage of far zones, robot charging, character
  building, pipe throughput falling with length, pumps, modules and beacons, pollution.
- **Not calibrated:** no replay of v16's `plan.sim` against its readings yet (phase 2's test).

This tree is the public 3.4.2 line; the laptop's toolkit is ahead (5.0). The module is new files
only and leans on `Catalog`, `facts` and nothing else, so it moves across as it is.
