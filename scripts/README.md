# scripts: build-script recipes

Python a build script can import (`from scripts.alone import alone`) or copy. Each module uses
only `fk.api` (B18; `tests/test_build_api.py` and `tests/test_scripts_p50_imports.py` check it),
and each runs its own example on a corpus design: `cd C:\fk` then `python -m scripts.<name>`.

**alone** (the prototype's `alone`, `fk lab`, `standin`). `alone(source, kind, params=None, *,
rates=None, options=Options(), committed=None, game=None, research=None, ticks=3600)` builds one
module kind by itself in its own frame (B9: what `route_module` does, step by step so rates can
be written first), judges it, and with `game="routed"` measures the routed layout in a private
game (`measure`) or with `game="lua"` takes the design's own figure (`lua_mode`). `rates`
({port: items/s}) are written on the module's edge ports (`alter(..., rate=, rate_written=True)`),
so the ask table, the judge and the oracle's stand-ins (a chest and loader at each loose edge
port, metered or capped at the rate, O2) all use them. Returns `Alone(design, table, routed,
judged, measured={port: (asked, got)}, measurement, lines)`. Example: `alone(corpus
chain-redchain, "FurnCell", {"plate": "iron-plate", "ore": "iron-ore"}, rates={"ore_in": 2,
"pl_out": 1.19})` prints "FurnCell alone: 10 entities, complete".

**netedit** (the prototype's `split-to-chest`, `net-to-chests`, `chests-to-net`, `insert`,
`merge`). Edits of a `Design` between steps, each returning a new design: `split_to_chest(d, net,
name, at, *, role="consumer", entity="iron-chest")` adds a chest as one more end;
`insert(d, net, name, kind, at, *, params=None, inp=None, out=None, consumers_of=None)` puts a
module (a `Buffer`, a `Chest`, a balancer...) in the middle of a net; `net_to_chests(d, net,
provider=(name, at), requester=(name, at))` cuts a net into a robot hand-off through a provider
and a requester chest; `chests_to_net(d, provider, requester)` joins the two nets back into one;
`merge_nets(d, a, b, name, at, *, item=None, rot=0)` puts two nets onto one belt through the
library's lane `Merge`; `split_net(d, net, ports, name)` moves some connections to a new net.
What the api cannot take away (a net, an instance) is left standing and listed in `EDIT_LEFT`.
The prototype's `insert` of a whole component file is `add_instance(d, name, kind,
source=FILE)`; its `merge` of whole factories into one plot is a source that instances both.
Example: on corpus `hourglass-8to8` each edit is routed and judged (see the pass 50 note).

**checks** (the prototype's `tools/isotropy.py` and golden step files). `isotropy(source, *,
options, rots=(1, 2, 3))` routes a design as written and turned by each quarter turn and names
the first difference of each turn after turning it back (`turned`): verdict, net table, route
pieces by name, where each piece stands (G26). The turned design is made from the source text
(`turn_source`, `turned_copy` into a scratch folder) and checked against `turned` of the
written design's entities before routing. `golden_record(design, routed, judged)`,
`golden_write(path, record)` and `golden_compare(path, record)` keep a build's step outputs
(layout digest and entity counts, verdict, per-net judge table, route records) and name the
first difference in words. Example: `hourglass-8to8` prints "rot 1: the same up to the turn"
for each turn; the golden of an inserters-only build against an express one names the belts.

**hierarchy** (B9, pass 44's recipe). `route_hierarchy(source, *, options, kinds=None,
committed=None)` routes each distinct module kind once (`route_module`), pastes its routes at
each copy (`paste_routes`) and routes the top (`route`). By default the copies are the outermost
module instances that own nets; `copies_to_route(design, kinds)` says which. Example: corpus
`bay-redbay` (one `RedChain`, two copies): one kind routed alone, 174 pieces pasted, the same
verdict and entity count as the flat route.

**bill** (the prototype's `material`, `buildstock`, `cost.item_cost` and the design-time part
of `capital`). One shape, `Bill` (lines of item, count, bucket and raw-unit value; raw
resources; intermediates; `table()` and `headline()`), for three questions: `bill_of(*layouts)`
(each entity's placing item, the catalog's `placed_by`, and the modules its `items` attribute
inserts), `added(before, after)` (what a stage adds; what it removes is in the notes) and
`bill_from({item: n})`. `raw_cost(bill, *, stock=(), machines=None, recipes=None)` expands it
through `ratio`, the toolkit's own rate planner, so a recipe is chosen as `ratio` chooses it
(the item's own recipe, then the oil recipes it prefers, else the first, with a
`several-recipes` note; a multi-product recipe's other products are `ratio`'s `also` and are
not credited), stopping at `stock`. Values are the prototype's raw units: every raw resource
1, a fluid 0, furnaces planned electric so a plate carries no fuel (`item_value`: an iron plate
1, a gear 2, a green circuit 2.5, an assembling-machine-2 54). Buckets are the prototype's:
productive (assemblers, furnaces, drills, labs, silos, beacons, and their modules), robots,
infrastructure. `payback(design, layout)` gives the productive capital per unit of output and
the payback in the design's own output (`rate_plan`'s end rates valued in raw units).
`as_filters(bill)` is the library `Bill` module's `bill=`. `tech_value(name)` prices a
technology's packs; `tech_total(name, researched=())` sums it with every prerequisite not yet
researched (packs, lab-seconds, trigger technologies listed, raw units).
`standing_capital(record)` values what a play's record says stands at each interval. Example:
corpus `chain-redchain` is "132,020 raw units, of which 116,340 productive capital, 15,680
infrastructure", 13,961 raw units per red pack a second, payback 78 minutes; the story's stages
one headline each.

**quality** (the prototype's `fk quality`). `one_craft(recipe, *, at, quality, productivity)`
and `recycling_loop(recipe, target, *, quality, productivity, final_productivity,
recycler_quality, rate)`: the prototype's exact one-pass loop (ingredients, crafts, made, kept,
recycled per tier; crafts' worth of ingredients per target item). The recipe amounts and the
recycler's return (0.25 for gears) come from the `Catalog`; the quality roll, the tier names and
the modules' effects are not in the api, so `roll=` and `tiers=` are parameters whose defaults
raise `NotImplementedError` (gap below). With the game's roll passed in, gears to legendary
with quality 10% take 1,211.72 crafts' worth, the prototype's figure.

**capital** (the prototype's `capital.score`). `score(reads)` prices each capital read a plan's
record carries (`fk.api.capital_reads(record)`, pass 51: raw counts taken while the plan runs)
with `bill.item_value` and sorts it into the prototype's buckets: working (production entities
and their modules times the share of the time they ran: the read's `run_s / (count x
seconds)`, at most 1, else by status; drills, labs and beacons by status; robots in the air;
technology in use; the research under way by its progress), idle (items wherever they sit, the
part of a machine that stood, robots in roboports, technology nothing uses) and left out (the
read's `infra`, reported only). Each `Score` has the headline working / (working + idle) and
the doubling time of working capital since the first read. Example (the record shape's own
example read, after a first read by status): "tick 3600: capital 10.3% working", "tick 7200:
capital 12.2% working (392 of 3,216 raw units; 56 infrastructure left out); working capital
doubles in 3.4 min" (50 docked robots are most of the idle part).

## Capital: where each figure comes from

Words: a *live game* is a real-time game that moves forward and is not meant to be tick
accelerated; a plan's game (the planner, where a play can be undone and tried again) is not
one. Design-time (from layouts and the catalog, `bill`): the raw-unit price of every item and
technology, a layout's and a stage's value split into productive capital and infrastructure,
capital per unit of output and payback. From a plan's record (`capital.score`): each machine's
share of the time it ran, the items held anywhere, robots in the air against docked: the
capital reads the record is gaining. Before those reads, the K19 record holds stands per
entity, robots busy and idle, research done and made/used totals: `bill.standing_capital`
values what stands from it and the doubling time of the productive part.

## Gaps in the api (each stubbed or worked around; the owner decides)

- `remove_net(design, net)`, `remove_connection(design, net, port)`, `remove_instance(design,
  path)`: an edit that takes a net or a chest away (chests_to_net, undoing an insert) leaves it
  standing; `alter` can empty a net but not remove it, and does not work out the joined nets
  again (the recipes follow it with `add_connection`/`add_net`, which do).
- `rename_net(design, net, name)` (or `alter(..., path=)`): a joined net keeps the first name.
- `add_connection(..., items=)`: a library `Chest` writes no items on its ports (in source the
  net says what it holds); a script must `alter` the port's items first.
- `set_entity(design, key, field, value)`: the script form of a `set` line (a requester chest's
  request, a filter); `net_to_chests` leaves the requester with no request.
- A way to turn a design: `turned_design(design, rot)` or `elaborate(source, at=Transform)`:
  isotropy turns the source text instead.
- `route_module(..., design=)` or `route_module(..., rates=)`: `alone` repeats route_module's
  three steps to write rates on the ports first.
- `Oracle(folder=...)` / `measure(..., name=, folder=)`: the oracle always makes a fresh
  `C:\fk\.game\oracle-oracle-*` folder with free ports and deletes it; a caller cannot name
  its folder.
- `quality_roll(quality, effect, top=None) -> {quality: p}`, `qualities()` (tiers with level,
  next, chain probability), `module_effects(module, quality="normal") -> {speed, productivity,
  quality}`: the quality calculator's facts (`fk.facts.quality`), which `ratio` also lacks.
