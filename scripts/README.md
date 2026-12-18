# scripts: make-script recipes

Python a make script can import (`from scripts.alone import alone`) or copy. Each module uses
only `fk.api` (B18; `tests/test_compile_api.py` and `tests/test_scripts_p50_imports.py` check it),
and each runs its own example on a corpus design: `cd C:\fk` then `python -m scripts.<name>`.

**alone** (the prototype's `alone`, `fk lab`, `standin`). `alone(source, kind, params=None, *,
rates=None, options=Options(), committed=None, game=None, research=None, ticks=3600)` compiles one
module kind by itself in its own frame (B9: what `route_module` does, step by step so rates can
be written first), judges it, and with `game="routed"` measures the routed layout in a private
game (`measure`) or with `game="lua"` takes the design's own figure (`lua_mode`). `rates`
({port: items/s}) are written on the module's edge ports (`alter(..., rate=, rate_written=True)`),
so the ask table, the judge and the oracle's stand-ins (a chest and loader at each loose edge
port, metered or capped at the rate, O2) all use them. Returns `Alone(design, table, routed,
judged, measured={port: (asked, got)}, measurement, lines)`. Example: `alone(corpus
chain-redchain, "FurnCell", {"plate": "iron-plate", "ore": "iron-ore"}, rates={"ore_in": 2,
"pl_out": 1.19})` prints "FurnCell alone: 10 entities, complete". Measured in a private game
(`game="routed"`, 2.1.27, research all, 12 s, steady after 10,800 ticks): `.pl_in` asked
1.190 got 1.189, `.pl_out` asked 1.190 got 1.189, `.ore_in` asked 1.062 got 0.017, `.ore_out`
asked 0 got 0.017. The furnace made nothing: the stand-in at `.pl_in` fills the plate belt at the
1.19/s the cell passes on in its stack, so the furnace's output has no room. A cell measured alone
wants `rates={"pl_in": 0, ...}`: nothing comes down a stack's first cell.

**netedit** (the prototype's `split-to-chest`, `net-to-chests`, `chests-to-net`, `insert`,
`merge`). Edits of a `Design` between steps, each returning a new design: `split_to_chest(d, net,
name, at, *, role="consumer", entity="iron-chest")` adds a chest as one more end;
`insert(d, net, name, kind, at, *, params=None, inp=None, out=None, consumers_of=None)` puts a
module (a `Buffer`, a `Chest`, a balancer...) in the middle of a net; `net_to_chests(d, net,
provider=(name, at), requester=(name, at))` cuts a net into a robot hand-off through a provider
and a requester chest; `chests_to_net(d, provider, requester)` joins the two nets back into one;
`merge_nets(d, a, b, name, at, *, item=None, rot=0)` puts two nets onto one belt through the
library's lane `Merge`; `split_net(d, net, ports, name)` moves some connections to a new net.
`undo_insert(d, net, name)`, `undo_split_to_chest(d, name)` and `chests_to_net` remove what the
edit added (`remove_net`, `remove_instance`): on hourglass-8to8 each undo gives back the design
as written and `EDIT_LEFT` (what is left for the player: a requester's request) is empty after
them. `rename_net(d, net, name)` is a script helper.
The prototype's `insert` of a whole component file is `add_instance(d, name, kind,
source=FILE)`; its `merge` of whole factories into one plot is a source that instances both.
Example: on corpus `hourglass-8to8` each edit is routed and judged (see the pass 50 note).

**checks** (the prototype's `tools/isotropy.py` and golden step files). `isotropy(source, *,
options, rots=(1, 2, 3))` routes a design as written and turned by each quarter turn and names
the first difference of each turn after turning it back (`turned`): verdict, net table, route
pieces by name, where each piece stands (G26). The turned design is made from the source text
(`turn_source`, `turned_copy` into a scratch folder) and checked against `turned` of the
written design's entities before routing. `golden_record(design, routed, judged)`,
`golden_write(path, record)` and `golden_compare(path, record)` keep a compile's step outputs
(layout digest and entity counts, verdict, per-net judge table, route records) and name the
first difference in words. Example: `hourglass-8to8` prints "rot 1: the same up to the turn"
for each turn; the golden of an inserters-only compile against an express one names the belts.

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
corpus `chain-redchain` is "133,852 raw units, of which 116,340 productive capital, 17,512
infrastructure", 13,961 raw units per red pack a second, payback 78 minutes; the story's stages
one headline each.

**Pricing rules** (card 0036: kept, printed with every table). `Rules(raw=1.0, fluid=0.0,
machines={"smelting": "electric-furnace"}, military=0.25, weights={})` in `bill.py`; `DEFAULT`
is the prototype's figures. Every pricing call takes `rules=` (`item_value`, `raw_cost`,
`Bill.headline/table/buckets/under`, `payback`, `tech_value`, `tech_total`,
`standing_capital`, `capital.score`, `capital.score_read`); the price cache is keyed by the
rules, and a `Bill`, `Payback`, `TechTotal` or `Score` keeps the rules it was priced with. Every
headline is two lines, the second naming the rules: "priced with: a raw resource 1, a fluid 0;
furnaces electric (no fuel); military-only technology x0.25" (a weight adds ", crude-oil 0.1";
`machines={}` reads "machines as ratio chooses them (furnaces burn fuel)"). A raw resource the
rules price at 0 is named once in the notes with its quantity ("362,084 crude-oil priced at 0").
Example: chain-redchain is 133,852 raw units by default and 170,061 with
`Rules(weights={"crude-oil": 0.1})`; an iron plate is 1 with electric furnaces and 1.072 when
furnaces burn coal. The military weight changes the line but no figure today: the api's
`technologies()` carries only the hand and belt-stack effects, so no technology reads as
military-only.

**quality** (the prototype's `fk quality`). `one_craft(recipe, *, at, quality, productivity)`
and `recycling_loop(recipe, target, *, quality, productivity, final_productivity,
recycler_quality, rate)`: the prototype's exact one-pass loop (ingredients, crafts, made, kept,
recycled per tier; crafts' worth of ingredients per target item). The recipe amounts and the
recycler's return (0.25 for gears) come from the `Catalog`; the roll, the tiers and the modules'
effects from the api (`quality_roll`, `qualities`, `module_effects`, card 0035; `roll=` and
`tiers=` stay parameters for another rule). `effects_of(modules)` sums a machine's modules.
Example: four quality-module-3 give quality 0.1 and speed -0.2; one craft of gears at 10% makes
0.9 normal, 0.09 uncommon, 0.009 rare, 0.0009 epic, 0.0001 legendary; gears to legendary at
10%/10% take 1,211.72 crafts' worth of normal ingredients, the prototype's figure.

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

## What entered the api, what stays a script helper (card 0035, the owner)

Entered the api: `remove_net(design, net)` and `remove_instance(design, path)` (B12), and the
quality facts `quality_roll(quality, effect, top=None)`, `qualities()` and
`module_effects(module)`. So an undo leaves nothing (`chests_to_net`, `undo_insert`,
`undo_split_to_chest`), and `quality.py` runs on the game's facts.

Script helpers by the owner's decision, not api calls:
- taking one connection away: `alter(design, net, connections=...)` (the recipes follow it with
  a call that works the joins out again);
- `netedit.rename_net(design, net, name)`: the new net added, the old removed;
- a connection's items: `netedit._carrying` gives a library `Chest`'s ports the net's items
  before `add_connection` (in source the net says what a chest holds);
- a `set` line from a script: `patch(layout, design, name, module=..., set=...)` on the layout
  (`net_to_chests` leaves a requester chest's request to the player; `EDIT_LEFT` says so);
- a turned design: `checks.turn_source` / `turned_copy` (or one module placed `@ rot r`);
- a module routed with changed ports: `alone` does `route_module`'s three steps by hand.

Dropped: naming the oracle's folder. `measure` makes its own temporary folder under
`C:\fk\.game` with free ports, stops its own server and deletes the folder.
