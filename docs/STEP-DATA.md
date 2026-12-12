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
| netlist | `elaborate.Flat` | internal object, stable names | `machines` {key: FlatMachine}, `nets` {name: FlatNet with `drivers`/`consumers` [(connection key, item)]}, `ports` {`<inst>/<port>`: PortInst}. The keys are the connections' names |
| layout | `fkp.Layout` | yes: it is the `.fkp` file | `entities` {key: Entity}; a step returns new layouts and leaves the ones given as they were |
| committed layouts | {factory: `fkp.Layout`} (`previous`) | yes | what the last build wrote, an input like the source; None or {} is a build with no committed layout (another input, not U1's fresh: U1 compares empty stores against warm ones on the same inputs) |
| terrain | `terrain.Terrain` or None (`ground`) | internal | water, cliffs, ore |
| surface | `surface.SurfaceFile` | internal | plots, claims, power grid, domains |
| force | `steps.Force(hand, bulk_hand, belt_stack, note)` | yes, not yet wired | see "The force's hands" |
| ask table | `steps.AskTable` | yes | see `asks` |

## The steps

A build is a Python script that calls these in order through a `Build` (`fkcore/script.py`; the
default one is `fkcore/default_build.py`). "A build as a script" below says what the runner adds.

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
- Findings: `short-stock`. The live bill (`report_bom --stock live`) reads a game: it is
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

One factory's table (SPEC part 5), worked from the netlist alone. As a script step, `asks` (`b.asks()`)
works it for every factory, keeps it as `ctx.asks` `{factory: AskTable}` and writes it as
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
(`b.judge()`, options `--hand`, `--bulk-hand`, `--capped "A,B"`) grades every factory that has a
layout, keeps `ctx.judged` `{factory: Judged}` and `ctx.verdict`, and writes `out/judge.txt`, whose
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
  proves it). `limited-by-setting` when `capped` names any setting (the step puts `route --hand X`
  there when the script pins the hand). Otherwise `unresolved`. `capped` is read after the stated
  bounds (J4).
- Findings: `not-routed`, `leak`, `design-bound`, `limited-by-setting`, `unresolved`, one for each
  net that is not complete. None is in a template's `stop_on`.

Fluid connections are graded by their pipes. A connection's `own` above its `rate` is not a shortfall: the
judge's last line counts such connections.

### ends(flat, layout, cat) -> Ends

Every end of one laid-out factory (SPEC E1), read on its lane graph. As a script step, `ends`
(`b.ends()`) reads every factory that has a layout, keeps `ctx.ends` `{factory: Ends}` and writes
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
  words as read by `routestep.settings`), `asks` the factory's ask table, `force` a
  `steps.Force`, `ground` a `Ground` (blocked cells, footprints, terrain), `store` and `avail`
  `read_inputs`'s (the snapshot is the process's for the call and the one before after it).
  It reads no file and writes none. `Routed`: `layout`, `routed` (the `route.Routed`),
  `lines`, `checks`, `net_settings`, `clear_clog`, and what to write: `nets` [(net, keywords
  of `design.write_net`)], `remove` [net], `pressure`, `units`, `compiled` (the store's new
  entries and `current` keys).
- `write_design(out, factory, routed, store=None)` writes those (the store's into the folder
  `store`).
- `route_step(build, args)` is the four in order for every laid-out factory, with the
  footprints read. It passes `on_net` to save each net's file as it lands, so a build stopped
  between nets keeps what it routed. A hold or a seed is read once, by `read_design`; one made
  while the route step runs is the next build's.
- `route --compile MODULE` and `route --try X,Y:X,Y` answer and lay nothing: the build ends
  with that step (the steps after it say they did not run). `route --compile` writes its store
  entries as it lays them.
- A sealed module whose instance the netlist does not name is not read ahead: the store reads
  its entries when the router asks for them.

### hands(layouts, flats, cat, *, mode, allow, hand, bulk_hand, downgrade, previous, models, route_hand, buildable, note) -> Laid

- `models`: {factory: rates model} or anything with `get` (the Build passes a lazy one).
- Out: `layouts`; `changed` {factory: {entity key: (old prototype, new prototype)}}.
- Findings: `hands`, `CLOG`. A hand short at the rung it ends on is a `too thin` line of the
  report (a prediction, no finding: SPEC A1). **In a build** the step deletes the earlier build's
  `CLOG` checks before adding these (`_one_inserter`): a later step removing an earlier step's
  findings, which a list of findings as data should not need.
