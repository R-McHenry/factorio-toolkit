# Step data: what each build step takes and gives

`fkcore/steps.py` holds a build's steps as functions (SPEC B7, B8, B16). This page writes down each
step's inputs and outputs field by field, says which are stable and which are internal, and lists
the shapes that are awkward to hold as data. It describes the tree as it stands on
`claude/spec-steps`; where the code falls short of SPEC.md the gap is named.

Every result has `lines` (the step's report, as `out/<step>.txt` has always had it; a printer's
input, read back by nothing) and `checks` (the findings: `elaborate.Check(code, where, msg, line)`).
Neither is repeated below.

**Stable** means a caller (a build script, a judge, a test) may depend on it. **Internal** means the
object is passed through as the toolkit made it and its fields are not promised.

## Values that go between steps

| Value | Type | Stable | Notes |
|---|---|---|---|
| `Module` | `steps.Module(factory, module, path, place)` | yes | one factory of the build; `place` is its `surface.Place` or None |
| catalog | `catalog.Catalog` | internal | prototypes, recipes, the force's availability overlay |
| netlist | `elaborate.Flat` | internal object, stable names | `machines` {key: FlatMachine}, `nets` {name: FlatNet with `drivers`/`consumers` [(end key, item)]}, `ports` {`<inst>/<port>`: PortInst}. The keys are the ends' names |
| layout | `fkp.Layout` | yes: it is the `.fkp` file | `entities` {key: Entity}; a step returns new layouts and leaves the ones given as they were |
| committed layouts | {factory: `fkp.Layout`} (`previous`) | yes | what the last build wrote; None or {} is a fresh build (U1) |
| terrain | `terrain.Terrain` or None (`ground`) | internal | water, cliffs, ore |
| surface | `surface.SurfaceFile` | internal | plots, claims, power grid, domains |
| force | `steps.Force(hand, bulk_hand, belt_stack, note)` | yes, not yet wired | see "The force's hands" |
| ask table | `steps.AskTable` | yes | see `asks` |

## The steps

### elaborate(modules, cat, previous=None, sized=True) -> Netlist

- In: the modules; the catalog; the committed layouts (their `sized` header gives an `n=auto` row
  the count it was last sized at when `sized`).
- Out: `flats` {factory: Flat}; `failed`, the factory whose source did not elaborate, or None.
- Findings: every check the netlist carries (`flat.checks`, prefixed with the factory), `size`
  (an `n=auto` row and no size step), `malformed` (the source does not parse or elaborate).
- A source that does not elaborate is a `malformed` finding and `failed`; the factories after it
  are not read. Nothing is raised. `fkcore.flow` stops the build there because `malformed` is in
  the default `stop_on`.

### size(flats, modules, cat, previous=None, surface=None, ground=None, payback=0.0) -> Sized

- Out: `flats` with the sized factories replaced; `sizing`, the `size.Sizing` (internal) or None.
- Findings: the sizing's own (`size`, `choice`, ...).

### asks(flat, cat) -> AskTable

One factory's table (SPEC A3). Not a step of today's `.fkb` scripts: nothing in a build calls it yet.

`AskRow`, one per end, net and item:

| Field | Meaning |
|---|---|
| `net` | the net's name in the netlist |
| `end` | the end's key: a chest's or machine's entity key (`c3/c0`), a port's `flat.ports` key (`bay_redbay/out_a`) |
| `kind` | `holder` or `port` |
| `role` | `driver` or `consumer` |
| `item` | one item; an end that carries two items on a net has two rows |
| `rate` | items per second, or None (only with `intermittent` or `basis == "none"`) |
| `stated` | the designer wrote the figure; false: derived |
| `intermittent` | the designer marked the end connected and owed no rate. No source syntax writes it yet: false in every row |
| `lane` | `L`, `R`, or None for either: the net's `lane` (`net NAME lane L:`), else a one-lane port's pinned lane |
| `basis` | where the figure comes from: `stated`, `recipe`, `sole`, `share`, `supply`, `none` (`steps.ASK_BASES`) |
| `why` | for `basis == "none"`, which case |

`AskNet(net, supply, demand, total)`: the sums of the driver and consumer rows that have figures and
the lesser of the two. `AskTable.end(net, end, role, item=None)` finds a row by the end key, or by
an instance's name where the instance owns one holder on that net in that role (`c3` for `c3/c0`).
`steps.ASK_TOLERANCE` is 0.99 (SPEC A7): it stands beside the table and no judge has one of its own.

**End names** agree with `fkcore/oracle.py`'s "Ends, and their names" for holder ends and port ends.
They cannot agree for the oracle's belt ends (`<key>.in`, `<key>.out`, a splitter's halves): those
are found in a laid-out `.fkp`, and the netlist the table is made from has no such ends. A net whose
end is an open belt that is not a port has no row for it; a port's row is the only belt end here.

**Where the figures come from today.** The router's sizing (`route._tap_counts`, read after a route
as `Routed.sizing["need"]`), worked here an item at a time; `tests/test_steps.py` holds the two
equal over every example. That is not yet SPEC part 5:

