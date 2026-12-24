# The API of a make script

Generated from `fk/api.py` by `tools/api_doc.py` (B18): do not edit by hand.

```python
from fk.api import *
```

Each step is a function from documented data to documented data (B8); a step never changes what it was given (B19). A design problem comes back as a `Finding` in the result, never as an exception (B16); only `Misuse` and `Broken` raise. Under `fk compile` every step is wrapped by the run context (B20); run bare, the same call returns the same value (B21).

## The steps (B8)

### `asks`

```python
asks(design, *, policy=automatic, catalog=None, not_flowing=()) -> AskTable
```

The ask table of a design.

### `plan_routes`

```python
plan_routes(design, layout, table, *, units=(), options: Options = Options(effort=Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=()), share=Scoped(default=True, modules=(), nets=()), keep_off=frozenset(), obstacles=Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=()), work=None, only=None, skip=(), cross=Scoped(default=(), modules=(), nets=()), leave=Scoped(default=False, modules=(), nets=())), unit: str | None = None, catalog=None) -> st.Plan
```

Classify standing routes and seeds against the judge (S2, S4, S5, H2, H4).

### `lay_tracks`

```python
lay_tracks(design, layout, *, train: float = 24, keep_off=(), catalog=None) -> Tracked
```

Lay the track that joins the rail ports of each line of a train net where no rails join them yet, and stand the signals where rail ports are crossed (RL9-RL12).

### `route`

```python
route(design, layout, table, *, units=(), options: Options = Options(effort=Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=()), share=Scoped(default=True, modules=(), nets=()), keep_off=frozenset(), obstacles=Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=()), work=None, only=None, skip=(), cross=Scoped(default=(), modules=(), nets=()), leave=Scoped(default=False, modules=(), nets=())), plan=None, store=None, stop=None, progress=None, catalog=None) -> Routed
```

Route a whole design.

### `route_unit`

```python
route_unit(design, layout, table, unit: str, *, units=(), records=(), options: Options = Options(effort=Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=()), share=Scoped(default=True, modules=(), nets=()), keep_off=frozenset(), obstacles=Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=()), work=None, only=None, skip=(), cross=Scoped(default=(), modules=(), nets=()), leave=Scoped(default=False, modules=(), nets=())), plan=None, store=None, stop=None, progress=None, catalog=None, _before=None, _only=None) -> Routed
```

Route the nets of one unit ("" is the top level) on ``layout``.

### `route_net`

```python
route_net(design, layout, table, net: str, *, units=(), records=(), options: Options = Options(effort=Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=()), share=Scoped(default=True, modules=(), nets=()), keep_off=frozenset(), obstacles=Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=()), work=None, only=None, skip=(), cross=Scoped(default=(), modules=(), nets=()), leave=Scoped(default=False, modules=(), nets=())), plan=None, stop=None, catalog=None) -> Routed
```

Route one net on ``layout``, leaving every other route as it stands.

### `judge`

```python
judge(design, layout, table, *, routed=None, options=None, catalog=None, unit: str | None = None, only: str | None = None, _scope: bool = True) -> Judged
```

Judge every net of a design on a layout against the ask table.

### `judge_unit`

```python
judge_unit(design, layout, table, unit: str, **kw) -> Judged
```

Judge one unit alone, on the same basis as in place (A8, B9).

### `judge_net`

```python
judge_net(design, layout, table, net: str, **kw) -> Judged
```

Judge one net (B9). The router's own test of a standing route (S2).

### `ends`

```python
ends(design, layout, table=None, *, catalog=None) -> Ends
```

Find every end and report it (E1).

### `place_poles`

```python
place_poles(layout, targets=None, *, ids=None, pole='small-electric-pole', standing=(), switches=(), keep_off=frozenset(), name='power', catalog=None) -> Cover
```

Place poles so every target on the grid is in a pole's supply area (Q4): what runs on electricity and what feeds it (a generator, a solar panel, an accumulator, an energy interface: ``areas.on_the_grid``), so a factory's source stands on its network.

### `place_roboports`

```python
place_roboports(layout, mode=None, targets=None, *, roboport='roboport', standing=(), keep_off=frozenset(), name='robots', catalog=None) -> Cover
```

Place roboports so robots serve ``layout``. The cover's ``layout`` holds the roboports it placed (keys ``+<name>/...``); ``merge`` joins it to the layout a plan pastes.

### `place_beacons`

```python
place_beacons(layout, wants, *, beacon='beacon', modules=(), standing=(), keep_off=frozenset(), name='beacons', catalog=None) -> Cover
```

Place beacons. ``wants`` is {machine key: number of beacons asked for it}. ``standing`` beacons are worked around and counted (Q3).

### `place_wires`

```python
place_wires(design, layout, *, pole='small-electric-pole', keep_off=frozenset(), ride=False, span=None, ride_off=None, catalog=None) -> Wired
```

Place every wire of the design onto a layout.

### `checks`

```python
checks(design, layout, *, run=None, catalog=None, ground=None) -> Checked
```

Run the named checks (default: every one of ``CHECKS``) and gather their findings. ``ground``: a terrain the script hands over for the ground check (Z9); without one that check finds nothing.

### `patch`

```python
patch(layout, design, name: str, *, module: str, cell=None, expect: str | None = None, targets=None, set=None, replace=None, remove: bool = False, catalog=None) -> Patched
```

Apply one patch to a layout: one step, whatever the number of its targets.

### `write_layout`

```python
write_layout(layout, path: str, *, catalog=None) -> Written
```

Write a layout's canonical text to ``path``. Raises ``InvariantError`` for a layout that breaks an invariant: the only thing that stops a compile by itself (I1, J6).

### `picture`

```python
picture(layout, path: str, *, design=None, box=None, zoom: int = 64, margin: int = 2, terrain=None, empty: bool = False, catalog=None, factorio: str | None = None) -> Picture
```

Draw a layout and write an image file (``.png`` or ``.jpg``).

### `draw`

```python
draw(layout, path=None, *, box=None, zoom=12, blocks=False, modules=True, catalog=None) -> Drawing
```

Draw a layout as a plan, an SVG file (V10). No game is needed.

### `ratio`

```python
ratio(item: str, rate: float, *, machines=None, modules=None, beacons=None, recipes=None, raw=(), mining_productivity: int = 0, catalog=None) -> Ratio
```

The machines and raw inputs ``rate`` items per second of ``item`` takes.

### `rate_plan`

```python
rate_plan(design, table=None, *, catalog=None, layout=None, outputs=None, terminal_rates=None, refill=None) -> RatePlan
```

The planned rate of every machine connection of ``design`` in steady state, its outputs taken at their asks (K24, O7). ``table``: the design's ask table (default ``asks(design)``); ``outputs``: {sink port: rate} in place of the table's figures (to plan a design at the rate it makes rather than the rate it asks). terminal_rates maps lab or roboport input ports to {item: assumed demand/s}. refill limits external supplies by {(port, item): items/s}. Both describe conditional flows. Neither changes the oracle or proves physical delivery.

## Checks as calls (B10, Q11)

### `check_power`

```python
check_power(layout, targets=None, *, ids=None, switches=(), catalog=None) -> tuple
```

The same findings from a layout as it stands, whatever placed it (Q11, B10).

### `check_robots`

```python
check_robots(layout, mode=None, targets=None, *, catalog=None) -> tuple
```

The same findings from a layout as it stands (Q11). An entity with a condition on the logistic network is a target of the logistic mode (Y12).

### `check_beacons`

```python
check_beacons(layout, wants, *, catalog=None) -> tuple
```

The same findings from a layout as it stands (Q11). Every beacon of the layout counts.

## Searching and changing step data (B11, B12, B13)

### `search`

```python
search(data, *, net=None, role=None, kind=None, area=None, path=None, name=None, catalog=None) -> tuple
```

The rows of ``data`` that match every filter given.

### `add_instance`

```python
add_instance(design, name, kind, params=None, *, at, parent='', catalog=None, source=None)
```

A new instance in a design (B12): ``name = kind<params> @at`` written inside ``parent`` (an instance path; "" is the top level), as the line would elaborate there. Returns a new design; the one given is unchanged (B19).

### `add_net`

```python
add_net(design, name, drivers, consumers, *, reach=None, scope='')
```

A new net (B12). ``drivers`` and ``consumers`` are port paths.

### `add_connection`

```python
add_connection(design, net, port, role, *, rate=None, intermittent=False)
```

A driver or a consumer added to a net that already stands (N6). A bus is a net built this way: inputs and outputs added to a net that has them.