- Raises `StepError` for a mode or `--allow` name that is none (`check_hands`).

### tier(layouts, flats, cat, *, mode, allow, budgets, hand, bulk_hand, downgrade, every, models, note) -> Laid

As `hands`, for belt tiers. Raises `StepError` for a mode or tier that is none (`check_tier`).

### cover_beacons(layouts, flats, cat, *, beacon, blocked) -> Laid

- The machines and counts are the source's `beacons=N` / `beacon=MODULE` (`beacons.wants`).
- Laid from the layout alone (SPEC Q3); the cover's own `beacons/beacon<k>` are laid again.
- Checks: `beacons-short` (Q10). Raises `StepError` for a `--beacon` that is no beacon.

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
- Raises `StepError` for a pole kind that is no pole, a bad `--robust`/`--seed`/`--area`, `--seed`
  without X,Y where the surface has no `power grid` pole, a `--trim` word that is none.

### floorplan(surface, layouts, flats, cat, *, bridge_power, infra, ground, previous, blocked) -> Floorplan

- Out: `layouts` with circuits laid; `surface_layout` (plots, claims, the pole bridge);
  `composed` (`compose.Surface`, internal); `domains` {power domain: [[x, y]]}.
- The Build writes `domains` to `out/` (`_write_domains`); the step writes nothing.
- Raises `StepError` for a `--bridge-power` kind that is no pole.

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

## A build as a script (`fkcore/script.py`)

`Build` holds the build's named values and runs the steps: a method gathers a step's inputs
from them, calls the step, keeps the result, writes `out/<step>.txt` and says the summary line.
It returns the step's result.