- `share`: an unrated chest that shares its net with other consumers gets an equal share by sink
  count of what reaches the net's sinks (`routed.sizing_model`, `to_sinks / n`). Decided 2026-12-07:
  this becomes a finding and the end is treated as intermittent. The row is marked and
  `unrated-end` is found; the figure is still the share.
- `sole`: an unrated chest alone on its net is owed what reaches the net's sinks.
- `supply`: a driver with no rate of its own (a source) gets an equal share of what the net
  delivers.
- `none`: a fluid end, a mall's link (sized at one hand), a port (a conduit: no rate of its own),
  an end whose machine has no rate for the item in the model. The decided table has no such state;
  each of these rows is work the ask track owes.
- `stated` is known only where the netlist marks it: a chest's `rate=` (a sink's `drain`, a
  requester's make). `rate=` on a lab or a pump reads as `recipe`. `rate=` on a port is not
  writable yet.
- The figures depend on `routed.sizing_model`, a solve cached on the Flat (`flat._sizing`).
- The table is per factory. A net that crosses plots through the surface has rows in each factory
  at its port and no row that joins them.

### place(flats, modules, cat, previous=None, ground=None, allowed=()) -> Placement

- Out: `layouts` {factory: Layout} with every instance placed and no route; `previous` as the build
  reads it from here on (re-keyed where an instance was renamed); `renames` {factory: {old: new}}.
- Findings: `no-position`, the placer's mixed-patch codes, `overlap`, `overlap-clash`, `malformed`.
- **Changes an argument**: a renamed instance has its `port_records` and `port_tiles` re-keyed
  inside the Flat it was given.

### route(flat, layout, cat, *, ...) -> route.Routed

`route.route_layout` behind the step's name; every keyword is its own. One factory per call.

- Out (`route.Routed`, internal but read widely): `layout`, `routed`, `failed` {net: why}, `kept`,
  `patched`, `again`, `maxflow`, `memo`, `compiled`, `passthrough`, `pressure`, `levels`
  {unit: {nets, took}}, `sizing` {taps, need, hand}.
- A net that cannot be routed is a row of `failed`, never an error (SPEC J2).
- `Routed.sizing["need"]` is keyed (net, end, `in`|`out`) and sums an end's items.
- Known side effects, left as they are until the router lands behind this step (against U2, B17):
  - `store`: sealed units are read from and written to `out/compiled` during the call;
  - `on_net` / `on_reach`: the caller's callbacks. `fkcore.flow` uses them to write each net's file
    under `out/design` as it lands and to read a hold set while the build runs;
  - module globals of `fkcore.route` set for the call and put back on return (below);
  - the availability snapshot and the environment are read (below);
  - clocks (below).
- `fkcore.flow`'s `s_route` is not thin: about 400 lines of option parsing, footprints, the net
  files, stale and held nets, levels and the report stay in `flow.py`. Those regions are the
  router branch's (`_held_nets`/`_write_nets`, `_factory_regions`, `s_route`, `_route_compile`);
  only the call `route.route_layout(` became `steps.route(` there.

### hands(layouts, flats, cat, *, mode, allow, hand, bulk_hand, downgrade, previous, models, route_hand, buildable, note) -> Laid

- `models`: {factory: rates model} or anything with `get` (the flow passes a lazy one).
- Out: `layouts`; `changed` {factory: {entity key: (old prototype, new prototype)}}.
- Findings: `hands`, `too-thin`, `CLOG`. **In the flow** the wrapper deletes the earlier build's
  `CLOG` checks before adding these (`_one_inserter`): a later step removing an earlier step's
  findings, which a list of findings as data should not need.
- Raises `StepError` for a mode or `--allow` name that is none (`check_hands`).

### tier(layouts, flats, cat, *, mode, allow, budgets, hand, bulk_hand, downgrade, every, models, note) -> Laid

As `hands`, for belt tiers. Raises `StepError` for a mode or tier that is none (`check_tier`).

### cover_robots(layouts, flats, cat, *, roboport, storage, trim, fresh, surface, infra, previous, blocked) -> Laid

### cover_power(layouts, flats, cat, *, pole, robust, seed, area, trim, fresh, flat, check, surface, ground, previous, blocked) -> Laid

- `previous` pins the committed poles; `fresh` lays without them.
- `blocked`: {factory: tiles} or anything with `get`.
- The report has its summary line and its by-unit line twice, as the build has always written
  them; kept so the golden comparison is exact.
- Raises `StepError` for a pole kind that is no pole, a bad `--robust`/`--seed`/`--area`, `--seed`
  without X,Y where the surface has no `power grid` pole, a `--trim` word that is none.

### floorplan(surface, layouts, flats, cat, *, bridge_power, infra, ground, previous, blocked) -> Floorplan

- Out: `layouts` with circuits laid; `surface_layout` (plots, claims, the pole bridge);
  `composed` (`compose.Surface`, internal); `domains` {power domain: [[x, y]]}.
- The flow's wrapper writes `domains` to `out/` (`_write_domains`); the step writes nothing.
- Raises `StepError` for a `--bridge-power` kind that is no pole.