### `alter`

```python
alter(design, path, **fields)
```

An instance, a port or a net with some fields replaced (B12).

### `remove_net`

```python
remove_net(design, net)
```

A design without the net ``net`` (B12; card 0035): its connections, its seeds and its ``unroute`` mark go with it, and the nets it was joined with are worked out again (J7). A route piece of it in a committed layout is left out of the next standing layout (``standing_layout``: a piece of a net the design no longer has). The ports it met stay. A net that is not in the design is a misuse (B16). Returns a new design (B19).

### `remove_instance`

```python
remove_instance(design, path)
```

A design without the instance ``path`` and everything inside it (B12; card 0035): its instances, ports, own nets, entities, layout rows, wires, settings, seeds and data. Every connection at one of its ports is taken out of the net that had it; a net left with no connection stays standing, empty (the script removes it with ``remove_net`` if it wants it gone), and the nets are joined again (J7). An instance that is not in the design is a misuse (B16). Returns a new design (B19); its node stays in the coordinate tree, referenced by nothing.

### `not_flowing`

```python
not_flowing(design, *, machines=(), nets=())
```

Mark machines or nets as not flowing for a judgement (Y11): what a circuit switches off. Returns the set to hand to ``asks(design, not_flowing=...)``: net paths, and the paths of the ports that stand on the machines (entity keys, or instance paths for every machine inside). The ask table leaves them out.

### `automatic_ask`

```python
automatic_ask(net, own: dict) -> dict
```

One net's figures.

## What stands (S4, S5, S6)

### `seed`

```python
seed(design, net, entities)
```

These pieces stand, and the toolkit completes the route around them (S4): the script call with the meaning of the ``seed`` line. ``entities`` are ``Entity`` values in the design's node, or entity lines. A piece two nets share (the belt of a lane pair, H4) is seeded under both, ``net`` written ``a|b`` as the layout names it: it stands for both nets.

### `unroute`

```python
unroute(design, net)
```

Discard the route (S4).

### `hold`

```python
hold(design, net)
```

The net's whole current route becomes the player's (S5).

### `unhold`

```python
unhold(design, net)
```

Give a held route back to the toolkit (S5).

### `seed_lines`

```python
seed_lines(layout, net: str) -> tuple
```

A net's route in ``layout`` as ``seed NET: <entity line>`` lines, in key order.

### `standing_layout`

```python
standing_layout(design, committed=None)
```

The layout a route step starts from (S2, U1): the design's own entities as they are now, with the routes that stand in the committed layout (a ``Layout``, a ``.fkp`` path, or None for nothing standing). A route piece of a net the design no longer has is left out; a player's entity is taken from the design, never from the committed file (S3).

## Layouts (B4, G17, Q2)

### `select`

```python
select(layout, design, paths, *, covers=(), nets=None, anchors=())
```

The layout holding only the instances a script names by path (B4, M3, K15): the entities of those instances and of the instances below them, explicit entity keys in anchors, the routes of the nets whose every connection is inside them (or exactly the nets ``nets`` names), the covers named, the wires both of whose ends are kept, and the ``inst`` rows of the instances kept. A path that names no instance, a net the design and the layout lack, or a cover the layout lacks is ``Misuse``.

### `merge`

```python
merge(base, other)
```

``other``'s rows added to ``base`` (Q2: a cover added to a factory's layout). ``other``'s entities are read in ``base``'s system (a layout of another system must be placed instead). A key or an instance both have is ``Misuse``.

### `place_into`

```python
place_into(into, layout, x: int, y: int, rot: int = 0, prefix: str = '', design=None)
```

``layout`` placed into ``into`` at ``@(x, y, rot r)`` (G17): the layout's cell (0, 0) on cell (x, y), the layout turned about it. Each entity record's cell turns and moves and its direction adds (G18); an instance's origin moves the same way and its turn adds. With a ``prefix`` (the placed layout's own instance path in ``into``) every path of it is put under the prefix: instances, nets, keys, wire nets and the nets an entity names; covers keep their names and join. A key or an instance both layouts have is ``Misuse``.

### `place_routes`

```python
place_routes(into, layout, design, path: str)
```

