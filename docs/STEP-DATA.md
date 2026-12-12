# Step data: what each build step takes and gives

`fkcore/steps.py` holds a build's steps as functions (SPEC B7, B8, B16). This page writes down each
step's inputs and outputs field by field, says which are stable and which are internal, and lists
the shapes that are awkward to hold as data. It describes the tree as it stands on
`main`; where the code falls short of SPEC.md the gap is named.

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
| netlist | `elaborate.Flat` | internal object, stable names | `machines` {key: FlatMachine}, `nets` {name: FlatNet with `drivers`/`consumers` [(connection key, item)]}, `ports` {`<inst>/<port>`: PortInst}. The keys are the connections' names |
| layout | `fkp.Layout` | yes: it is the `.fkp` file | `entities` {key: Entity}; a step returns new layouts and leaves the ones given as they were |
| committed layouts | {factory: `fkp.Layout`} (`previous`) | yes | what the last build wrote, an input like the source; None or {} is a build with no committed layout (another input, not U1's fresh: U1 compares empty stores against warm ones on the same inputs) |
| terrain | `terrain.Terrain` or None (`ground`) | internal | water, cliffs, ore |
| surface | `surface.SurfaceFile` | internal | plots, claims, power grid, domains |
| force | `steps.Force(hand, bulk_hand, belt_stack, note)` | yes, not yet wired | see "The force's hands" |
| ask table | `steps.AskTable` | yes | see `asks` |

## The steps

These are the data-level steps. A build script calls the steps of `fkcore.build`, which take
and return step data (a `Draft`) and call these; "A build as a script" below says what they and
the run context add.

### read_surface(root, name, *, fresh=False) -> SurfaceRead

- Reads `<root>/<name>.surface` and each placed module's committed `<module>.fkp`.
- Out: `surface` (`surface.SurfaceFile`, internal); `modules` ([Module], the plots not retired);
  `previous` {factory: Layout}, {} when `fresh`.
- Findings: `design`. Raises what `surface.load` raises for a file that does not parse.

### read_terrain(root, name="none", cat=None, *, reach=False, surface=None) -> Ground

- Reads `<root>/<name>.terrain.json`; `none` is a paper surface.
- Out: `terrain` (`terrain.Terrain` or None), `blocked` (its blocked tiles).
- Findings: `no-terrain` (no file, another surface's terrain, a plot outside its area, `reach`
  with no roboports read).

### report_rates(flats, cat, *, models, layouts, surface, sizing, force, again) -> Rates

- Out: `models` {factory: rates model}; `routed` {factory: routed rates} for each factory with a
  layout; `made`, `routed_made` {item: items/s}.
- `force` (`steps.Force`) is needed once a layout is given: a `StepError` without it.
- `again`: a second report of one build finds only what is new.
- Findings: `rate-not-met`, `short-feed`, `feed-rides-on`, `target-not-met`, the sizing's belts.
- The routed rates are a prediction of flow with no findings of their own (SPEC A1, A7):
  `routed.report` returns `(lines, [])`, and its notes (`routed.notes`: `too-thin` per net and
  connector kind that binds, `too-thin` per port asked more than its width, `WRONG-LANE`) are
  lines of the report. `routed.Note` is `code`, `where`, `msg`; tools read them, no step grades or
  stops on them.

### report_bom(layouts, flats, cat, *, composed, stock, stock_name) -> Bom

- Out: `need` {prototype: count}, `unmade` [items nothing built in the design makes].
- Findings: `short-stock`. The live bill (`fk diff --stock`, `togame.bom_live`) reads a game: it is
  `togame.bom_live`, run by `fk diff` and `fk apply`.


### elaborate(modules, cat, previous=None, sized=True) -> Netlist

- In: the modules; the catalog; the committed layouts (their `sized` header gives an `n=auto` row
  the count it was last sized at when `sized`).
- Out: `flats` {factory: Flat}; `failed`, the factory whose source did not elaborate, or None.
- Findings: every check the netlist carries (`flat.checks`, prefixed with the factory), `size`
  (an `n=auto` row and no size step), `malformed` (the source does not parse or elaborate).
- A source that does not elaborate is a `malformed` finding and `failed`; the factories after it
  are not read. Nothing is raised. The build stops there: `malformed` is the one code a build
  stops on by itself (SPEC J6).

### size(flats, modules, cat, previous=None, surface=None, ground=None, payback=0.0) -> Sized

- Out: `flats` with the sized factories replaced; `sizing`, the `size.Sizing` (internal) or None.
- Findings: the sizing's own (`size`, `choice`, ...).

### asks(flat, cat) -> AskTable

One factory's table (SPEC part 5), worked from the netlist alone. As a script step, `asks(d)`
works it for every factory, keeps it as `d.tables` `{factory: AskTable}` and writes it as
`out/asks.txt`. The template scripts do not call it yet, and the router and the judge do not read
it yet: `route._tap_counts` and `routed.sizing_model` still work their own figures.

`AskRow`, one per connection, net and item:

| Field | Meaning |
|---|---|
| `net` | the net's name in the netlist |
| `connection` | the connection's key: a chest's or machine's entity key (`c3/c0`), a port's `flat.ports` key (`bay_redbay/out_a`) |
| `kind` | `holder` or `port` |
| `role` | `driver` or `consumer` |
| `item` | one item; a connection that carries two items on a net has two rows |
| `rate` | items per second, what the connection must be able to carry; None exactly where `intermittent` is true |
| `own` | the connection's own figure before the net capped it; None for a connection with no bound of its own, and for an intermittent one. `rate < own` says the other side of the net is the smaller |
| `stated` | the designer wrote the figure or the word; false: derived |
| `intermittent` | the connection is joined and owed no rate; `basis` says whether the designer wrote it or a policy did |
| `lane` | `L`, `R`, or None for either: the net's `lane` (`net NAME lane L:`), else a one-lane port's pinned lane |
| `basis` | `stated`, `recipe`, `net`; for an intermittent connection `intermittent`, `unrated`, `idle` (`steps.ASK_BASES`, `steps.ASK_IDLE`) |
| `why` | for an intermittent connection, which case |

`AskNet(net, supply, demand, total)`: the sums of the driver and consumer rows that have figures and
the lesser of the two. `AskTable.connection(net, connection, role, item=None)` finds a row by the connection key, or by
an instance's name where the instance owns one holder on that net in that role (`c3` for `c3/c0`).
`steps.ASK_TOLERANCE` is 0.99 (SPEC A7): it stands beside the table and no judge has one of its own.

**What the designer writes** (SPEC A5, A6):

- On a connection, in the net's line, after the reference and on its line: `net gw: g rate=0.25/s -> a
  intermittent, c rate=30/min`. The figure is that of each connection the reference names (a row of four
  machines: four connections at that figure). `FlatNet.stated` and `FlatNet.intermittent` hold them, keyed
  `(role, key, item)`. A rate is above zero; `rate=` and `intermittent` together, or either on a
  chain's middle piece, is a syntax error.
- On a port, after its side: `port o : out iron-gear-wheel @(9, 2, e) rate=0.2/s`: what crosses the
  boundary, of each item the port carries. It is the figure of both of the port's rows, the one on
  the net inside the module and the one on the net outside. A figure on the connection in the net's line
  is that row's alone and takes the place of the port's there. Nothing reconciles the two sides.
  `port o : out iron-gear-wheel @(9, 2, e) intermittent` marks both of the port's rows owed
  joining only (`basis` `intermittent`, `why` "written on the port"); the word in the net's line
  on that connection, or a `rate=` there, takes its place for that row as a figure does. `rate=` and
  `intermittent` together on one port is a syntax error.
- On a chest, a lab or a pump, as before (`Chest<provider, rate=1/s>`).

**Where a figure comes from.**

- `stated`: one of the three above.
- `recipe`: the machine's need or make of the item at full speed with its modules and beacons, times
  `duty=` (SPEC A2). The rate model's utilisation is not used: a machine whose supply is short or
  missing is asked as if it ran.
- `net`: a connection with no bound of its own (a chest or a source with no rate, a port with none). P1:
  a consumer alone on its net is owed what the net's drivers supply; a source supplies what the
  net's consumers need. A holder that takes an item on one net and puts it on another with no bound
  of its own (a port, a Buffer, a bus piece) is a conduit: what it can supply is what its other net
  supplies it, and what it needs is what its other net needs of it, worked to a fixed point. A port
  with a net on one side only is a boundary of the factory and has no bound.
- P1 then caps every connection that has no stated rate: a consumer's `rate` is the lesser of `own` and
  the net's supply, a driver's the lesser of `own` and the net's need. There is no split between
  consumers or between drivers: with two drivers of 1/s and a need of 0.5/s each driver's figure is
  0.5/s. A stated figure stands as written (P1 is the policy for a connection with none).
- A port of an instance inside another with no net on its outer side joins nothing: its row inside
  is `idle`. A port of a top-level instance with no net outside is the factory's boundary.

**Owed connection only** (`intermittent` true, `rate` None):

- `intermittent`: the designer wrote the word, on the connection or on the port.
- `unrated`: a consumer with no figure that shares its net with other consumers (SPEC A9). Found
  as `unrated-connection`.
- `idle`: nothing to be owed. `duty=0`; or no connection across the net is owed a rate; or neither side
  of the net has a bound (found as `unrated-net`: a source with no rate into a chest with none).

**An unrated port** (SPEC A8) has one derivation alone and in place: P1 over both its nets. Alone
(its module the top level) the outer side has no bound, so its figure is what the module's own
net needs of it (an `in` port) or supplies through it (an `out` port); in place the outer net's
supply (or need) caps it too. Where the two differ, `unrated-port` (`port KEY`) advises writing
`rate=` on the port.

The other connections' figures are worked with an intermittent connection not drawing. There is no mall rule
(12-07): a mall's chest is a chest, and its links are owed no rate where the designer writes
`intermittent` on them.

**Connection names** agree with `fkcore/oracle.py`'s "Connections, and their names" for holders
and ports. The oracle's loose belts (`<key>.in`, `<key>.out`, a splitter's halves) are found in a
laid-out `.fkp`, and the netlist the table is made from has none: a loose belt is not a
connection (a connection is where a net meets a machine, a chest or a module port).

**Standing.**

- The table is per factory. A net that crosses plots through the surface has rows in each factory
  at its port and no row that joins them. Decided 2026-12-08: that stands. Each side's port has
  its own figure and the designer matches them or not.
- The force is outside the contract (decided 2026-12-08): the player gives the numbers, and
  `Force` as a value the caller gives is the whole answer.
- Over the 35 examples (2026-12-08): 3,173 rows, 2,650 owed a rate; `unrated-connection` 103 times and
  `unrated-net` 109 times, mostly rows of labs or chests with no rate. No example writes the new
  words yet.

### judge(flat, layout, cat, table, *, force=None, failed=None, capped=(), only=None, settings=None, seeds=None) -> Judged

One factory's routes graded against its ask table (SPEC part 6). As a script step, `judge`
(`judge(d, hand=, bulk_hand=, capped=[...])`) grades every factory that has a
layout, keeps `d.judged` `{factory: Judged}` and `d.verdict`, and writes `out/judge.txt`, whose
last line is the build's verdict. The template scripts do not call it yet. `report_rates` and
`report_checks` are unchanged and still report by their own figures.

| Value | Fields |
|---|---|
| `JudgeRow` | `net`, `connection`, `role`, `item`, `asked` (the table's `rate`), `got`, `met`, `why` (`alone`: run alone; or why there is no `got`) |
| `JudgeNet` | `net`, `status` (`complete`, `not-routed`, `short`, `leaking`), `cls` (of a short net: `design-bound`, `limited-by-setting`, `unresolved`), `why`, `asked` (the net's total), `got` (its consumers together) |
| `Verdict` | `complete`, `nets`, `not_routed`, `design_bound`, `limited`, `unresolved`, `leaking`, `line`; `Verdict.of(nets)` works one over any nets (the step's is over every factory) |
| `Judged` | `rows`, `nets` `{name: JudgeNet}`, `verdict`, `lines`, `checks` |

How it grades:

- Connected is `connect.connect`'s. `failed` is the route step's `{net: why}`; the script step
  reads it from the build's `no-route` findings.
- Leaking (J1): an item of one net reaches another's connection (`connect.connect`'s leaks), or a lane at
  one of the net's connections carries an item the net does not carry (the lane trace,
  `lanes.foreign_connections`): a lane carrying items the player did not put together. Status `leaking`,
  finding `leak`; the verdict line counts leaking nets.
- The reach mode (N3): `connect.connect`'s mode findings (`unreached`, `unbalanced`, `one-lane`,
  `fkcore.balance`) on a connected net (a chain's on its segments) make it `short`; `why` begins
  `its reach mode MODE LEVEL fails (CODES)`. The class is `limited-by-setting` where the player
  capped the effort that would fix it (`one-lane` on a net of one lane: `width 1` or a lane pair;
  a routing setting of `capped` or `settings`, not one that caps hands or belt tiers), else
  `unresolved`; never `design-bound`. With its asks short too, a design-bound ask stays
  design-bound, and a setting is the class only where it explains both.
- `seeds`: the layout keys of the player's route pieces standing in `layout` (S1: a net file's
  `seed` pieces, every piece of a `held` or `manual` file, a patched piece; `design.owners`).
- The asks are a capacity test of each net by itself (A1, A8). `throughput.solve` runs over the
  layout's lane graph with every driver offering its figure and every consumer taking up to its, and
  no machine in it: a machine's output is not scaled by what it is fed. A port is a connection of the net
  on each of its sides, placed on that net's own belt at the edge. Nets that share a connection are run
  in separate passes (a greedy colouring of the nets).
- A consumer on two lanes (a port, a bus's belt) takes its figure at one sink both lanes hand
  to, so its lanes together draw at most the figure and the ports after it on the belt get their
  share (A4, C5). The sizing of `hands` and `tier` (`table_required`) still asks the whole
  figure of each lane, the larger requirement their layouts are laid to.
- A4: where one side's figures sum to more than the net's total (P1 has no split), each connection of that
  side is run alone against the whole other side (`why == "alone"`); the total is read from the
  run with every connection on. A driver is not asked to show more than its net takes.
- A7: `met` is `got >= ASK_TOLERANCE * asked`.
- Classes (J3): `design-bound` only when a consumer is asked more than the net's drivers supply by
  their own figures, or a port's lanes carry less than its figure at the top tier, or a pipe
  segment needs a pump; or, for a net that does not connect, when a connection is boxed in by placement
  the player pinned (every instance that boxes it in has a written `@(x, y)`; boxed in by what the
  toolkit placed is `unresolved`), or a seed is in the way: a seed piece of another net on a cell
  every path of a pair needs, over free ground where only pinned entities are walls and a route
  may hop 12 cells straight (a cut cell, or the only cell at a connection; nothing short of that
  proves it). `limited-by-setting` when `capped` names any setting (`build.judge` puts
  `steps.Cap("route", (X,))` there when the script pins the hand). Otherwise `unresolved`. `capped` is read after the stated
  bounds (J4).
- Findings: `not-routed`, `leak`, `design-bound`, `limited-by-setting`, `unresolved`, one for each
  net that is not complete. None is in a template's `stop_on`.

Fluid connections are graded by their pipes. A connection's `own` above its `rate` is not a shortfall: the
judge's last line counts such connections.

### ends(flat, layout, cat) -> Ends

Every end of one laid-out factory (SPEC E1), read on its lane graph. As a script step, `ends`
(`ends(d)`) reads every factory that has a layout, keeps `d.ends` `{factory: Ends}` and writes
`out/ends.txt`. The default build does not call it.

An end (SPEC part 1) is a cell that at least one inserter takes from into a machine and that
nothing else leaves but inserters dropping into a machine; what feeds it does not matter. Here
the cell holds a carrier: a belt, an underground end, a splitter, or a route's own hold chest
(`~net/c0`, between two hands). A machine or a chest of the netlist is a connection, not an end,
though an inserter takes from it; a single hand from one machine into another has no end. A cell
an inserter takes from into a machine that something else also leaves (a belt that runs on, an
underground entrance, a hand that drops onto a carrier) is a row with `end` false.

`EndRow`, one per cell, the ends first, each group in cell order (`Ends.ends`: the ends alone):

| Field | Meaning |
|---|---|
| `cell` | (x, y): the cell the inserters take from (a splitter's: the half) |
| `key`, `name` | the carrier on it |
| `lanes` | the lanes whose items the takers move (`L`, `R`), by the lane trace (`lanes.traced`): a lane nothing arrives on gives nothing, a filtered hand takes only its items' lanes; `()` for a hold chest |
| `takers` | the keys of the inserters that take from it into a machine |
| `machines` | the key of the machine each taker drops into, in the takers' order |
| `nets` | the nets whose items arrive there, on either lane: every laid carrier's `net=` carried along the lane graph (`lanes.reach`), kept where the net carries an item that arrives; a net that leaks onto the end is named too |
| `fed` | `((key, how), ...)`: what feeds it, `how` the lane graph's edge: `straight`, `turn`, `side`, `ug_side`, `tunnel` (the cell is an underground exit), `drop` (an inserter), `mine` |
| `end` | true: an end; false: something else leaves too |
| `leaves` | `((key, how), ...)` what else leaves, the same words, `pickup` for a hand that takes from it onto a carrier; `()` for an end |

`steps.search(ends, net=, area=)` finds rows by one of their `nets` and by cell.

### place(flats, modules, cat, previous=None, ground=None, allowed=()) -> Placement

- Out: `layouts` {factory: Layout} with every instance placed and no route; `previous` as the build
  reads it from here on (re-keyed where an instance was renamed); `renames` {factory: {old: new}}.
- Findings: `no-position`, the placer's mixed-patch codes, `overlap`, `overlap-clash`, `malformed`.
- Out also: `flats`, each factory's netlist under port tables of this placement's own.
  **A netlist is written to as it is laid out**: a port's tile is chosen the first time a step
  asks for it and kept on the Flat (`expand.port_tile` writes `flat.port_tiles`), and a renamed
  instance moves its port records. `place` copies the two port tables, so the Flat it was given
  is as it was and two placements do not share them. The steps after `place` take
  `Placement.flats`. The rest of the Flat (machines, nets, ports) is shared and is not written
  to. Caches hung on a Flat by later steps (`_port_edges`, `_fluid_edges`, `_hull`, `_sizing`)
  are overwritten per call or keyed by the layout they were made for.

### route(flat, layout, cat, *, ...) -> route.Routed

`route.route_layout` behind the step's name; every keyword is its own. One factory per call.

- Out (`route.Routed`, internal but read widely): `layout`, `routed`, `failed` {net: why}, `kept`,
  `patched`, `again`, `memo`, `compiled`, `passthrough`, `pressure`, `levels`
  {unit: {nets, took}}, `sizing` {taps, need, hand}.
- `compiled` {sealed unit path: row}: each unit this call keyed. A row's `key` is its compile
  key, `from` what it was laid from (`routed`, `store`, `twin PATH`, `standing`), `hull` (since
  unit-chain) the hull it settled, row runs `[y, x0, x1]` in its own unturned frame, absent when it
  kept its claim (a failed net, no declared frame).
- `units` (SPEC B9, since unit-chain): {sealed unit path: a `compiled` row} of the units whose routes
  an earlier call laid. A script that routes unit by unit (`route_unit` for each unit of
  `route.unit_order`) passes the rows the calls before returned: a unit routed in the call keys
  over its children's keys and keeps out of their hulls, as a whole build does. The router
  cannot tell such routes from a held route by the layout, so the caller says; without them a
  parent keys apart from a whole build and keeps out of its children's claims.
- A net that cannot be routed is a row of `failed`, never an error (SPEC J2).
- `Routed.sizing["need"]` is keyed (net, connection, `in`|`out`) and sums a connection's items.
- Known side effects (against U2, B17):
  - `store`: sealed units are read from and written to `out/compiled` during the call, unless
    the store is one `routestep.read_inputs` read (its entries read before, its writes held);
  - `on_net` / `on_reach`: the caller's callbacks, told each net as it lands and each net the
    router reaches;
  - module globals of `fkcore.route` set for the call and put back on return (below);
  - the availability snapshot and the environment are read (below);
  - clocks (below).

### The route step (`fkcore/routestep.py`, SPEC U2)

The build's route step is four calls, and the design files are an input read beside the core:

- `read_design(out, root, factory, last=True) -> Design`: `records` {net: record} (the net
  files under `out/design/<factory>/nets`), and `last`, the layout the last route step left
  where it is the newer design, else None. It is newer when that step ran after the committed
  `.fkp` was written (`design.routed_since`: `base.json` beside `base.fkp` holds the step's
  `seq` and the hash of the committed `.fkp` it began over, and `out/layout.json`'s `routes`
  holds the `seq` each committed `.fkp` was written after; no file time is read), or when a
  net file was edited by hand since.
- `read_inputs(out, flats, *, store=None, more=(), avail=None) -> Inputs`: `store`, the
  compile store (`compiled.Store`) with every entry of the build's sealed modules read and its
  writes held (None with no store folder); `avail`, what robots can build (`avail.Snapshot`:
  the build's, else `out/avail.json`).
- `route_factory(flat, lay, records, settings, asks, force, *, cat, factory, previous=None,
  last=None, renames=None, ground=None, store=None, avail=None, on_net=None, on_reach=None,
  echo=None) -> Routed`: a function from data to data. `settings` is a `Settings` (the step's
  options as `routestep.settings` takes them from `build.route`'s keywords), `asks` the factory's ask table, `force` a
  `steps.Force`, `ground` a `Ground` (blocked cells, footprints, terrain), `store` and `avail`
  `read_inputs`'s (the snapshot is the process's for the call and the one before after it).
  It reads no file and writes none. `Routed`: `layout`, `routed` (the `route.Routed`),
  `lines`, `checks`, `net_settings`, `clear_clog`, and what to write: `nets` [(net, keywords
  of `design.write_net`)], `remove` [net], `pressure`, `units`, `compiled` (the store's new
  entries and `current` keys).
- `write_design(out, factory, routed, store=None)` writes those (the store's into the folder
  `store`).
- `route_step(d, options) -> StepResult` is the four in order for every laid-out factory of the
  step data `d`, with the footprints read; it returns the layouts, the net settings, the report,
  the findings and the CLOG findings answered, and changes nothing of `d`. It passes `on_net` to save each net's file as it lands, so a build stopped
  between nets keeps what it routed. A hold or a seed is read once, by `read_design`; one made
  while the route step runs is the next build's.
- `route_compile(d, MODULE)` and `route_try(d, (x, y), (x, y))` (`routestep.route_compile`,
  `routestep.route_try`) answer and lay nothing: the draft comes back as it was, with the answer
  as its report. `route_compile` writes its store entries as it lays them.
- A sealed module whose instance the netlist does not name is not read ahead: the store reads
  its entries when the router asks for them.

### hands(layouts, flats, cat, *, mode, allow, hand, bulk_hand, downgrade, previous, models, route_hand, buildable, note) -> Laid

- `models`: {factory: rates model} or anything with `get` (`build.hands` passes a lazy one).
- Out: `layouts`; `changed` {factory: {entity key: (old prototype, new prototype)}}.
- Findings: `hands`, `CLOG`. A hand short at the rung it ends on is a `too thin` line of the
  report (a prediction, no finding: SPEC A1). **In a build** the step deletes the earlier build's
  `CLOG` checks before adding these (`_one_inserter`): a later step removing an earlier step's
  findings, which a list of findings as data should not need.
- Raises `StepError` for a mode or `allow` name that is none (`check_hands`).

### tier(layouts, flats, cat, *, mode, allow, budgets, hand, bulk_hand, downgrade, every, models, note) -> Laid

As `hands`, for belt tiers. Raises `StepError` for a mode or tier that is none (`check_tier`).

### cover_beacons(layouts, flats, cat, *, beacon, blocked) -> Laid

- The machines and counts are the source's `beacons=N` / `beacon=MODULE` (`beacons.wants`).
- Laid from the layout alone (SPEC Q3); the cover's own `beacons/beacon<k>` are laid again.
- Checks: `beacons-short` (Q10). Raises `StepError` for a `beacon` that is no beacon.

### cover_robots(layouts, flats, cat, *, mode, roboport, surface, infra, blocked) -> Laid

- `mode`: `logistic` or `build` (SPEC Q5); `StepError` for neither, naming both.
- Laid from the layout alone (Q3): the cover's own `robots/port<k>` (and older `r<k>`/`s<k>`)
  are taken out first and laid again; nothing of the committed layout is read.
- Checks: `no-robots`, `logistic-out-of-range`, `robots-split`, `robots-idle` (Q10).

### cover_power(layouts, flats, cat, *, pole, robust, seed, area, trim, flat, check, surface, ground, blocked) -> Laid

- Laid from the layout alone (SPEC Q3); nothing of the committed layout is kept.
- `blocked`: {factory: tiles} or anything with `get`.
- The report has its summary line and its by-unit line twice, as the build has always written
  them; kept so the golden comparison is exact.
- Raises `StepError` for a pole kind that is no pole, a bad `robust`/`seed`/`area`, `seed=True`
  where the surface has no `power grid` pole.

### floorplan(surface, layouts, flats, cat, *, bridge_power, infra, ground, previous, blocked) -> Floorplan

- Out: `layouts` with circuits laid; `surface_layout` (plots, claims, the pole bridge);
  `composed` (`compose.Surface`, internal); `domains` {power domain: [[x, y]]}.
- `build.floorplan` writes `domains` to `out/` (`_write_domains`); the step writes nothing.
- Raises `StepError` for a `bridge_power` kind that is no pole.

### checks(layouts, flats, cat, *, composed, surface, prior, which, extra) -> Checked

- `which`: names of `steps.DEFAULT_CHECKS` (`connect`, `long-pipes`, `sinks`, `invariants`,
  `bootstrap`, `platform`); all by default; `connect` always runs. A name that is
  none raises `StepError`. `extra`: the script's own, each a `Check` or a function
  `(layouts, flats, cat) -> [Check]` (SPEC B10).
- Out: `reports` {factory: `connect.Report`} (internal; each net's status, the leaks, the graph).
- `checks` holds this step's findings only; `lines` also lists the `prior` ones it was given.

### write_layout(layouts, modules, cat, *, root, surface, surface_layout, history) -> Written

The one step that writes: each factory's `.fkp` and the surface's into `root`.
`files` [(path, `factory`|`surface`, count)].

## A build as a script (`fkcore/build.py`, SPEC part 10)

A build script is plain Python. It calls the steps of `fkcore.build` and holds what they
return (`from fkcore.build import *`; the default is `fkcore/default_build.py`, the kickoff
template's `nauvis.build.py` is a copy of it):

```python
d = read_surface(game, "nauvis", unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
d = read_terrain(d, "map")
d = elaborate(d)
d = place(d)
d = route(d, only="stale", hand="any", ug="yellow")
d = hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
d = judge(d)
d = cover_power(d, pole="any")
d = floorplan(d)
write_layout(d)
```

### The step data: `build.Draft`

Every step of `fkcore.build` takes a `Draft` first (`read_surface` takes the game folder) and
returns a new one; it never changes the one it was given (SPEC B19, B13). A `Draft` is a frozen
value; its dict fields are read-only mappings (copy with `dict(...)`).

| field | what | stable |
|---|---|---|
| `root`, `cat` | the game folder, the catalog | yes |
| `fresh`, `force`, `avail`, `unread` | read_surface's: nothing of the builds before read; the `Force` given (None: `force_now()` reads `out/force.json`, else hands of 1); what robots can build (`avail.Snapshot` of `out/avail.json`); {family: kind} `any` takes with nothing read | yes |
| `stops` | the finding codes that stop the build: `malformed`, and what `stop_on` added | yes |
| `surface`, `previous`, `ground`, `terrain`, `terrain_name` | the surface file, {factory: committed layout}, the terrain, its blocked tiles, its file's name | surface, ground internal |
| `flats`, `sized` | {factory: netlist}, the size step's `Sizing` | internal objects, stable names |
| `layouts`, `renames` | {factory: `fkp.Layout`}, {factory: {old path: new path}} | yes |
| `tables`, `judged`, `verdict`, `ends` | {factory: `AskTable`}, {factory: `Judged`}, `steps.Verdict`, {factory: `Ends`} | yes |
| `net_settings`, `hand_requested`, `allow_caps`, `tier_allow` | what the judge reads of the route, hands and tier steps (`allow_caps`: {step: `steps.Cap`}) | yes |
| `surface_layout`, `composed` | the floorplan's | yes, internal |
| `found` | ((step, Check), ...) of every step so far; `findings` the Checks alone | yes |
| `own`, `added`, `created`, `source` | the script's findings for the next `checks`; what `add` added and named; {source file: sha1} as the build began | yes |
| `step`, `got`, `report`, `checks` | the step that made it, its `fkcore.steps` result, its report lines, its findings | yes |
| `key` | the content key the run context saved it under, or None | internal |

### The steps and their options

Options are Python values. Each step's docstring in `fkcore/build.py` is its reference.

| step | options |
|---|---|
| `read_surface(root, name, *, fresh=False, force=None, unread=None, cat=None)` | the first step |
| `read_terrain(d, name="none", *, reach=False)` | |
| `run_models(d)`, `elaborate(d, *, sized=True)`, `size(d, *, payback=0.0)` | payback: seconds or `"30min"` |
| `report_rates(d, *, hand=None, bulk_hand=None)`, `asks(d)`, `ends(d)` | |
| `place(d, *, overlap=())` | overlap: [(a, b), ...] sealed instance pairs |
| `route(d, *, only, effort, hand, module, again, ug, group_budget, first, skip, retry_failed, failed, area, store, reuse_lab, pipe, keep, avoid, within, for_nets, cost, settings, hands)` | lists for again, first, skip, for_nets, hands, ug; area (x0, y0, x1, y1); cost {key: price}; store a folder or False; settings the settings language (`"far off, ground weight 2"`) |
| `route_try(d, a, b)`, `route_compile(d, module, *, hand, cost, settings)` | questions: nothing laid |
| `hands(d, mode, *, allow, downgrade, hand, bulk_hand)`, `tier(d, mode, *, allow, red, blue, turbo, every, downgrade, hand, bulk_hand)` | allow a list (required but for `tier(d, "yellow")`) |
| `judge(d, *, hand, bulk_hand, capped=())` | |
| `cover_beacons(d, *, beacon)`, `cover_robots(d, mode, *, roboport)`, `cover_power(d, *, pole, robust, seed, area, trim, flat, check)` | pole a name, a list or `"any"`; seed (x, y) or True |
| `floorplan(d, *, bridge_power=None)`, `checks(d, which=DEFAULT_CHECKS, extra=())`, `report_bom(d, *, stock=None)`, `write_layout(d)` | checks writes `out/report_checks.txt`; report_bom refuses `stock="live"` (B2) |
| `stop_on(d, *codes)`, `seed(d, net, *pieces, factory="")`, `unroute(d, net, factory="")`, `hold(d, net, factory="")`, `stock(d, when)` | the designer's words write net files and run every build |
| `patch(d, fn, *, after, module, at, kind, target=None, name=None)`, `take(d, *, layouts, flats, name, own)`, `find(d, code, where, msg)`, `add(d, factory, text, name=None)` | the script's own changes |
| `search(d, factory, **by)`, `say(line)`, `stop(d, msg, code="script-stop")`, `read_force(root)`, `layout_source_changes(game)` | not steps |

Every step also takes `later=True`: a report off the critical path, whose failure is a report
line and whose findings never stop the build (`report_rates(d, later=True)`).

A misspelt or retired option is the call's `TypeError` (B16); a value a step does not take is a
`StepError` naming what it takes.

### The run context (`fkcore/buildrun.py`, SPEC B20, B21)

`fk build SCRIPT.py [--fresh] [-- ARGS]` runs the script as `python SCRIPT.py GAME [--fresh]
ARGS` would (`buildrun.build`, under a `background.Watch`), with a `Run` around it that every
step call reports to. `buildrun.run(path, root, argv)` does the same without the watch, and
`buildrun.call(fn, root, *args)` runs a function (a test's steps, a tool's build) the same way.
Each returns a `BuildRun`: `code` (0 ran, 1 a stop code's finding or `stop`, 2 a `StepError`
in `error`, 3 a stop request), `verdict`, `log` (the summary lines), `found`, `taken`,
`value` (what `call`'s function returned), `load(step=None)` (a step's result read back from
the store), `lines()`.

- **Saving** (B17, U3). Each step's result is pickled into `out/steps/<step>-<key>.rec` with
  the files it wrote. Its key: the input draft's key (read_surface: the base key, below), the
  step's name, and its other arguments by content (a layout by its `.fkp` text, a function by
  its source, a `Draft` by its key). A draft the script made with `dataclasses.replace` has no
  key, and the steps it feeds run every build; `take` is how a script's own layouts are keyed.
  The route step's result is keyed by what it laid too (it reads its own net files, which are
  not in its key), and a saved route is taken only when `out/design` is as it found or left
  it. `--no-resume` takes nothing. Results with no key are kept too (`_unkeyed`, the last
  few) for the closing judge and `load`.
- **The base key** hashes every file under `fkcore/`; every `.fk`, `.surface`, `.json`,
  `.model.py` under the game folder; every `.fkp` beside the source (not for a fresh build);
  `out/avail.json`; the learned overlay; the `Force` given (or `out/force.json`); `FK_PACK`,
  `FK_LEARNED`; fresh or not. A catalog passed in is keyed by the pack.
- **Progress and stop** (B6). A summary line `[ k] route(only='stale', ...)  <report head>`
  a step, its report in `out/<step>.txt` (`# route(...)   (step k of SCRIPT)`), a layout step's
  checkpoint in `out/<step>/`, `out/timings.txt`. A stop request is a `buildrun.StopRequest`
  taken before a step (`Watch.before`) or on a route progress line (`Watch.echo`). A build that
  stops marks the reports an earlier build left for the steps it did not reach `not run`.
- **Patches and findings** (B14, B15, B10): a patch's report is `out/patch.txt`; every step's
  findings are the run's `found`.
- **The verdict** (J5). The build's last line is the last judge's verdict line; with no judge
  called, the last step's result is read back from the store and judged. A build that stops
  before a judge says `verdict: none (the build stopped at STEP, before a judge)`.
- **It holds no build data** (B21): names, keys, summary lines and findings. Without a run
  (the script run with `python`) the steps return the same values and nothing is saved,
  reported or said.
- **`until`, `before`** (`run`, `call`): the build ends after that step returns, or before one
  of those steps; a stage's check and a measure use them (`stage.build_folder`).

### Patches (SPEC B14, B15)

`d = patch(d, fn, after="route", module="main/belts", at=(0, 2), kind="inserter")`, placed in
the script right after the step it follows.

- **Target** (`build.Target(module, at, kind)`): the module (`main`, `main/belts`), the piece's
  position less the module's origin, and the catalog kind or entity name expected there. The
  target moves with its module.
- **Piece**: `entity` (a copy of the row), `factory`, `layout`, `origin`, `draft`;
  `piece.set(**attrs)`, `piece.replace(name=..., dir=...)`; the function may return an
  `fkp.Entity` to stand there.
- **A miss** (nothing at the target, another kind, no such module, or the patch placed after
  another step than `after` names) is a `patch` finding by the patch's name, every build; the
  function is not called. `stop_on(d, "patch")` stops on it.
- **The mark**: the row a patch set carries `patch=<name>` in the `.fkp` (`build.PATCH_ATTR`);
  the patch finds its piece again by it whatever kind it now is.
- **Not built (S7):** the router does not read a marked row as a seed of its net
  (`tests.test_patches.DesignersPieceTest.test_a_net_routed_again_goes_through_the_patched_piece`
  is the expected failure).

### The designer's words (SPEC S1, S3, S4, S6)

- **`seed`**: in the source, `seed gear "splitter 9,30.5 S"` at a file's top level; in a
  script, `d = seed(d, "gear", "splitter 9,30.5 S")` before `route`. Both write the net's file
  as `fk seed` does, unless it has that seed already.
- **`unroute`**: source `unroute gear`; script `d = unroute(d, "gear")`.
- **`hold`**: `d = hold(d, "gear")`: the whole current route stands (`status: held`). A net
  file seeded with its whole route still fails on main's router
  (`tests.test_words.HoldAndSkipTest.test_a_net_seeded_with_its_whole_route_routes`).
- **Skipping** (S6): `route(d, skip=["NET"])`.
- Source words are written before each route step (`routestep.source_words`). The script's
  words run every build (never taken from the store); the route's take-check reads the net
  files they wrote.
- **Owners** (S1): `design.owners(rec)` -> {carrier key: `toolkit` | `designer`}.

### Searching step data (SPEC B11)

`steps.search(data, cat=None, *, flat=None, net=None, role=None, kind=None, area=None)`; on a
draft, `build.search(d, factory, **by)`. `steps.judge(..., only=)` judges some nets or units.

### What a script changes is the designer's (SPEC B12)

- **`take(d, layouts=..., name=None, own=True)`** marks every row of a taken layout that is new
  or differs from the draft's `patch=<name>` (default: the script's name); the layouts handed
  in are not changed. `own=False`: a toolkit step's candidate the script only chose between;
  nothing is marked.
- **`add(d, factory, text, name=None)`** adds `.fk` lines to the factory's source as this build
  reads it (the draft's `added`, laid over the held source for every step after); the file on
  disk is not touched. After `elaborate` the factory is elaborated again in the call. The
  netlist says what was added: `Flat.by_script`.

### The judge's caps

`steps.Cap(step, allow)`: a setting of the build's own steps that caps the toolkit's effort,
as the judge's `capped` takes it (`Cap("route", ("inserter",))`, `Cap("hands", (...))`,
`Cap("tier", ("yellow",))`); its text, in a net's `why`, is `route(hand='inserter')`,
`hands(allow=['inserter'])`, `tier(allow=['yellow'])`. A `tier` cap counts only on a net one of
whose lanes is full, a `hands` cap only where a hand is (`steps.ALLOW_CAPS`).

## The game side (B2, B3)

A build reads no game and pastes nothing. The game steps are commands on a written layout:
`fk diff`, `fk apply`, `fk apply --diff-first` (the diff, the live stock, the paste of what is
stale; a hand edit holds it unless `--yes`). The hands come from the `Force` given, else
`out/force.json` (the last `fk diff` wrote it), else 1.

- **A written layout** is the game folder after `write_layout` (each module's `.fkp`, the
  surface's `.fkp`, and `out/layout.json`: the script's name, the terrain file it read, the
  files written), or a checkpoint folder `out/floorplan`.
- `togame.read(LAYOUT)` makes the design from those files alone and returns a `togame.Game`:
  `surface`, `surface_lay`, `composed`, `net_items`, `ground`, `stops`, `found`, `log`,
  `last_diff`, `last_plan`.
- `togame.diff(LAYOUT, stock=, confirm=, yes=, over_foreign=, area=, plot=)`,
  `togame.apply(LAYOUT, confirm=, over_foreign=, hold=, area=, plot=)`, `togame.checked(...)`
  -> (exit code, Game). `togame.lines(LAYOUT, [togame.line("apply", scope="all"), ...],
  stop_on=)` runs game steps in order on one read; the steps are `togame.diff_step(g, **o)`,
  `togame.bom_live(g)`, `togame.apply_step(g, **o)`.
- `fk alone`, `fk lab`: the workspace's `<surface>.build.py` is run, then `alone.GAME` (the
  paste, then the diff) with `togame.lines` on the link they hold.