### checks(layouts, flats, cat, *, composed, surface, prior) -> Checked

- Out: `reports` {factory: `connect.Report`} (internal; each net's status, the leaks, the graph).
- `checks` holds this step's findings only; `lines` also lists the `prior` ones it was given.

### write_layout(layouts, modules, cat, *, root, surface, surface_layout, history) -> Written

The one step that writes: each factory's `.fkp` and the surface's into `root`.
`files` [(path, `factory`|`surface`, count)].

## Steps of a `.fkb` script that are not in `fkcore.steps`

`read_surface`, `read_terrain`, `report_rates`, `report_bom`, `stop_on`, `diff`, `apply` stay in
`fkcore.flow`. SPEC B names none of the first four as steps; they are inputs (the surface, the
terrain) and reports. `diff` and `apply` need a game (B2, B3).

## Where a step still raises or exits on a design problem (against B16)

- `flow._source_keep_out` (route's wrapper): a `keep-out` that reads a live atom, or whose
  expression fails, raises `FlowError`. So do `route --avoid/--within` and a net's own
  `avoid`/`within` footprint (`flow._net_footprints`: a live atom, an expression error, an empty
  footprint). These are statements in the design's source, so they are design problems.
- `cover power --seed` without X,Y on a surface with no `power grid` pole.
- `elaborate`: not raised, but the build stops through `stop_on malformed` and the result has only
  the one finding.
- Everything else that raises `StepError` is a misuse of the call (an option that is none).
- `flow.py` has 34 `raise FlowError` sites in all; the rest are script syntax, `--from`/`--to`
  and checkpoints.

## Awkward shapes

**Uncomparable or uncopyable.**

- `Flat` has no equality and carries working state as private attributes hung on it: `_sizing` (the sizing
  model's cache), `_layout`, `_sizes`, `_kinds`, `_tiers`, `_lanes`, `_auto_n` and more (`elaborate.py:640`). Two elaborations of one source are compared by their fields, not `==`.
- `Routed`, `connect.Report`, `compose.Surface`, `size.Sizing` are plain objects with no equality.
- The flow hands `models` and `blocked` as lazy dict-likes; an empty one is falsy, so the steps
  test `is None`.
- `Laid.layouts` holds every factory's layout, changed or not; a caller cannot tell from the
  dict alone which ones the step touched (`changed` says so for hands and tier only).

**Hidden state in `fkcore/route.py`** (main, line numbers of 971f768): module globals set per call
and put back on return: `PROGRESS` (183), `_ARMS` (1057), `_PINNED` (1205), `_HANDS`, `_M2M`,
`_PINNED`, `_HAND_SIZE` (`global` at 5127), `_TAPS`, `_NEED`, `_HAND`, `_ARMS` (5197, 5521).
`route_layout` is not re-entrant: two candidate routes can be held at once (B13, a test holds it)
only because calls never interleave. The router branch's `notes-50-globals.md` plans one settings
object.

**Process state.** The availability snapshot (`fkcore.avail`) is a process global the catalog
reads. `flow._hands` reads the game link or `out/force.json`.

**Environment switches.** `FK_NATIVE` (`0` Python, `1` kernel, `check` both and compare:
`lanesearch.py`, `layout.py`, `route.py`), `FK_NEGOTIATE`, `FK_LANE_HUB`, `FK_LANE_LATER` (route),
`FK_LINK` (the game link), `FK_LEARNED` (the learned-machines overlay), `FK_PACK` (the mod pack).
The same arguments give another result under another environment (U2).

**Clocks** (U4).

- `route.GROUP_BUDGET` (3.0 s, route.py:151): a failed net's group retry runs in new orders until
  `time.monotonic()` passes the budget.
- `fluid_route.py` (967-1003): its own per-net retry budget, and a pass that takes longer than the
  budget is not repeated.
- A level over `route.LEVEL_SECONDS` is a `flat` finding: one finding follows the clock. The
  route report's `level` lines were ordered slowest first until 12-07; they are ordered by nets
  searched, then name, and still carry seconds.
- `keep_prior` reads a stamp file's source hashes (not a clock), and step reports carry seconds.

## The force's hands

An inserter's hand, a bulk inserter's hand and how high a belt stacks change the route and whether
an ask can be met. As step data they are one value, `steps.Force`. Where that is not yet true:

- `hands` and `tier` take `hand` and `bulk_hand` as two keywords, and `route` takes
  `hand_size=(hand, bulk)`; no step takes a `Force`.
- `fkcore.flow` finds the figures itself (`flow._hands`): the script's `--hand`/`--bulk-hand`,
  else a live read over the game link, else `out/force.json` as the last `diff` saved it, else 1.
  A build's result therefore depends on a file under `out/` and on `FK_LINK`.
- `s_route` and `_route_compile` call `_hands(ctx, {})` at the route call; the router's sizing
  then reads the module global `_HAND_SIZE`.
- Nothing reads a belt stack size.
- `asks` takes no force: its figures do not depend on the hands.