The route pieces of ``layout`` (a module routed alone, ``fk.api.route_module``, in the module's own frame) placed into ``into`` at the copy ``path`` of ``design``: at that instance's origin and turn (G17, G18, G26), named by the nets the design's router reads for that copy's parts (``place_into``'s ``design=``). Only route pieces come across: the copy's own entities are the design's already. A path that names no instance is ``Misuse``.

### `turned`

```python
turned(layout, rot: int)
```

A layout turned ``rot`` quarter turns clockwise about its origin (G26), in a node of its own. Entities' cells turn and their directions add; an instance's origin turns and its turn adds (its area stays in its own cells); nets, covers and wires are as they were.

### `read_layout`

```python
read_layout(path: str, design=None) -> Layout
```

A ``.fkp`` file -> a ``Layout``. With ``design`` the layout stands in the design's root (its origin is the design's origin), so every step that takes (design, layout) reads it.

### `power_ids`

```python
power_ids(design, layout) -> dict
```

{entity key: power net id} for every entity of a layout that belongs to an instance: what the power cover takes as input (M31).

### `power_switches`

```python
power_switches(design) -> tuple
```

((switch entity key, connector, power net id), ...) for every written power port: what the power cover serves with a copper wire to that side of the switch (Q12).

### `power_poles`

```python
power_poles(layout, *, power=None, network=None, serving=None, catalog=None) -> tuple
```

The keys of the layout's power poles (every electric pole a wire does not own: the covers' and the player's), in natural order: all of them, or those of power net id ``power`` (the pole's ``power`` attribute, else ``"0"``, M26), or those of the electric network the pole ``network`` stands on (joined by the layout's copper rows, Q6), or those whose supply area holds a cell of an entity of the instance ``serving`` or below it (Q4). Given together, a pole must meet each. What a script gives ``place_wires(span=...)``.

## Data shapes

### `Stopped`

The compile was stopped: by a stop request (B6) or by the script's own choice (J6).

### `Checked`

Checked(ran: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `ran` | `tuple` | `()` |

### `Patched`

Patched(layout: 'object' = None, hit: 'bool' = False, name: 'str' = '', missed: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `layout` | `object` | `None` |
| `hit` | `bool` | `False` |
| `name` | `str` | `''` |
| `missed` | `tuple` | `()` |

### `Written`

Written(path: 'str' = '', entities: 'int' = 0, sha: 'str' = '', *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `path` | `str` | `''` |
| `entities` | `int` | `0` |
| `sha` | `str` | `''` |

### `Finding`

One thing a step found, as data.

| field | type | default |
|---|---|---|
| `code` | `str` |  |
| `where` | `str` |  |
| `msg` | `str` |  |
| `line` | `int | None` | `None` |
| `file` | `str` | `''` |
| `step` | `str` | `''` |
| `cls` | `str` | `''` |
| `advice` | `str` | `''` |
| `warning` | `bool` | `False` |

### `Misuse`

A call used wrongly: an option it does not have, a path that names nothing (B16).

```python
Misuse(msg: str = '', *args, advice: str = '')
```

### `Broken`

An invariant of the toolkit broke (B16, J6, I1). The only thing beside unreadable source that stops a compile by itself.

### `Cell`

A position.

```python
Cell(x, y, node)
```

### `Step`

A move between cells or an outward normal: turned, never moved.

```python
Step(x, y, node)
```

### `Dir`

The game's 16-way direction.

```python
Dir(d, node)
```

### `Edge`

A cell and a side of it. ``other()`` is the same edge by its other name; ``same`` says whether two names name one edge.

```python
Edge(x, y, side, node)
```

### `Box`

A closed pair of cells: columns x0..x1 and rows y0..y1, both ends included.

```python
Box(x0, y0, x1, y1, node)
```

### `Cells`

A set of cells: a shape, a footprint that is not a box.

```python
Cells(cells, node)
```

### `Piece`

An entity record: its origin cell and its direction (None for one that has none; it reads as north and a turn gives it one).

```python
Piece(x, y, d, node)
```

### `Transform`

``@(x, y, rot r)``: c -> turn(c, rot) + (x, y).

| field | type | default |
|---|---|---|
| `x` | `int` | `0` |
| `y` | `int` | `0` |
| `rot` | `int` | `0` |

### `Node`

A named coordinate system: a parent and a local ``Transform`` in it. The root has none.

```python
Node(name: str, parent: 'Node | None' = None, local: Transform | None = None)
```

### `Design`

The elaborated design: the netlist of B8.

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `name` | `str` | `''` |
| `root` | `Node | None` | `None` |
| `instances` | `object` | `{}` |
| `ports` | `object` | `{}` |
| `nets` | `object` | `{}` |
| `power_nets` | `tuple` | `()` |
| `power` | `object` | `{}` |
| `signals` | `object` | `{}` |
| `wires` | `object` | `{}` |
| `settings` | `tuple` | `()` |
| `seeds` | `tuple` | `()` |
| `unroute` | `tuple` | `()` |
| `layout` | `object` | `None` |
| `values` | `tuple` | `()` |
| `files` | `tuple` | `()` |
| `area` | `object` | `None` |
| `data` | `object` | `{}` |
| `rail_ports` | `object` | `{}` |
| `tracks` | `tuple` | `()` |

### `Instance`

One instance (M5): a kind, its parameters, its origin cell and its turn.

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `kind` | `str` |  |
| `of` | `str` |  |
| `params` | `tuple` | `()` |
| `parent` | `str | None` | `None` |
| `at` | `Transform` | `Transform(x=0, y=0, rot=0)` |
| `area` | `object` | `None` |
| `line` | `int` | `0` |
| `file` | `str` | `''` |
| `data` | `object` | `{}` |
| `buffer` | `bool` | `False` |

### `Port`

Where a module meets what is outside it (M14, M16-M20).

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `kind` | `str` |  |
| `instance` | `str` | `''` |
| `name` | `str` | `''` |
| `way` | `str | None` | `None` |
| `items` | `tuple` | `()` |
| `edge` | `Edge | None` | `None` |
| `side` | `str | None` | `None` |
| `lane` | `str | None` | `None` |
| `cells` | `Cells | None` | `None` |
| `entity` | `str | None` | `None` |
| `connector` | `str | None` | `None` |
| `rate` | `float | None` | `None` |
| `rate_written` | `bool` | `False` |
| `machine` | `str | None` | `None` |
| `fluid` | `bool` | `False` |
| `line` | `int` | `0` |
| `data` | `object` | `{}` |

### `Net`

A named set of connections that items or fluid must travel between (N1, M23).

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `scope` | `str` | `''` |
| `connections` | `tuple` | `()` |
| `reach` | `str | None` | `None` |
| `hold` | `bool` | `False` |
| `limited` | `bool` | `False` |
| `fluid` | `bool` | `False` |
| `joined` | `str` | `''` |
| `owner` | `str` | `'source'` |
| `line` | `int` | `0` |
| `data` | `object` | `{}` |
| `limit` | `str | None` | `None` |
| `sushi` | `bool` | `False` |

### `Connection`

One place where a net meets a port (N1): a driver or a consumer, its items and what was written about its ask (A5, A6). The figure itself is the ask table's (A3), not this.

| field | type | default |
|---|---|---|
| `port` | `str` |  |
| `role` | `str` |  |
| `items` | `tuple` | `()` |
| `rate` | `float | None` | `None` |
| `intermittent` | `bool` | `False` |
| `duty` | `float | None` | `None` |
| `line` | `int` | `0` |

### `PowerNet`

A power net id and the power ports in it (M26). Two things are electrically apart exactly when their ids differ. ``switch`` is the switch port the net was written to reach, if any.

| field | type | default |
|---|---|---|
| `id` | `int` |  |
| `name` | `str` |  |
| `ports` | `tuple` | `()` |
| `switch` | `str | None` | `None` |

### `Signal`

A signal of the design and the game signal it came to (Y1, Y2).

| field | type | default |
|---|---|---|
| `name` | `str` |  |
| `game` | `str | None` | `None` |
| `pinned` | `bool` | `False` |
| `scope` | `str` | `''` |
| `line` | `int` | `0` |

### `WireNet`

One wire network of one colour (Y3), after wires that meet at wire ports are joined.

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `colour` | `str` |  |
| `drivers` | `tuple` | `()` |
| `readers` | `tuple` | `()` |
| `line` | `int` | `0` |

### `WireEnd`

One end of a wire, resolved (Y4): an entity key of ``Design.layout`` and its connector.

| field | type | default |
|---|---|---|
| `entity` | `str` |  |
| `connector` | `str` | `''` |
| `via` | `str | None` | `None` |

### `Setting`

``set ENTITY: field = value`` after parameters and signal names are put in (M28, Y8, R4). It is already on the entity in ``Design.layout``; this is the record of where it came from.

| field | type | default |
|---|---|---|
| `entity` | `str` |  |
| `field` | `str` |  |
| `value` | `object` |  |
| `line` | `int` | `0` |

### `Seed`

A route piece the player owns, from a ``seed`` line or a script call (S4).

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `name` | `str` |  |
| `piece` | `object` |  |
| `attrs` | `tuple` | `()` |
| `line` | `int` | `0` |

### `RailPort`

Where the track crosses the edge of a module (RL5). ``tracks`` is ((lane, way, (Edge, Edge)), ...): a track is two tiles wide, so it crosses the edges of two cells; ``way`` is ``in``, ``out`` or ``both``. ``fk.rail.ports`` gives the points and headings. Or the end of a track at a train stop of the module (RL9): ``stop`` is that entity's key, and the edge is the one the front of a stopped train stands at.

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `instance` | `str` | `''` |
| `name` | `str` | `''` |
| `tracks` | `tuple` | `()` |
| `stop` | `str` | `''` |
| `line` | `int` | `0` |
| `file` | `str` | `''` |

### `Track`

One line of a train net (RL6): a train can drive between any two of ``ports`` or, where ``to`` names some of them, from each of ``start`` to each of those. ``net`` is the net's path, the same for every line of the name; ``joined`` is its network, named by the outermost net (RL7). ``made``: joined where two rail ports meet, with no line written.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `scope` | `str` | `''` |
| `ports` | `tuple` | `()` |
| `wait` | `bool` | `False` |
| `made` | `bool` | `False` |
| `joined` | `str` | `''` |
| `start` | `tuple` | `()` |
| `to` | `tuple` | `()` |
| `line` | `int` | `0` |
| `file` | `str` | `''` |

### `Layout`

A layout: every entity, with what its keys resolve against.

| field | type | default |
|---|---|---|
| `name` | `str` | `''` |
| `node` | `Node | None` | `None` |
| `entities` | `object` | `dict()` |
| `insts` | `object` | `dict()` |
| `nets` | `tuple` | `()` |
| `covers` | `tuple` | `()` |
| `wires` | `tuple` | `()` |
| `area` | `object` | `None` |

### `Entity`

One entity (L1): its key, its name, its origin cell and direction, its attributes.

| field | type | default |
|---|---|---|
| `key` | `str` |  |
| `name` | `str` |  |
| `piece` | `Piece` |  |
| `attrs` | `tuple` | `()` |

### `InstRec`

An instance in a layout: its path, where its origin stands in the layout, and its area in its own cells (I1: an entity outside its module's area).

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `kind` | `str` |  |
| `x` | `int` |  |
| `y` | `int` |  |
| `rot` | `int` | `0` |
| `area` | `object` | `None` |

### `WireRec`

One wire segment between two entities of the layout (Y9, Y13): a circuit wire of a wire net, or a copper wire. ``a`` and ``b`` are entity keys, maybe with a connector (``key.in``); the two ends are in natural key order.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `colour` | `str` |  |
| `a` | `str` |  |
| `b` | `str` |  |

### `AskRow`

One connection's figure (A1): the route must be able to carry this much here, in items per second. ``figure`` 0 means only joining is owed (A6, A9). An intermittent connection is owed its rate alone and is left out of the net's total (A6).

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `port` | `str` |  |
| `role` | `str` |  |
| `items` | `tuple` |  |
| `figure` | `float` |  |
| `source` | `str` |  |
| `intermittent` | `bool` | `False` |
| `own` | `float | None` | `None` |

### `AskNet`

One net's total (A4): what all its connections together must carry at the same time, with no connection above its figure.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `total` | `float` |  |
| `supply` | `float | None` |  |
| `need` | `float | None` |  |

### `AskTable`

AskTable(rows: 'tuple' = (), nets: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `rows` | `tuple` | `()` |
| `nets` | `tuple` | `()` |

### `Options`

The router's options.

| field | type | default |
|---|---|---|
| `effort` | `Scoped` | `Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=())` |
| `share` | `Scoped` | `Scoped(default=True, modules=(), nets=())` |
| `keep_off` | `frozenset` | `frozenset()` |
| `obstacles` | `Obstacles` | `Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=())` |
| `work` | `int | None` | `None` |
| `only` | `tuple | None` | `None` |
| `skip` | `tuple` | `()` |
| `cross` | `Scoped` | `Scoped(default=(), modules=(), nets=())` |
| `leave` | `Scoped` | `Scoped(default=False, modules=(), nets=())` |

### `Effort`

The kinds of effort the router may spend at a connection or along a net (P2).

| field | type | default |
|---|---|---|
| `inserters` | `tuple` | `()` |
| `lanes` | `bool` | `False` |
| `ground` | `bool` | `False` |
| `width` | `bool` | `False` |
| `tier` | `str` | `''` |

### `Obstacles`

Obstacle tiles handed to the router.

| field | type | default |
|---|---|---|
| `blocked` | `frozenset` | `frozenset()` |
| `no_underground` | `frozenset` | `frozenset()` |
| `ug_ends` | `tuple` | `()` |

### `Routed`

The layout with its routes, and what was done for each net and unit.

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `layout` | `object` | `None` |
| `routes` | `tuple` | `()` |
| `units` | `tuple` | `()` |
| `finished` | `bool` | `True` |

### `RouteRec`

One net's route in a routed layout.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `state` | `str` |  |
| `unit` | `str` | `''` |
| `keys` | `tuple` | `()` |
| `host` | `str | None` | `None` |
| `riders` | `tuple` | `()` |
| `cost` | `float | None` | `None` |
| `work` | `int` | `0` |
| `reason` | `str` | `''` |
| `edges` | `tuple` | `()` |
| `posed` | `bool` | `True` |
| `tier` | `str` | `''` |

### `UnitRec`

One unit as routed and stored (M15, B9, U2): its content key and its hull, the cells its entities and routes cover, in the unit's own system.

| field | type | default |
|---|---|---|
| `path` | `str` |  |
| `key` | `str` |  |
| `hull` | `tuple` | `()` |
| `nets` | `tuple` | `()` |
| `reused` | `bool` | `False` |

### `Plan`

Plan(body: 'Block', end: 'tuple | None' = None, start: 'str | None' = None, text: 'str' = '')

| field | type | default |
|---|---|---|
| `body` | `Block` |  |
| `end` | `tuple | None` | `None` |
| `start` | `str | None` | `None` |
| `text` | `str` | `''` |

### `Scoped`

A value for a compile, with overrides for modules (by instance path) and nets (by path).

| field | type | default |
|---|---|---|
| `default` | `object` |  |
| `modules` | `tuple` | `()` |
| `nets` | `tuple` | `()` |

### `Tracked`

The layout with its tracks and their signals.

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `layout` | `object` | `None` |
| `lines_laid` | `tuple` | `()` |
| `junctions` | `tuple` | `()` |

### `TrackRec`

What the step did for one line of a train net.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `ports` | `tuple` |  |
| `state` | `str` |  |
| `joined` | `str` | `''` |
| `length` | `float` | `0.0` |
| `wait` | `bool` | `False` |
| `reason` | `str` | `''` |
| `text` | `str` | `''` |

### `JunctionRec`

A module whose ways meet, and what its signals make of it (RL15).

| field | type | default |
|---|---|---|
| `module` | `str` |  |
| `ways` | `int` |  |
| `pairs` | `int` |  |
| `most` | `int` |  |
| `signals` | `int` |  |
| `laid` | `bool` | `False` |

### `Judged`

Judged(rows: 'tuple' = (), nets: 'tuple' = (), verdict: 'Verdict' = Verdict(complete=True, unrouted=0, leaking=0, design_bound=0, limited=0, unresolved=0, unchecked=0, source=0), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `rows` | `tuple` | `()` |
| `nets` | `tuple` | `()` |
| `verdict` | `Verdict` | `Verdict(complete=True, unrouted=0, leaking=0, design_bound=0, limited=0, unresolved=0, unchecked=0, source=0)` |

### `JudgeRow`

One connection: what was asked and what the route can carry there (A1, A4, A6).

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `port` | `str` |  |
| `role` | `str` |  |
| `asked` | `float` |  |
| `alone` | `float | None` |  |
| `together` | `float | None` |  |
| `met` | `bool` |  |
| `joined` | `bool` | `True` |
| `intermittent` | `bool` | `False` |

### `JudgeNet`

One net's grade on the three things (J1).

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `routed` | `bool` |  |
| `connected` | `bool` |  |
| `leaks` | `tuple` | `()` |
| `asked` | `float` | `0.0` |
| `got` | `float` | `0.0` |
| `met` | `bool` | `True` |
| `cls` | `str` | `''` |
| `bound` | `str` | `''` |
| `reason` | `str` | `''` |
| `where` | `str` | `''` |
| `sushi` | `bool` | `False` |
| `limit` | `str | None` | `None` |
| `shared` | `tuple` | `()` |
| `loose` | `bool` | `False` |

### `Verdict`

The compile's one verdict (J5).

| field | type | default |
|---|---|---|
| `complete` | `bool` |  |
| `unrouted` | `int` | `0` |
| `leaking` | `int` | `0` |
| `design_bound` | `int` | `0` |
| `limited` | `int` | `0` |
| `unresolved` | `int` | `0` |
| `unchecked` | `int` | `0` |
| `source` | `int` | `0` |

### `Ends`

Ends(rows: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `rows` | `tuple` | `()` |

### `EndRow`

EndRow(cell: 'tuple', net: 'str', carrier: 'str', takers: 'tuple', machines: 'tuple', name: 'str' = '', lanes: 'tuple' = (), nets: 'tuple' = (), fed: 'tuple' = (), end: 'bool' = True, leaves: 'tuple' = ())

| field | type | default |
|---|---|---|
| `cell` | `tuple` |  |
| `net` | `str` |  |
| `carrier` | `str` |  |
| `takers` | `tuple` |  |
| `machines` | `tuple` |  |
| `name` | `str` | `''` |
| `lanes` | `tuple` | `()` |
| `nets` | `tuple` | `()` |
| `fed` | `tuple` | `()` |
| `end` | `bool` | `True` |
| `leaves` | `tuple` | `()` |

### `Cover`

A cover: a layout holding only the cover's own entities (keys ``+<name>/...``), and for a power cover its copper wires (``Layout.wires``, Y13).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `name` | `str` | `''` |
| `layout` | `object` | `None` |
| `served` | `tuple` | `()` |
| `networks` | `tuple` | `()` |

### `Wired`

Wired(layout: 'object' = None, placed: 'tuple' = (), failed: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `layout` | `object` | `None` |
| `placed` | `tuple` | `()` |
| `failed` | `tuple` | `()` |

### `Picture`

What the call returns (V1). ``drawn`` is False when the viewer could not start or draw, with the reason in ``why`` (V8).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `drawn` | `bool` | `False` |
| `path` | `str` | `''` |
| `size` | `tuple` | `(0, 0)` |
| `box` | `tuple` | `(0, 0, 0, 0)` |
| `zoom` | `int` | `64` |
| `empty_carriers` | `int` | `0` |
| `why` | `str` | `''` |
| `pieces` | `int` | `0` |
| `entities` | `int` | `0` |
| `built` | `int` | `0` |
| `refused` | `tuple` | `()` |
| `painted` | `int` | `0` |
| `nature` | `int` | `0` |
| `nature_cleared` | `int` | `0` |

### `Drawing`

What the call returns (V10).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `path` | `str` | `''` |
| `box` | `tuple` | `(0, 0, 0, 0)` |
| `entities` | `int` | `0` |
| `svg` | `str` | `''` |

### `Catalog`

Immutable view over the measured prototype catalog.

```python
Catalog(version, entities, recipes, fluid=None)
```

### `Terrain`

The contents of a terrain file, as documented data (Z3, B18). Cells are ``(x, y)`` tuples in the game's cells (G7: cell (x, y) is tile (x, y)).

| field | type | default |
|---|---|---|
| `surface` | `str` |  |
| `box` | `tuple` |  |
| `blocked` | `object` |  |
| `resources` | `object` |  |
| `cliffs` | `frozenset` | `frozenset()` |
| `trees` | `frozenset` | `frozenset()` |
| `rocks` | `object` | `None` |
| `nests` | `object` | `None` |
| `ungenerated` | `frozenset` | `frozenset()` |
| `properties` | `object` | `None` |

### `Ratio`

Ratio(item: 'str' = '', rate: 'float' = 0.0, rows: 'tuple' = (), raw: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `item` | `str` | `''` |
| `rate` | `float` | `0.0` |
| `rows` | `tuple` | `()` |
| `raw` | `tuple` | `()` |

### `RatioRow`

RatioRow(item: 'str', recipe: 'str', machine: 'str', count: 'float', rate: 'float', also: 'tuple' = ())

| field | type | default |
|---|---|---|
| `item` | `str` |  |
| `recipe` | `str` |  |
| `machine` | `str` |  |
| `count` | `float` |  |
| `rate` | `float` |  |
| `also` | `tuple` | `()` |

### `RatePlan`

RatePlan(design: 'str' = '', rows: 'tuple' = (), machines: 'tuple' = (), recipes: 'tuple' = (), short: 'tuple' = (), bottleneck: 'tuple' = (), not_planned: 'tuple' = (), duty_words: 'tuple' = (), settled: 'bool' = True, supplies: 'tuple' = (), demands: 'tuple' = (), unconnected: 'tuple' = (), *, findings: 'tuple' = (), lines: 'tuple' = ())

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `design` | `str` | `''` |
| `rows` | `tuple` | `()` |
| `machines` | `tuple` | `()` |
| `recipes` | `tuple` | `()` |
| `short` | `tuple` | `()` |
| `bottleneck` | `tuple` | `()` |
| `not_planned` | `tuple` | `()` |
| `duty_words` | `tuple` | `()` |
| `settled` | `bool` | `True` |
| `supplies` | `tuple` | `()` |
| `demands` | `tuple` | `()` |
| `unconnected` | `tuple` | `()` |

### `RateRow`

One connection's planned rate, items per second. ``kind``: ``machine``, ``end`` (an end of the world or a chest no net fills or empties) or ``chest`` (one items pass through). ``nominal`` is the machine's full-speed rate of the row's items (A2, without ``duty=``); for an end its ask-table figure. ``duty`` = planned / nominal for a machine row (None for an end). ``written_duty``: the ``duty=`` the source wrote, if any. ``note``: what was handled.

| field | type | default |
|---|---|---|
| `net` | `str` |  |
| `port` | `str` |  |
| `role` | `str` |  |
| `items` | `tuple` |  |
| `kind` | `str` |  |
| `machine` | `str` |  |
| `recipe` | `str` |  |
| `planned` | `float` |  |
| `nominal` | `float` |  |
| `duty` | `float | None` | `None` |
| `written_duty` | `float | None` | `None` |
| `note` | `str` | `''` |

### `MachineRun`

One machine: its run fraction ``u`` of nominal speed and what limits it.

| field | type | default |
|---|---|---|
| `key` | `str` |  |
| `recipe` | `str` |  |
| `u` | `float` |  |
| `limit` | `str` |  |

### `Oracle`

A private game for one test. A context manager: the game is started on entry and destroyed on exit (O1).

```python
Oracle(*, factorio=None, port=None, name='oracle', research=None, mods=None, chunk=120, boot_s=90, hands=None, belt_stack=None, catalog=None)
```

### `Force`

A stated force: its research as written, and what that gives.

| field | type | default |
|---|---|---|
| `research` | `object` |  |
| `hand` | `int` | `1` |
| `bulk_hand` | `int` | `1` |
| `belt_stack` | `int` | `1` |

### `NoForce`

A step needs the force's hand size and the compile stated no force.

```python
NoForce(msg: str = '', *args, advice: str = '')
```

### `TrainRun`

What trains did on a layout (O9).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `trains` | `int` | `0` |
| `ticks` | `int` | `0` |
| `arrivals` | `int` | `0` |
| `stops` | `tuple` | `()` |
| `rate` | `float` | `0.0` |
| `shares` | `tuple` | `()` |
| `stuck` | `tuple` | `()` |
| `game_version` | `str` | `''` |

### `WaveRun`

What waves did to a layout (O10).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `held` | `bool` | `False` |
| `waves` | `tuple` | `()` |
| `lost` | `tuple` | `()` |
| `game_version` | `str` | `''` |

### `Wave`

One wave and what it took.

| field | type | default |
|---|---|---|
| `size` | `int` |  |
| `mix` | `tuple` | `()` |
| `killed` | `int` | `0` |
| `held` | `bool` | `False` |
| `seconds` | `float` | `0.0` |
| `lost` | `tuple` | `()` |
| `base` | `int` | `0` |
| `hurt` | `float` | `0.0` |
| `ammo` | `tuple` | `()` |
| `fluid` | `float` | `0.0` |
| `energy` | `float` | `0.0` |
| `robots` | `int` | `0` |
| `missing` | `tuple` | `()` |

### `Measurement`

Asked against got for each connection (O5): ``rows`` are ``fk.judge.table.JudgeRow`` values whose ``together`` (or ``alone``, for an intermittent connection) is measured.

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `rows` | `tuple` | `()` |
| `ticks` | `int` | `0` |
| `game_version` | `str` | `''` |
| `unmoved` | `tuple` | `()` |
| `arrived` | `tuple` | `()` |
| `jams` | `tuple` | `()` |
| `steady` | `bool | None` | `None` |
| `generated` | `tuple` | `()` |

### `PowerBudget`

One power network's budget (Q14): a power net id, or the ids a switch joins.

| field | type | default |
|---|---|---|
| `nets` | `tuple` |  |
| `draw_w` | `float` |  |
| `make_w` | `object` |  |
| `consumers` | `tuple` |  |
| `sources` | `tuple` |  |
| `solar` | `bool` | `False` |

### `PlanError`

A plan that is refused before anything runs: carries the line and what to write.

```python
PlanError(line, msg, advice='')
```

### `PlannerGame`

One game the toolkit can read and write.

```python
PlannerGame(rcon, folder: str, surface: str = 'lab', force: str = 'lab', *, root: str | None = None, exe: str | None = None)
```

### `PlayRecord`

PlayRecord(actions: 'tuple' = (), intervals: 'tuple' = (), views: 'tuple' = (), undone: 'tuple' = (), ended: 'int | None' = None, capital: 'tuple' = (), stopped: 'str' = '')

| field | type | default |
|---|---|---|
| `actions` | `tuple` | `()` |
| `intervals` | `tuple` | `()` |
| `views` | `tuple` | `()` |
| `undone` | `tuple` | `()` |
| `ended` | `int | None` | `None` |
| `capital` | `tuple` | `()` |
| `stopped` | `str` | `''` |

### `ActionRow`

One action (K18): when it started, when it was done and what it changed (X16); for a paste also when the last of it was built.

| field | type | default |
|---|---|---|
| `name` | `str | None` |  |
| `line` | `int` |  |
| `words` | `str` |  |
| `started` | `int` |  |
| `done` | `int | None` |  |
| `changed` | `object` | `None` |
| `built` | `int | None` | `None` |

### `IntervalRow`

The game at one interval (K19): what the force made and used of each item, what stands, ghosts by kind, robots busy and idle, research, what its logistic networks hold and what of that is owed, its alerts (K25, K32), and its electric networks, the surface's pollution and the enemy's evolution (K33).

| field | type | default |
|---|---|---|
| `tick` | `int` |  |
| `made` | `object` |  |
| `used` | `object` |  |
| `stands` | `object` |  |
| `ghosts` | `object` |  |
| `robots` | `tuple` | `(0, 0)` |
| `research` | `tuple` | `()` |
| `stock` | `object` | `None` |
| `alerts` | `object` | `None` |
| `logistic` | `tuple` | `(0, 0)` |
| `owed` | `object` | `None` |
| `power` | `object` | `None` |
| `pollution` | `float` | `0.0` |
| `evolution` | `float` | `0.0` |

### `ViewRow`

A view a plan asked for (K21): an area's reading, a walk of a net, a comparison.

| field | type | default |
|---|---|---|
| `tick` | `int` |  |
| `line` | `int` |  |
| `words` | `str` |  |
| `result` | `object` |  |
| `lines` | `tuple` | `()` |

### `PlayComparison`

Two plays compared (K23).

| field | type | default |
|---|---|---|
| `findings` | `tuple` | `()` |
| `lines` | `tuple` | `()` |
| `actions` | `tuple` | `()` |
| `totals` | `tuple` | `()` |

### `Reading`

One read of an area.

| field | type | default |
|---|---|---|
| `area` | `tuple` |  |
| `tick` | `int` |  |
| `surface` | `str` |  |
| `layout` | `object` |  |
| `seen` | `object` | `dict()` |
| `nets` | `tuple` | `()` |
| `skipped` | `tuple` | `()` |

### `Seen`

One entity's live state.

| field | type | default |
|---|---|---|
| `state` | `str` | `'standing'` |
| `holds` | `tuple` | `()` |
| `doing` | `str` | `''` |
| `progress` | `float | None` | `None` |
| `key` | `str | None` | `None` |
| `path` | `str | None` | `None` |
| `net` | `str | None` | `None` |
| `recorded` | `bool` | `False` |
| `upgrade` | `str | None` | `None` |
| `requests` | `tuple` | `()` |
| `awaits` | `tuple` | `()` |
| `pickup` | `tuple` | `()` |
| `drop` | `tuple` | `()` |
| `network` | `int | None` | `None` |
| `grid` | `int | None` | `None` |

### `Work`

One machine at full work (``machine_work``).

| field | type | default |
|---|---|---|
| `machine` | `str` |  |
| `recipe` | `str | None` |  |
| `speed` | `float` |  |
| `productivity` | `float` |  |
| `consumption` | `float` |  |
| `quality` | `float` |  |
| `power_w` | `float` |  |
| `fuel_w` | `float` |  |
| `crafts` | `float | None` | `None` |

## Functions imported as they are

### `say`

```python
say(line: str)
```

A progress line from a step or a script.

### `finding`

```python
finding(code: str, where: str, msg: str, **kw) -> Finding
```

A script's own finding (B10): it appears in the same report and verdict as the toolkit's.

### `out_dir`

```python
out_dir(default: str | None = None) -> str | None
```

The folder the running compile keeps its files in (``fk compile --out``, B6), or ``default`` when the script runs without a run context. A script writes its layouts there.

### `stop_requested`

```python
stop_requested() -> bool
```

Asked by the router between nets (B6). Always False without a run.

### `stop_on`

```python
stop_on(result, *codes)
```

A script's own choice to stop on findings (J6): raises ``Stopped`` when ``result`` has a finding with one of ``codes``.

### `layout_loads`

```python
layout_loads(text: str, name: str = '', path: str = '<fkp>') -> Layout
```

``.fkp`` text -> a ``Layout`` in a fresh node. The header's name wins; ``name`` is the name of a text whose header has none.

### `layout_dumps`

```python
layout_dumps(layout: Layout, catalog=None) -> str
```

A ``Layout`` -> its canonical text. With a catalog it is the writer: it refuses a layout that breaks an invariant (I1) by raising ``InvariantError``.

### `material_cost`

```python
material_cost(basket, **options)
```

Continuous batch equivalents, sharing coproducts. Raw inputs and machine-seconds.

### `measure`

```python
measure(design, layout, table, *, ticks: int = 3600, warmup: int = 1800, factorio=None, settle: float | None = 0.02, max_windows: int = 120, terrain=None, research=None, trains=()) -> Measurement
```

The standard test of a routed layout (O2): paste it, supply every driver, sink every consumer, run, measure; then each intermittent connection alone, at its rate, the net's other consumers not drawing. ``warmup`` ticks run first; counting starts only once the design's ends agree over three windows and the items the layout holds have stopped growing (``_windows``), so the warmup need not be set by hand; a measurement that is still not steady after ``max_windows`` says so (``Measurement.steady`` False, finding ``not-steady``). ``terrain`` is the ground (``paste``); ``research`` the force's (``Oracle``; None: the force the compile stated, F2). The first line names the force. ``trains``: trains to run meanwhile, each the words of a `put` of the library's train.lua, ``"at=Mine to=Mine:full,Steel:empty"`` (O9): what they carry from one station to another is then in the figures.

### `force`

```python
force(research=None) -> Force
```

State the compile's force (F2, C5): ``research`` is ``"none"``, ``"all"`` or technology names. Kept in the run context under ``fk compile``; for the process otherwise.

### `force_stated`

```python
force_stated() -> Force | None
```

The force the compile stated, or None.

### `lua_mode`

```python
lua_mode(design, table, *, ticks: int = 3600, warmup: int = 1800, factorio=None, settle_tol: float = 0.01, settle_n: int = 3, settle_max=None, every: int = 10, layout=None, terrain=None, research=None) -> Measurement
```

Run a design in Lua mode (O6): its own entities in the oracle, its nets carried by script. Windows of ``ticks`` run (after ``warmup`` ticks) until the figures of the last ``settle_n`` windows are within ``settle_tol`` of the ``settle_n`` before (or one item) and the machines' inputs have stopped filling, or ``settle_max`` ticks have run (default ten windows, at least an hour of game time); a move every ``every`` ticks. -> a ``Measurement``: one row for each row of the ask table the script could move items for, from the mean of the last ``settle_n`` windows; ``unmoved`` lists the others (O7); a line for each recipe says how many machines ran it and what they made. ``terrain`` is the ground (``Oracle.paste``), ``research`` the force's (``Oracle``; None: the force the compile stated, F2); the first line names the force. The script moves items into and out of each machine itself, past every inserter, the player's included: the separation is between the machines that process and the connectors, and inserters are always the router's (the owner, 2026-12-13).

### `run_trains`

```python
run_trains(design, layout, *, trains=None, train='LCL', minutes=5, warmup=1, fuel='coal', wait=5, seed=1, factorio=None, research='all', catalog=None) -> TrainRun
```

Put trains on a layout in the oracle and count what they do (O9).

### `run_waves`

```python
run_waves(design, layout, *, waves=(100,), evolution=0.5, mix=None, side='n', closed=True, base_at=None, ammo=None, fluid='', table=None, seconds=75, warmup=0, distance=60, seed=1, research=None, factorio=None, catalog=None, robots=0, stock=None, rest=0) -> WaveRun
```

Send waves of biters against a layout in the oracle and say how it held (O10).

### `join_standing`

```python
join_standing(layout, reading, *, name='stands', catalog=None, power_ids=None)
```

``layout`` with the electric poles, the roboports and the sources of power that stand in ``reading`` (ghosts among them, nothing ordered out), and the copper wires between those poles. Returns ``(layout, poles, roboports)``: the layout, and the keys it gave the poles and the roboports (``+<name>/p0`` ..., ``+<name>/r0`` ...), to pass to ``place_poles(..., standing=poles)`` and ``place_roboports(..., standing=roboports)``. The sources (``+<name>/s0`` ...) stand as the reading shows them, turned and set as they are; the power budget counts them (Q14).

### `power_budget`

```python
power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple
```

The budget of each power network of ``layout`` as it stands (Q14): a ``PowerBudget`` for each power net id that has a consumer or a source, the ids a power switch joins as one.

### `check_power_budget`

```python
check_power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple
```

The power budget check, a call (Q14, B10): findings from a layout as it stands.

### `machine_work`

```python
machine_work(machine, recipe=None, *, modules=(), beacons=(), research=0.0, reach=None, catalog=None) -> Work
```

What ``machine`` (a key: ``foundry``, ``assembling-machine-3@rare``) works at on ``recipe``.

### `beacon_strength`

```python
beacon_strength(beacon='beacon') -> float
```

What a beacon multiplies its modules' effects by, at its quality (``beacon@rare``).

### `beacon_share`

```python
beacon_share(n: int, beacon='beacon') -> float
```

What each of ``n`` beacons on one machine keeps of its strength: the game's own table, about 1/sqrt(n).

## Constants

### `CHECKS`

A value of type `dict`: `{'invariants': <function _invariants>, 'power': <function _power>, 'power-budget': <function _power_budget>, 'logisti...`.

### `DESIGN_BOUND`

A value of type `str`: `'design-bound'`.

### `LIMITED`

A value of type `str`: `'limited-by-setting'`.

### `UNRESOLVED`

A value of type `str`: `'unresolved'`.

## Other

### `attach_planner`

```python
attach_planner(folder, *, factorio=None)
```

A handle on the planner of ``folder`` that is already running (``fk sim start``).

### `capital_reads`

```python
capital_reads(record)
```

The capital reads of a play's record (a ``PlayRecord`` or its file's path), oldest first: raw counts of what the force owned at each read, unpriced. Each is a dict ``{tick, since, seconds, machines, units, infra, items, robots, research}``; the keys are written down in SPEC K19 and ``fk.planner.capital.read``.

### `check_ground`

```python
check_ground(layout, ground, catalog=None, *, paste=False)
```

Where the game would not let a piece of ``layout`` stand on ``ground``, a terrain the script hands over (``read_terrain``, ``platform_ground``): a surface condition its properties fail, a footprint on empty space, a thruster's or collector's edge rule, a cliff under a footprint. Findings with code ``ground``; also the ``ground`` check of ``checks(..., ground=)``. The toolkit draws nothing from ground it was not handed (Z4). ``paste=True`` judges the ground as the layout's paste leaves it (K26, ``with_foundation`` over every cell the layout occupies): on a platform only a piece on an island stands on empty space, and a piece in a thruster's exhaust or a collector's mouth breaks its rule.

### `cliff_blocks`

```python
cliff_blocks(name, cell, cliffs, d=0)
```

Whether an entity ``name`` with its origin at ``cell`` facing ``d`` has a footprint cell among ``cliffs`` (a terrain's cliff cells): measured in the game, every kind is refused wherever that holds, but poles, inserters, lamps and machines whose box sits inside their footprint fit where a cliff only grazes a cell (``fk.facts.cliff_blocks.occupied_rule``). A fact for the script's own decision (Z4): the toolkit concludes nothing from it.

### `compare_plays`

```python
compare_plays(a, b)
```

Two plays' records compared: each named action's done times, and each item's totals at the same game times.

### `edge_rule`

```python
edge_rule(name, d=0)
```

The cells, relative to ``name``'s origin cell facing ``d``, that must be foundation and that must be empty space: the thruster's and the asteroid collector's measured rules.

### `elaborate`

```python
elaborate(source, params=None, **kw)
```

``fk.design.elaborate.elaborate`` as a step. ``module=KIND`` (B9): the module kind alone, its body the top level in its own frame, ``params`` its parameters.

### `empty_space_of`

```python
empty_space_of(terrain)
```

The empty-space cells of a terrain.

### `foundation_of`

```python
foundation_of(terrain)
```

The foundation cells of a platform's terrain (every buildable cell of a planet's).

### `foundation_over_rule`

```python
foundation_over_rule(name, cell, d, cells, *, free=False)
```

What foundation asked on ``cells`` does to a standing ``name`` (a thruster or an asteroid collector) at origin ``cell`` facing ``d``: ``(outcome, hit)``, ``hit`` the cells on its rule's empty cells, ``(None, frozenset())`` where none is. Measured in the game, nothing is removed: as tile ghosts (the paste where the hub builds) ``"refused"``, the ghosts are never built and those cells stay empty space; pasted at once (``free``, the planner) ``"pasted"``, the tiles go in under the entity, which still stands (``fk.facts.platform``).

### `functools`

A value of type `module`: `<module 'functools' from '/usr/lib/python3.12/functools.py'>`.

### `game_facts`

```python
game_facts()
```

The facts of the data set as read from the game (F2, F3), a copy: ``entities`` {name: its energy use, module slots, allowed effects, crafting categories, speeds...}, ``recipes`` {name: allowed effects, categories, greatest productivity, whether hands may craft it}, ``resources`` {name: mining time, category, results, the fluid it takes}, ``fuels`` {item: its value in J, category}, ``modules``, ``qualities``, ``fluids``, ``steam_per_s``, ``character`` (what the player's hands craft and how fast they mine) and ``spoils``. A recipe's ingredients and products are ``Catalog.load().recipe(NAME)``.

### `hand_cells`

```python
hand_cells(name, cell, d=0, attrs=())
```

The cell an inserter ``name`` standing on ``cell`` and facing ``d`` picks from and the cell it drops on: it faces the side it picks from and reaches one cell (a long-handed one two), unless its attributes ``pick`` and ``drop`` say otherwise. None for a direction between the compass points.

### `module_effects`

```python
module_effects(module)
```

{effect: value} of one module at its quality, written as an item key (``quality-module-3``, ``quality-module-3@legendary``): ``speed``, ``productivity``, ``quality``, ``consumption``, ``pollution`` as the game gives them; {} for no module.

### `parse_plan`

```python
parse_plan(text)
```

A plan from its text. A wait that nothing waits on is refused before anything runs (K5): ``PlanError`` names the line and what to write instead.

### `platform_ground`

```python
platform_ground(foundation, box=None, *, hub=None)
```

A platform's ground as data, with no game: ``foundation`` cells foundation, every other cell of ``box`` empty space, the platform's surface properties; ``hub`` (an origin cell) adds the starter pack's foundation round a hub (``fk.terrain.platform``).

### `play`

```python
play(plan, game, *, record=None, resume=True, echo=None, base_dir='.', folder=None, interval=3600, capital=3600, look=600)
```

Play a plan (a ``Plan`` or its text) on the planner ``game``. ``record``: a path the play's record is saved to (JSON lines, K22); ``resume``: a plan with a ``from`` line resumes from its newest checkpoint (K8); ``echo(line)`` gets each line as it is made; ``base_dir`` is where the plan's file names are read from; ``folder``: the game folder (default the game's); ``interval``: the record's fixed interval of game time in ticks (K19; default 3600, one game minute); ``capital``: the interval of the record's capital reads in ticks (K19; default 3600, 60 game seconds; 0: none; read them with ``capital_reads``); ``look``: the time between two looks at the game in ticks while a statement waits on a condition (K7; default 600, 10 game seconds; 60 looks every game second, 1 at least). Returns the ``PlayRecord``; its ``undone`` holds a line for each statement never done (K9). A play that stops on a failure raises it, after saving the record with the reason in ``stopped``.

### `pump_places`

```python
pump_places(ground, *, box=None)
```

Every (cell, direction) where the game lets a player build an offshore pump, from ``ground``: a ``Terrain`` (its water tiles; land is every other cell of its box that blocks nothing) or a set of water cells. Measured: a pump stands on land with water on the six cells ahead of it (``fk.facts.pumps``). ``box`` (x0, y0, x1, y1) limits the cells tried.

### `qualities`

```python
qualities()
```

Every quality, lowest first, with the game's facts for it as read from the game: ``level``, ``next``, ``next_probability``, ``chain_probability``, the multipliers (``crafting_machine_speed_multiplier``, ``module_quality_multiplier``, ...).

### `quality_roll`

```python
quality_roll(quality, effect, top=None)
```

{quality: probability} of a product crafted at ``quality`` with quality effect ``effect`` (0.1 is 10%), at most ``top`` (the highest quality the force has unlocked; None: all): the game's roll, measured (``fk.facts.quality.roll``).

### `read_alerts`

```python
read_alerts(game, cells=4)
```

A game's alerts read at once from what stands, as ``fk alerts`` prints them: ``rows`` of ``(kind, name, count, cells)`` for each kind and name that has any, with the origin cells of up to ``cells`` of what each counts, and ``lines``.

### `read_plan`

```python
read_plan(path)
```

A plan from its file (``parse_plan`` of the file's text).

### `read_reading`

```python
read_reading(path)
```

A reading kept in a file (``fk read -o FILE``; ``fk.game.reading.dump``): what one read of a game returned, with no game. Its ``layout`` is every entity that stood, in the layout's own form (keys ``?/<x>,<y>,<name>``): what a compile keeps off (``Obstacles``, ``merge``) and joins. ``seen[key]`` is each entity's live state (``Seen``): whether it is a ghost or ordered out, what it holds, what it is doing, what it asks the logistic network for.

### `read_record`

```python
read_record(path)
```

A play's record from its file: one row for each action, interval and view.

### `read_terrain`

```python
read_terrain(path)
```

The contents of a terrain file (``fk terrain read AREA -o FILE``, ``write_terrain``): the ground of an area as documented data (``Terrain``).

### `reading_nets`

```python
reading_nets(reading, layout=None, *, at=(0, 0, 0), catalog=None)
```

The reading with each entity's key, instance path and net filled in, as every view reads it: with ``layout`` (pasted at ``at`` = (x, y, rot)) each entity of the reading is matched to the layout entity on its cell with its name and carries that entity's key, path and declared net (X4); every carrier left without one gets the net that stands there (X3, X6), and ``Reading.nets`` holds those found nets. The reading given is not changed.

### `record_table`

```python
record_table(record, items=None, *, columns=None, step=1, extra=())
```

The lines a player reads of a record, made from it alone (K27): a row for each interval (every ``step``-th, and the last, where ``step`` is above 1) with its game time to the second, what was made of each chosen item since the row above (``items``, else every item the play made, most made first; ``columns`` keeps that many), ghosts, robots busy of all and research; ``power``, ``pollution`` and ``evolution`` among ``items`` add the columns of K33; a line at each action's time with its words and under it everything it found; a line at each view's time with its result in full; the reason where the play stopped on a failure; each never-done line. ``extra`` adds columns: ``(heading, cells)`` each, ``cells`` one for each interval row of the record in order, or a function of the row (``table_columns`` reads them from a script, as ``fk sim table --with`` does).

### `route_module`

```python
route_module(source, kind, params=None, *, options: Options = Options(effort=Scoped(default=Effort(inserters=(), lanes=False, ground=False, width=False, tier=''), modules=(), nets=()), share=Scoped(default=True, modules=(), nets=()), keep_off=frozenset(), obstacles=Obstacles(blocked=frozenset(), no_underground=frozenset(), ug_ends=()), work=None, only=None, skip=(), cross=Scoped(default=(), modules=(), nets=()), leave=Scoped(default=False, modules=(), nets=())), committed=None, catalog=None, stop=None)
```

One module kind routed alone, in its own frame (B9): ``source`` (a ``.fk`` path) is elaborated with the module ``kind`` as its top level and ``params`` its parameters (``elaborate(..., module=kind)``), its edge ports the ends of its nets, its asks its own (A5), and routed with ``options`` on ``committed`` (a layout routed before), without a plan: the player's seeds stand, a net the module's own pieces carry is carried, and a toolkit route standing in ``committed`` is placed fresh, not kept (S2). The result's layout is the module's; ``place_routes`` puts its routes at each copy of it in the outer design, where a top-level route given a plan (``plan_routes``) keeps them and ends the outer legs at the module's ports; without a plan they are placed fresh like any toolkit route.

### `standing_tier`

```python
standing_tier(layout, net, catalog=None)
```

The belt tier ``net`` stands at in ``layout`` (its fastest belt's), for a make script to read and name (card 0033; ``RouteRec.tier`` gives it for every routed net).

### `start_planner`

```python
start_planner(folder, *, map_file=None, factorio=None, kickoff=None, map_gen=None, kit=None, player_map=None)
```

Start the planner, a private game of the run (K10): a headless server with its write-data in ``<folder>/planner``, time stopped, from the run's map ``map_file`` (default ``<folder>/map.zip``) at its first tick, or with no map from the planner's own scenario (a lab surface on a force of its own, everything researched). ``factorio``: the executable (default env ``FK_FACTORIO`` or the Steam install). The game's ``stop()`` stops it; the script that started it stops it.

### `surface_allows`

```python
surface_allows(name, surface='space-platform')
```

Whether entity ``name``'s surface conditions hold on ``surface``: ``space-platform``, a planet's name or a properties dict (a terrain's ``properties``). Measured in the game.

### `table_columns`

```python
table_columns(path, record)
```

The columns a script adds to a record's table: what the ``columns(record)`` of the Python file ``path`` returns (``scripts/capital.py`` gives working and idle).

### `tech_cost`

```python
tech_cost(name, level=None)
```

What researching technology ``name`` takes, as the game states it: labs (``count`` units of ``time`` s, ``packs`` {science pack: amount per unit}; ``total()`` the whole level) or a ``trigger`` (2.1's trigger technologies: craft-item, mine-entity, build-entity...). An infinite technology's count is its formula at ``level``. One technology, one level: a total over prerequisites is the script's own sum (``technologies``).

### `technologies`

```python
technologies()
```

Every technology of the data set: prerequisites, the recipes it unlocks, its unit or trigger, its levels (``fk.facts.research``).

### `terrain_from_game`

```python
terrain_from_game(game, area, *, surface=None)
```

Read the ground of ``area`` (a box of cells or ``X0,Y0,X1,Y1``, first and last cell) from a game (``start_planner``'s or any ``fk.game`` handle): the call ``fk terrain read`` makes. It changes nothing in the game and generates no chunk; a cliff is the cells it occupies (Z1). Not a compile step: a make script reads no game (B2), so a script of its own keeps the ground in a file (``write_terrain``) and the compile reads that (``read_terrain``).

### `underground_crosses`

```python
underground_crosses(name, a, b, cliffs)
```

Whether an underground ``name`` (belt tier or pipe-to-ground) with ends at cells ``a`` and ``b`` stands and pairs over ground whose cliff cells are ``cliffs``: measured, a cliff never refuses the span, so both ends off the cliff cells and within the tier's reach (ends 5 apart for yellow, 7 red, 9 blue, 11 green, 10 pipe-to-ground).

### `upgrades_in_place`

```python
upgrades_in_place(old, new, catalog=None)
```

Whether a paste of ``new`` on the cell where ``old`` stands swaps it in place, the rule ``remove --dropped`` and ``decon --dropped`` follow (X11): two names of one fast-replace group and one collision box, of one kind, as the game's data gives them (an upgrade or a downgrade: assembling-machine-1 and -2, a yellow belt and a red one, an inserter and a fast one; a belt and an underground are no swap). Such an entity is not dropped: the paste swaps it, keeping what it holds, its settings and its wires, and is built once the swap is done (K16). ``catalog`` gives the kinds (default: the game's facts).

### `with_foundation`

```python
with_foundation(terrain, cells)
```

The ground after foundation is asked on ``cells`` (a paste's footprint), with no game: ``(terrain, islands)``. A cell a chain of cells (sides, not corners) joins to the terrain's foundation is pasted; the rest are islands, which a platform never pastes. A planet's terrain comes back as it is, with no island (``fk.terrain.platform``).

### `write_terrain`

```python
write_terrain(terrain, path)
```

Write a ``Terrain`` to its plain-text file (``fk.terrain.file``), the file ``read_terrain`` reads back.

## Everything, in one list

`ActionRow`, `AskNet`, `AskRow`, `AskTable`, `Box`, `Broken`, `CHECKS`, `Catalog`, `Cell`, `Cells`, `Checked`, `Connection`, `Cover`, `DESIGN_BOUND`, `Design`, `Dir`, `Drawing`, `Edge`, `Effort`, `EndRow`, `Ends`, `Entity`, `Finding`, `Force`, `InstRec`, `Instance`, `IntervalRow`, `JudgeNet`, `JudgeRow`, `Judged`, `JunctionRec`, `LIMITED`, `Layout`, `MachineRun`, `Measurement`, `Misuse`, `Net`, `NoForce`, `Node`, `Obstacles`, `Options`, `Oracle`, `Patched`, `Picture`, `Piece`, `Plan`, `PlanError`, `PlannerGame`, `PlayComparison`, `PlayRecord`, `Port`, `PowerBudget`, `PowerNet`, `RailPort`, `RatePlan`, `RateRow`, `Ratio`, `RatioRow`, `Reading`, `RouteRec`, `Routed`, `Scoped`, `Seed`, `Seen`, `Setting`, `Signal`, `Step`, `Stopped`, `Terrain`, `Track`, `TrackRec`, `Tracked`, `TrainRun`, `Transform`, `UNRESOLVED`, `UnitRec`, `Verdict`, `ViewRow`, `Wave`, `WaveRun`, `WireEnd`, `WireNet`, `WireRec`, `Wired`, `Work`, `Written`, `add_connection`, `add_instance`, `add_net`, `alter`, `asks`, `attach_planner`, `automatic_ask`, `beacon_share`, `beacon_strength`, `capital_reads`, `check_beacons`, `check_ground`, `check_power`, `check_power_budget`, `check_robots`, `checks`, `cliff_blocks`, `compare_plays`, `draw`, `edge_rule`, `elaborate`, `empty_space_of`, `ends`, `finding`, `force`, `force_stated`, `foundation_of`, `foundation_over_rule`, `functools`, `game_facts`, `hand_cells`, `hold`, `join_standing`, `judge`, `judge_net`, `judge_unit`, `lay_tracks`, `layout_dumps`, `layout_loads`, `lua_mode`, `machine_work`, `material_cost`, `measure`, `merge`, `module_effects`, `not_flowing`, `out_dir`, `parse_plan`, `patch`, `picture`, `place_beacons`, `place_into`, `place_poles`, `place_roboports`, `place_routes`, `place_wires`, `plan_routes`, `platform_ground`, `play`, `power_budget`, `power_ids`, `power_poles`, `power_switches`, `pump_places`, `qualities`, `quality_roll`, `rate_plan`, `ratio`, `read_alerts`, `read_layout`, `read_plan`, `read_reading`, `read_record`, `read_terrain`, `reading_nets`, `record_table`, `remove_instance`, `remove_net`, `route`, `route_module`, `route_net`, `route_unit`, `run_trains`, `run_waves`, `say`, `search`, `seed`, `seed_lines`, `select`, `standing_layout`, `standing_tier`, `start_planner`, `stop_on`, `stop_requested`, `surface_allows`, `table_columns`, `tech_cost`, `technologies`, `terrain_from_game`, `turned`, `underground_crosses`, `unhold`, `unroute`, `upgrades_in_place`, `with_foundation`, `write_layout`, `write_terrain`