## Pictures (SPEC section 14)

`steps.picture(layout, path, cat=None, *, box=None, zoom=64, terrain=None, ground="landfill",
items="full", nets=None) -> Picture` draws a layout as the game draws it (`fkcore/picture.py`). `layout` is a
`fkp.Layout`, a composed `compose.Surface`, or a path (a `.fkp` file, or a game folder whose
written layout `togame.read` reads, with the terrain its build read).

- `box`: the cells shown, first and last (default: the layout's cells grown by 2). `zoom`:
  pixels a cell (default 64). Both whole numbers; a fraction is a `ValueError` (G23).
- `terrain`: a `terrain.Terrain` or `read_terrain`'s `Ground`: water, other blocking tiles, ore
  and cliffs inside the box are laid before the build; trees, rocks (`removable`) and nests and
  worms (`enemies_at`, recorded by reads from 12-11) after it, where nothing built stands. The
  rest is open ground (`ground`, a tile name).
- `items`: `"full"` draws each carrier on a net full: `net=A|B` puts A's items on the left
  lane and B's on the right, `net=A` or `A+B` the items on both, a pipe the first fluid.
  `nets` is the netlist (or {net: [items]}); without it, the source beside a `.fkp`
  (`<name>.fk`, else `design.fk`) or a game folder's modules (`look.net_items`, keyed
  `<factory>/<net>`) give the items. `"none"`: empty nets.