- **The values**: `root`, `out`, `cat`, `surface`, `ground`, `terrain`, `flats`, `previous`
  (the committed layouts), `layouts`, `composed`, `surface_layout`, `sized`, `models`,
  `tables` (the ask tables), `judged`, `verdict`, `ends_found`, `net_settings`, `renames`,
  `found` [(step, Check)] (`findings` is the Checks alone), `log` (the summary lines), `last`
  (the last step's result), `taken` (the steps taken from the saved ones), `code`.
  `force_now()` is the hands: the `Force` given, else `out/force.json`, else 1.
- **Two ways in, one runner.** `script.run(build, root, ...)` runs a Python build script.
  `script.run_fkb(path)` reads a `.fkb` (`fkcore/fkb.py`: `parse`, `opts`, `with_options`)
  into the same calls (`script.calls`) and runs them; `script.to_python(text)` writes them
  out as a script. Both return `(code, Build)`. A step's body is the method `Build._do_<step>`
  over `fkcore.steps`.
- **`script.build(script, *, extra=(), reroute=None, fresh=False, resume=True, cat=None,
  echo=print, force=None, label=None) -> BuildRun`** is `fk build`: a `.fkb` or a `.py`, under
  a `background.Watch`. `BuildRun`: `code`, `build`, `error`, `verdict`, `taken`, `findings`,
  and `lines()`.
- **Proved by** `python tools/steps_golden.py check` (every case's layouts and verdict against
  `tests/golden/steps.json`), `check --resume` (the same from the step store) and `paths` (a
  `.fkb` and its `to_python` script write the same).
- **A script that wants candidates** calls `fkcore.steps` or `routestep.route_factory` itself
  on `b.flats` and `b.layouts` and puts its choice back with `b.take(..., own=False)`.
- **Options** are keywords and become the `.fkb` words (`retry_failed="changed"` is
  `--retry-failed changed`).
- **Stock lines** are calls (`b.stock("before_route")`, `b.stock("after_cover")`): a `.fkb` build
  says them before the first route step and after the last layout step; the reader puts the
  calls there.
- **`stop_on`** is the Build's argument (the codes hold from the first step, as in a `.fkb`);
  `b.stop_on(...)` only reports them. `malformed` is always among them, and the default build
  names no other (SPEC J6).
- **The verdict** (SPEC J5): a build whose script has no `judge` step is judged at its end,
  and the verdict line is the last line a build says. A build that stops before a judge says
  `verdict: none (the build stopped at STEP, before a judge)`.
- **No `--from`, no `--to`.** A saved step is how a build resumes; `run_fkb(to=STEP)` ends a
  build after a step for a test or a tool.

### Patches (SPEC B14, B15), since 12-08

`b.after(step, fn, target=None, *, module, at, kind, name)` registers a patch: `fn(piece)` runs
after every run of `step` (one of `script.PATCH_AFTER`: place, route, hands, tier, cover_power,
cover_robots), on every build, a saved step included.

- **Target** (`script.Target(module, at, kind)`): the module (`main`, `main/belts`), the piece's
  position less the module's origin, and the catalog kind or entity name expected there. The
  target moves with its module.
- **Piece**: `entity` (a copy of the row), `factory`, `layout`, `origin`, `step`, `result`,
  `build`; `piece.set(**attrs)` re-sets the piece, `piece.replace(name=...)` puts another entity
  on its tile; the function may return an `fkp.Entity` to stand there.
- **A miss** (nothing at the target, another kind, no such module, a step that never ran) is a
  `patch` finding by the patch's name on every build, in the step's report and the build's
  findings; the function is not called. `stop_on=("patch",)` stops on it.
- **The mark**: the row a patch set carries `patch=<name>` in the `.fkp` (`script.PATCH_ATTR`).
  It is in the row because the committed layout travels and `out/` is scratch. The patch finds
  its own piece again by the mark whatever kind it now is; another patch does not take it.
- **Not built (S7):** the router does not read a marked row as a seed of its net. A net routed
  again is laid anew and the patch sets its piece afterwards, or misses where the new route
  goes another way. `tests.test_patches.DesignersPieceTest.
  test_a_net_routed_again_goes_through_the_patched_piece` is the expected failure that says
  what the route step must do.
- Patches are a script's; a `.fkb` has no word for one.

### The designer's words (SPEC S1, S3, S4, S6), since 12-08

- **`seed`**: these pieces stand and the route step completes the net around them. In the
  source, at a file's top level: `seed gear "splitter 9,30.5 S", "transport-belt 9,29.5 S"`
  (a piece as a net file writes its carriers; a net inside an instance by its full name in
  quotes, `"mall/fe"`). In a script: `b.seed("gear", "splitter 9,30.5 S")`, or the `.fkb` line
  `seed gear 'splitter 9,30.5 S'`, before `route`. Both write the net's file as `fk seed` does
  (`design.seed`), unless it has exactly that seed already, so the word on every build routes
  the net once and the piece stands after.
- **`unroute`**: discard the route. Source `unroute gear`; script `b.unroute("gear")`; `.fkb`
  `unroute gear`. The route step lays the net again, on each build the word is there.
- **`hold`**: `b.hold("gear")` / `.fkb` `hold gear`: the whole current route stands
  (`status: held`, as `fk hold`). S5 asks for this to be a seed of every piece; a net file
  seeded with its whole route fails on main's router (`through your seed: no way out of the
  seed`), so it is still its own status. `tests.test_words.HoldAndSkipTest.
  test_a_net_seeded_with_its_whole_route_routes` is the expected failure.
- **Skipping** (S6): `route --skip NET` leaves the net entirely alone.
- **Source words are applied before each route step** (`routestep.source_words`); a word
  naming no net, or a piece that does not read, is a `seed` / `unroute` finding of the route
  step. The script steps are `routestep.designer_step` (`b.seed`, `b.unroute`, `b.hold`); they
  run on every build (`script.DESIGNER`: never taken from the step store, and the saved chain
  goes on past them; the route step's key reads the net files they wrote).
- **Owners** (S1): `design.owners(rec)` -> {carrier key: `toolkit` | `designer`}: the
  designer's are every carrier of a `held` or `manual` file, a file's `seed` carriers and a
  piece marked `patch=`. `design.owner_state(rec)` reads a file's status (eight of them) as
  (owner of the route, state): state is `routed`, `waiting`, `failed` or `skipped`. The net
  files still write the eight statuses; nothing prints the pair yet.

### Searching step data (SPEC B11), since 12-08

`steps.search(data, cat=None, *, flat=None, net=None, role=None, kind=None, area=None)` -> a
list in the data's order. `data` is a layout (its entities) or a table (`AskTable`, `Judged`, a
list of rows). `role`: `driver` | `consumer` (a connection; of entities, with the factory's `flat`) |
`carrier` (an entity laid for a net). `kind`: an entity's name or catalog kind; a row's `kind`.
`area`: (x0, y0, x1, y1) on an entity's centre, edges included; rows have no place.
`b.search(factory, **by)` is the same over the Build's layout. `steps.judge(..., only=)` gives
the judgement of some nets or units (`unit/...` nets) of a whole layout.

### What a script changes is the designer's (SPEC B12), since 12-08

- **The mark is a row field**, the one a patch writes: `patch=<name>` in the `.fkp` row. It is
  in the row because the committed layout travels and `out/` is scratch, and because a script
  changes machines, hands and poles too, which no net file holds. `design.owners` reads a marked
  carrier as the designer's; nothing else carries ownership.
- **`b.take(layouts=..., name=None, own=True)`** marks every row of a taken layout that is new
  or differs from the row the steps left (`name` defaults to the script's name). The layouts
  handed in are not changed. A removed row leaves no mark. `own=False` is for a toolkit step's
  own result the script only chose between (a candidate of `steps.route`): nothing is marked.
- **The steps after leave a marked row as it is** (S3): after `hands`, `tier`, `cover_power`
  and `cover_robots` (`script.GUARDED`) a marked row the step re-set under its key is put back,
  said in the step's report ("the designer's pieces:") and kept in `b.kept`. The route step is
  not guarded: a net routed again is laid anew (S7, the router's).
- **`b.add(factory, text, name=None)`** adds `.fk` lines (instances, nets, asserts, the
  designer's words) to the end of the factory's source as this build reads it
  (`snapshot.add`); the file on disk is not touched and the build does not report it as moved.
  Every step from there on reads it as source. After `elaborate` the factory is elaborated
  again in the call; the steps already run since are the script's to call again. The netlist
  says what was added: `Flat.by_script` = `{"insts": {name: by}, "nets": {name: by}}`.
- Altering an instance or a net that the source already has is still `b.take(flats=...)` on a
  netlist the script changed (nothing after it is saved); `add` only adds.

### Saved steps (SPEC B17, `fkcore/stepstore.py`)

A step's result is saved as the step returns, under `out/steps/`, and a later build takes it
when the key is the same. `fk build` does this by default (`--no-resume` runs every step and
saves none; `Build(resume=False)` in a script).

- The key is a hash chain: a base key, then each step by name and arguments.
- The base key hashes: every file under `fkcore/` (code and shipped data); every `.fk`,
  `.surface`, `.json`, `.model.py` under the game folder; every `.fkp` beside the source (not
  for a fresh build); `out/avail.json`; the learned overlay; the `Force` given (or
  `out/force.json`); `FK_PACK`, `FK_LEARNED`, `FK_NEGOTIATE`, `FK_LANE_HUB`, `FK_LANE_LATER`;
  fresh or not; the `stop_on` set; the compiled store named.
- **A Flat is not hashed.** It has no canonical text (it holds sets and objects). It is a
  function of the source files, the catalog and the step arguments, which are hashed.
- **A Layout is its `.fkp` text**: the committed ones in the base key, and after the route step
  the chain is keyed by the routed layouts' text.
- The route step's stores are not in the key: `out/compiled`, and the nets' files under
  `out/design`. A saved route is taken only when `out/design` is as the route step found it or
  as it left it; a net file changed since (a hold, a seed, an edit) is a miss, and the route
  step runs. `out/frames.json` is not watched.
- A record holds the summary line, every file the step wrote (under `out/`, and `.fkp` files
  beside the source) and the build's values as the step left them (`script._STATE`, pickled).
  Taking a record puts the files back.
- Never saved: `diff`, `apply`, a live `report_bom`, and every step after the first of them; a
  step that stopped the build. The designer's steps (`seed`, `unroute`, `hold`) run on every
  build and the chain goes on past them.
- The steps' own findings (`b.find`) are keyed by their text; a function passed as `extra` has
  no content to key by, and nothing after it is saved.
- A build that completes writes its `.fkp` files, which are inputs: the next build's base key
  differs, it runs in full and writes the same, and the one after that takes every step.

## Steps of a `.fkb` script that are not in `fkcore.steps`

`run_models` and `stop_on` do nothing to the design and are Build methods. `diff`, `apply` and
the live `report_bom` need a game (B2, B3): they are `togame`'s.

## The game side (B2, B3)

`diff`, `apply` and `report_bom --stock live` are the game lines (`fkb.game_line`). A build
reads no game and pastes nothing: it says of each that it is left to `fk diff` / `fk apply`,
and opens no link. The hands come from the `Force` given, else `out/force.json` (the last
`fk diff` wrote it), else 1.

- **A written layout** is the game folder after `write_layout` (each module's `.fkp`, the
  surface's `.fkp`, and `out/layout.json`: the script's name, the terrain file it read, the
  files written), or a checkpoint folder `out/floorplan` (the same files as the floorplan step
  left them, not committed).
- `togame.read(LAYOUT)` makes the design from those files alone: `look.composed` for the surface
  file and the composed surface, `look.net_items` for each net's items (the modules' source,
  elaborated), the terrain named in `out/layout.json`. It returns a `togame.Game`: `surface`,
  `surface_lay`, `composed`, `net_items`, `ground`, `stops`, `found`, `log`, `last_diff`,
  `last_plan`.
- `togame.diff(LAYOUT, stock=, confirm=, yes=, over_foreign=, area=, plot=)`,
  `togame.apply(LAYOUT, confirm=, over_foreign=, hold=, area=, plot=)` -> (exit code, Game):
  `last_diff` (the `sense` report), `last_plan` (`paste.Plan`), `found`. The steps are
  `togame.diff_step`, `togame.bom_live`, `togame.apply_step`; reports go to `out/diff.txt`,
  `out/report_bom.txt`, `out/apply.txt`.
- `togame.run("apply", LAYOUT, script=NAME.build.fkb)` runs a script's game lines in its order
  with its options and its `stop_on` codes.
- `fk alone`, `fk lab` and `fk stage` builds lend a link and paste as they build:
  `script.run_fkb(..., link=, game=True)` runs the game lines in place.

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
build's echo. A stop is a `script.StopRequest` (a `BaseException`) raised from `Watch.before`
(between steps) or from `Watch.echo` on a route progress line (between nets), and the build
returns `script.STOPPED` (3). `fk build` runs in the foreground; `--background` starts it as
its own process.

## Commands are functions (B7)

Each returns data and has `lines()` (or returns lines) for the command line to print.

| command | function | returns |
|---|---|---|
| `fk build` | `script.build` | `BuildRun` |
| `fk to-python` | `script.write_python` | the path written |
| `fk diff`, `fk apply` | `togame.diff`, `togame.apply`; with `--script`, `togame.run` | (code, `Game`) |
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
  fails, raises `StepError`. So do `route --avoid/--within` and a net's own `avoid`/`within`
  footprint (`routestep._net_footprints`: a live atom, an expression error, an empty
  footprint). These are statements in the design's source, so they are design problems.
- `cover power --seed` without X,Y on a surface with no `power grid` pole.
- `elaborate`: not raised, but the build stops on `malformed` and the result has only the one
  finding.
- Everything else that raises `StepError` is a misuse of the call (an option that is none) or
  script syntax (`fkb.FkbError` is `StepError`).

## Awkward shapes

**Uncomparable or uncopyable.**

- `Flat` has no equality and carries working state as private attributes hung on it: `_sizing` (the sizing
  model's cache), `_layout`, `_sizes`, `_kinds`, `_tiers`, `_lanes`, `_auto_n` and more (`elaborate.py:640`). Two elaborations of one source are compared by their fields, not `==`.
- `Routed`, `connect.Report`, `compose.Surface`, `size.Sizing` are plain objects with no equality.
- The Build hands `models` and `blocked` as lazy dict-likes; an empty one is falsy, so the steps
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

- `Build(force=steps.Force(...))` is the input: the route, hands, tier, rates and judge steps
  use it and no file is read (a test holds it with a contradicting `out/force.json` present).
- With no force given (`fk build`, `script.run_fkb`) `Build.force_now()` reads
  `out/force.json`, else the hands are 1. A step's `--hand`/`--bulk-hand` words go over it.
  No build reads a game for them.
- Where it is not yet a `Force` all the way: `steps.hands` and `steps.tier` take `hand` and
  `bulk_hand` as two keywords and `steps.route` takes `hand_size=(hand, bulk)`.
  `steps.report_rates` and `steps.judge` take the `Force`. Inside the router the sizing reads
  the module global `_HAND_SIZE`. Nothing reads `belt_stack`.
- `asks` takes no force: its figures do not depend on the hands.
