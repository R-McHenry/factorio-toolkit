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
python -m unittest tests.test_dream                                   # 18 tests, under a second
```

From Python, step by step (an agent playing turn by turn): `d = Dream(Script(text))`,
`d.act("paste smelt")`, `d.advance(60)`, `d.snapshot()`, `d.act("when built smelt")`.

## What the prototype does

- **Exact, from the catalog and facts:** recipe rates (`Catalog.recipe_rates`), mining rates
  (mining speed over the resource's mining time), footprints, electric draw and drain, burner
  fuel (coal at 4 MJ), generator output, stocks as amounts, ore left per patch, research
  (units x time per unit over labs, packs per unit). A short item is shared among its users
  in proportion to appetite, as `rates` does for a short net.
- **Estimated, from the profile:**
  - area = `pack` x footprint;
  - belts: per net that stays inside a module (`belts_per_side` x sqrt(area) + `belts_per_net`),
    every net for a `local` module, and lanes x distance for a `belt ... from ZONE` trunk;
  - inserters per crafting machine; requester and provider chests for what a robot-fed module
    trades; poles from area over the pole's supply square;
  - building: the construction fleet carries the bill from storage, an item costing
    (2d + overhead) / speed robot-seconds;
  - delivery: what a robot-fed module trades costs the logistic fleet the same per item, and a
    fleet short of the total slows every robot-fed module alike;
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
realism 0 it takes 0:22:20. At realism 1 over 30 seeds, 13 never get there: a belt estimate a
little over the median leaves the kit's 200 belts short, the same squeeze v16 met at 196 of 200.
Writing it, the dream caught three faults of the plan before any play: plates hauled 141 tiles by
robot starved every robot-fed cell (fixed by belting ore home and smelting at the kit), the labs
needed an 11th requester chest from a kit of 10 (belt-fed labs, as v16 did), and a trunk from the
patch's centre was 2 belts over budget (drills on the patch's near edge).

## Not in the prototype yet

- **The constants are guesses.** Nothing is fitted yet: route risk, hazard rates and carrier
  constants are placeholders until phases 2 to 4 fit them on v16 and exp10.
- **The tech tree is a sample** (`games/dream-opening/techs-sample.json`, approximate unit counts
  and times). Run `python -m fkcore.dream lua` on a laptop planner for the real one.
- **No `.fk` modules yet.** Modules are written inline as rows. Reading `.fk` through `elaborate`
  and `size`, and a `.fkp` layout as an exact bill (the hybrid level), are next.
- **No `strict` mode, no gates on `plan.sim`'s own grammar** (this public tree's `play_lines` has
  no gates; v16's runner on the laptop does).
- **Not modelled:** storage capacity, roboport coverage of far zones, robot charging, character
  building, fluids beyond fuel, modules and beacons, pollution.
- **Not calibrated:** no replay of v16's `plan.sim` against its readings yet (phase 2's test).

This tree is the public 3.4.2 line; the laptop's toolkit is ahead (5.0). The module is new files
only and leans on `Catalog`, `facts` and nothing else, so it moves across as it is.