- `Picture`: `path`, `size` (pixels), `box`, `zoom`, `pieces` (engine drawings joined, V6),
  `entities`, `built`, `refused` ("name at x,y" the game would not build, or "N name placed
  nowhere"), `modules`, `modules_missed`, `painted`, `unpainted` (carriers on nets whose items
  are not known), `items_note`, `nature`, `nature_cleared`, `unavailable` (why nothing was
  drawn, V8), `seconds`; `ok`, `lines()`.
- The viewer (`fkview/`) is started on the first call as `python -m fkview.server` and kept
  running between pictures; it stops after `FK_VIEW_IDLE` seconds without one (600), on
  `fk picture --stop` (`picture.stop()`), or when its code changes (the next call starts the new
  code). Its folder is `out/viewer` (`FK_VIEW_PORT`, default 7731, picks another viewer and
  folder); the game is `FK_LAPTOP_FACTORIO`, as for the oracle. `picture.viewer_state()` says
  what it holds: `entities`, `tick`, `paused`.

## A build's own files (B6)

`out/build.log` (a background build's lines), `out/build.progress` (a line a step and a net),
`out/build.json` (`state` starting, running or done; `pid`, `label`, `began`, `step`, `at`,
`net`, `steps`, `nets`, `exit`, `ended`, `error`), `out/build.stop` (a stop request).
`fkcore.background.Watch` writes them; a build is given one as `watch` and its `echo` as the
build's echo. A stop is a `buildrun.StopRequest` (a `BaseException`) raised from
`Watch.before` (between steps) or from `Watch.echo` on a route progress line (between nets),
and the build returns `buildrun.STOPPED` (3). `fk build` runs in the foreground; `--background` starts it as
its own process.

## Commands are functions (B7)

Each returns data and has `lines()` (or returns lines) for the command line to print.

| command | function | returns |
|---|---|---|
| `fk build` | `buildrun.build` | `BuildRun` |
| `fk diff`, `fk apply` | `togame.diff`, `togame.apply`, `togame.checked` (`togame.run`) | (code, `Game`) |
| `fk status` | `design.status` | `Status` |
| `fk hold`, `fk unhold`, `fk unroute` | `design.hold`, `design.unhold`, `design.unroute` | `Marked` |
| `fk seed` | `design.seed_net` | `Marked` |
| `fk seeds` | `design.seeds` | [(factory, [seed line])] |
| `fk check` | `commands.check` | `Checked` |
| `fk rates` | `commands.rates_of` | `Rated` |
| `fk explain` | `commands.explain` | text |
| `fk contract` | `commands.contract` | `Contract` |
| `fk render` | `commands.render` | text |
| `fk picture` | `picture.picture` (`steps.picture`) | `Picture` |

An argument that names nothing raises `design.DesignError` or `commands.CommandError`; the
command line prints it and exits 2.

## Where a step still raises or exits on a design problem (against B16)

- `routestep._source_keep_out`: a `keep-out` that reads a live atom, or whose expression
  fails, raises `StepError`. So do `route(avoid=, within=)` and a net's own `avoid`/`within`
  footprint (`routestep._net_footprints`: a live atom, an expression error, an empty
  footprint). These are statements in the design's source, so they are design problems.
- `cover_power(seed=True)` on a surface with no `power grid` pole.
- `elaborate`: not raised, but the build stops on `malformed` and the result has only the one
  finding.
- Everything else that raises `StepError` is a misuse of the call (a value an option does not
  take); an option that is none is the call's `TypeError`.

## Awkward shapes

**Uncomparable or uncopyable.**

- `Flat` has no equality and carries working state as private attributes hung on it: `_sizing` (the sizing
  model's cache), `_layout`, `_sizes`, `_kinds`, `_tiers`, `_lanes`, `_auto_n` and more (`elaborate.py:640`). Two elaborations of one source are compared by their fields, not `==`.
- `Routed`, `connect.Report`, `compose.Surface`, `size.Sizing` are plain objects with no equality.
- `fkcore.build` hands `models` and `blocked` as lazy dict-likes; an empty one is falsy, so the steps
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
reads.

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
an ask can be met. As step data they are one value, `steps.Force`.

- `read_surface(..., force=steps.Force(...))` is the input: the route, hands, tier, rates and
  judge steps use it and no file is read (a test holds it with a contradicting `out/force.json`
  present).
- With no force given `Draft.force_now()` reads `out/force.json`, else the hands are 1. A
  step's `hand=`/`bulk_hand=` go over it.
  No build reads a game for them.
- Where it is not yet a `Force` all the way: `steps.hands` and `steps.tier` take `hand` and
  `bulk_hand` as two keywords and `steps.route` takes `hand_size=(hand, bulk)`.
  `steps.report_rates` and `steps.judge` take the `Force`. Inside the router the sizing reads
  the module global `_HAND_SIZE`. Nothing reads `belt_stack`.
- `asks` takes no force: its figures do not depend on the hands.
