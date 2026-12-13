"""The prototype's router, carried whole. Private to ``fk.router``: nothing outside that package
imports from here but the one crossing (the module that converts the project's forms to the forms
below and back).

This text is for the author of the crossing, who has not read the prototype. Everything stated
here was read from the carried code (the modules are the prototype's ``fkcore`` files with their
imports changed and nothing else; ``calls.py`` and ``avail.py`` are written here). Where this
says "the router reads", it names what a call actually touches; a field not named is never read.

Contents
  0. what is here, and how to call it
  1. the calls: signatures, arguments, results
  2. the netlist (``Flat``) the router reads: Flat, Machine, FlatNet, PortInst, Inst
  3. the layout, in and out; how carriers are keyed
  4. effort settings, limits, stop, progress
  5. what it stores, and how to turn that off
  6. things to know (limits of this carry)

------------------------------------------------------------------------------------------------
0. What is here, and how to call it
------------------------------------------------------------------------------------------------
Call ``calls.route`` (or ``calls.route_unit`` / ``calls.route_net``), never the modules under it.
It takes a **cell** layout (``fkp.Layout``, the project's form of cells and ``Piece`` records),
converts it to the router's **centre** form (``centres.enter``), routes, and converts the result
back (``centres.leave``). ``route.route_layout`` is the same router without that conversion: it
takes a ``centres.Layout`` and returns ``Routed`` holding one. Use ``calls`` unless you have your
own converter.

Imports are from ``fk.router.carried`` (``from fk.router.carried import calls, route``). The
router needs, and imports from the project: ``fk.geom.cells`` / ``transform`` / ``frame``,
``fk.physics.lanephys``, and ``fk.facts`` (``catalog``, ``facts``, ``arms``, ``quality``,
``pack``, ``learned``, ``railtiles``). ``cat`` below is ``fk.facts.catalog.Catalog.load()``.

Files (``prototype/fkcore/<same name>.py``; "partial" says so on the file's first line)
  route, lanesearch, lanejob, unitroute, steiner, pairs, ribbons, fluid_route, m2m, handopts,
  routesettings, settingwords, lanenative, centres, hands, tiers: the router, whole.
  connect, lanes, fkp, fragments, hull, compiled, rates, throughput, maxflow: judge and model
  code the router calls, whole. ``fkp`` is the cell layout record; ``centres`` re-exports it.
  expand, routed, steps, balance, stepstore, elaborate, templates, literal, codec: partial, only
  the parts the router calls. ``avail``: a stand-in (pure; see 4). ``calls``: the door.
  ``fkroute.pyd``: the Rust kernel (built by ``tools/native_build.py`` from ``native/fkroute``);
  imported as ``from . import fkroute`` by ``steiner``; without it the search runs in Python
  (same result, slower). ``FK_NATIVE=0`` forces Python, ``FK_NATIVE=check`` runs both and raises
  on a difference. A kernel whose version is not ``lanesearch.KERNEL`` raises
  ``lanesearch.KernelMismatch`` (rebuild it).

Coordinates, once
  * A **cell** is an integer (x, y); x east, y south. A **tile** is the same thing in the
    router's words: ``blocked``, ``standing`` and every ``(x, y)`` tile set are cells.
  * A **box** on the cell side is ``(x0, y0, x1, y1)``, first and last cells, both included
    (``bounds``, ``Layout.box``, ``Inst.box``, ``Frame.box``). The router's own boxes leave the
    last column and row out; ``calls`` converts ``bounds``; boxes inside carried code are its own.
  * A **direction** is 0 north, 4 east, 8 south, 12 west (sixteenths of a turn). An entity with
    none (a chest, a pipe) has None.
  * A **centre** is the game's entity position (``Catalog.centre_of(name, cell, dir)``: the entity's
    own game coordinates, so a 3x3 machine's differs from its origin cell); it appears only inside
    ``centres.Layout`` rows. You never build one: ``centres.enter`` makes them from cells.
  * Rates are items per second. A **turn** ``rot`` is quarter turns clockwise (0..3).

------------------------------------------------------------------------------------------------
1. The calls
------------------------------------------------------------------------------------------------
``calls.route(flat, layout, cat, *, bounds=None, margin=4, retries=None, limit=60000, blocked=(),
hand=None, patch=None, ug=None, group_budget=None, first=(), skip=(), memo=None, again=(),
on_net=None, on_reach=None, seeds=None, retry="changed", pipe=None, store=None, keep=(),
stale=None, regions=(), pinned_hand=None, hand_size=None, costs=None, standing=None, manual=(),
net_settings=None, asks=None, only=None, kept_seeds=None, hands_allow=None, units=None,
buildable=None, stop=None, progress=None, progress_every=None) -> route.Routed``

``calls.route_unit(flat, layout, cat, unit, **route_keywords)`` = ``route(..., only=("unit",
unit))``; ``calls.route_net(flat, layout, cat, net, **route_keywords)`` = ``route(...,
only=("net", net))``. ``calls.unit_order(flat, layout)`` -> sealed unit paths innermost first,
then "" (the nets outside every sealed module): the order a whole build routes the units in.
(``route.route_layout`` / ``route_unit`` / ``route_net`` have the same keywords without the last
four of ``calls.route``, and take and return a ``centres.Layout``.)

Arguments
  flat        the netlist (section 2). ``flat.path`` should be None for no disk reads (section 5).
  layout      ``fkp.Layout``: the factory with its instances and every entity already placed
              (section 3). Nets with carriers in it are *standing*, not searched.
  cat         ``fk.facts.catalog.Catalog``.
  bounds      (x0, y0, x1, y1) first/last cells the search may use; default the layout's ``box``
              grown by ``margin`` tiles on the sides the frame reaches (east and south).
  margin      tiles added to the layout's frame for the default ``bounds``.
  retries     unused; kept for callers. (A net is laid once; a failed one gets one promoting try.)
  limit       the most states one net's search may expand before it fails (a count of work, not
              time). Default 60000.
  blocked     iterable of (x, y) tiles no carrier may use: water, cliffs, anything the build
              script keeps out. The whole of "keep out" ground for the router (SPEC Z): the
              toolkit hands the ground over as data; here it is this set.
  hand        a short inserter name every direct hand is laid as ("inserter", "fast-inserter",
              ...), or None (the lowest rung robots can build, see ``buildable``). The ``hands``
              step later raises the ones whose flow needs more.
  pinned_hand True: ``hand`` was named and nothing raises it; False: ``hand`` is only the lowest
              rung of "any"; None: pinned when ``hand`` is given and is not "fast-inserter".
  hand_size   (hand size, bulk hand size) of the force's research, default (1, 1).
  hands_allow the short hand kinds a carry hand may be (the ``hands`` step's allow list), or None.
  ug          the fastest underground tier a ribbon's tunnels may use ("yellow" default, "red",
              "blue", "turbo"); each tunnel is laid with the slowest tier that reaches.
  costs       {key: price} laid over the search prices; keys ``route.PRICE_KEYS`` (belt, turn, ug,
              split, tap, long_tap, carry, long_carry, chest), an item name, or ``belts`` (all
              belt items x N); ``carry``/``long_carry`` accept None (off). A string
              "belt=2,ug=8" is parsed. A net or unit searched at other prices is searched again.
  pipe        (pipe, pipe-to-ground) prototype names fluid nets are laid with; default iron.
  standing    (tiles, pipe-to-ground ends): standing fluid carriers that are not entities of
              ``layout`` (they should also be in ``blocked``); fluid nets lay no pipe joining them.
  group_budget what a failed fluid net buys for passes in another order, in units of 20 net
              searches per failed net (``fluid_route.SEARCHES_A_SECOND``); None: ``FLUID_BUDGET``.
              Counted in searches, never a clock, so the same inputs give the same routes.
  first       net names / fnmatch patterns laid first, in that order.
  skip        net names / patterns left to the player (reported "manual").
  manual      nets left to the player the same way (a net file's ``status: manual``).
  keep        net names whose carriers in ``patch`` are kept or patched, never laid again whole.
  patch       {net: [fkp.Entity]}: the committed routes of nets none of whose ends moved. Each
              stands as is, is patched (a branch per new end), or is routed again whole.
  stale       {net: why}: routes in ``patch`` the caller knows no longer serve (judged faulty).
  seeds       {net: [fkp.Entity]}: pieces the player pinned; the net is laid through them.
  kept_seeds  {net: [fkp.Entity]}: seeds standing from an earlier call (``only=`` calls).
  memo        the last call's ``Routed.memo``; a net in it whose ends and ground are unchanged is
              not searched again (it fails with its last reason) unless named in ``again``.
  again       names / patterns that bypass ``memo`` and ``retry``.
  retry       a failed net is searched again "changed" (when its ground changed, default),
              "always", or "never".
  regions     [(mode, cell frame.Frame, label, net patterns or ())]; mode "avoid" (the nets keep
              off the frame's tiles) or "within" (stand only on them). Patterns () = every net
              outside sealed modules.
  net_settings {scope: routesettings.NetSettings}, scope "" (the build), a module path or a net;
              None: ``settingwords.resolve(flat)`` (the ``settings`` lines the source wrote).
  asks        the ask table (``calls.asks(flat, cat)`` result) the nets are sized to; None: made.
  only        None, every net with no carriers is routed; ("net", names or patterns) or
              ("unit", sealed module path or ""): only those are, the rest are left (``Routed.left``).
  units       {sealed unit path: its row of an earlier ``Routed.compiled``} for units whose routes
              stand in ``layout`` because an earlier call laid them (a script routing unit by unit).
  store       a folder path (str), a ``compiled.Store`` or None. See 5.
  on_net      ``on_net(net, status, carriers, why, took)`` called as each net lands: status
              "routed" or "unrouted"; carriers [fkp.Entity] in the layout's node; why str;
              took seconds (float). Its return value is ignored.
  on_reach    ``on_reach(net, which, k, n) -> [fkp.Entity] | None`` called as the router reaches
              a net (``which``: the pass's name, k of n). Answering entities makes the net stand
              as they are ("held", not searched). Not called for ribbon members.
  buildable   iterable of prototype names the force can build now, or None (nothing known: every
              rung the catalog has is allowed). Added by this carry (the prototype read a game).
  stop        callable -> bool, polled before each net and after each lands; true raises
              ``calls.Stopped``. Nets already told to ``on_net`` stand; no ``Routed`` returns.
  progress    callable(line: str), told at most every ``progress_every`` seconds (default 30.0,
              ``route.PROGRESS_EVERY``) how far the route is. Process-global while the call runs.

Result: ``route.Routed`` (a dataclass). In ``calls``, ``layout`` is an ``fkp.Layout`` in the
input's node; from ``route.route_layout`` it is a ``centres.Layout``.
  layout      the input layout with the route carriers added (nothing else is moved).
  lines       [str] the router's own report, one line per net and per unit.
  routed      [net] nets routed this call (includes pass-throughs).
  failed      {net: reason}: a net that cannot be routed is a row here, never an exception.
  kept        [net] nets whose carriers stand as they were (pinned / held).
  passes      int, 1.
  patched     {net: what its patch laid and kept}.
  again       {net: why its committed route was not kept}.
  memo        {net: {"key": ..., "why": ...}} of nets that failed; hand back as ``memo=``.
  compiled    {sealed unit path: {module, key, nets (its own, in order), from ("routed" |
              "twin <unit>" | "store" | None), stored (1 when this call wrote it), refused}}.
              Hand rows back as ``units=`` for the next unit.
  passthrough [net] routed nets that lay nothing (two ports meeting on an edge, a drill
              dropping straight into its consumer).
  pressure    {unit path ('' top): {module, key, frame [w, h], rounds, pres, tiles [[x, y,
              hist], ...]}} the negotiation's history (tiles relative to the unit's frame).
  levels      {unit path: {"nets": [...laid this call], "took": seconds}}.
  sizing      {"need": {(net, machine key, "in"|"out"): items/s}, "hand": items/s of one hand}.
  rides       {net: sorted nets whose carriers its route rides (a free lane, a shared hand)}.
  left        sorted nets an ``only=`` call left as they were.

Other calls in ``calls``: ``asks(flat, cat, model=None) -> AskTable`` (SPEC A3: what every
connection asks; ``rates.solve(flat)`` is the model), ``need_of(table)``, ``table_required(...)``,
``hands(layouts, flats, cat, *, mode, allow, ...) -> Laid`` and ``tier(layouts, flats, cat, *,
mode, allow, ...) -> Laid`` (the hand and belt-tier assignment steps; keyword meanings are in
their docstrings: ``mode`` "minimize"|"maximize" (tier also "yellow"), ``allow`` the rungs/tiers,
``layouts``/``flats`` dicts keyed by factory name, ``previous`` the committed layouts). Both return
``Laid(layouts, lines, checks, changed)``. ``enter`` / ``leave`` expose the converters.

------------------------------------------------------------------------------------------------
2. The netlist the router reads (``Flat``)
------------------------------------------------------------------------------------------------
The router never builds a ``Flat``; it reads one made by the elaborator (not carried). Any object
with these attributes works (a dataclass, a SimpleNamespace); attributes are read as written, so
**dict fields must be dicts**. Fields not listed are not read. "opt" = read with a default, may be
absent. Names are path-qualified with "/" (instance ``a`` in module instance ``m``: ``m/a``).

Flat
  name         str      the factory's name (a report label; the store's folder for the top level).
  path         str|None the design file the netlist came from. If this is an existing file, the
                        router reads/writes ``out/frames.json`` and reads ``out/territories.json``
                        beside it (section 5). Pass None (or a non-file) for no disk access.
  machines     {key: Machine}   every machine; key "<instance path>/<local>" ("a/m0", "x/c0").
  nets         {name: FlatNet}  logical nets by path-qualified name.
  insts        {path: Inst}     every instance, including sub-module instances.
  scopes       {module instance path: {child name: Inst}}  the children of each module instance.
  ports        {"<instance>/<port>": PortInst}   sealed modules' ports (opt).
  sealed       set of instance paths that are compile units: modules that declare ports (a
               sealed module is a unit whose own nets are routed alone inside its frame).
  port_tiles   {port key: (x, y, out, lane)}  the port's tile in the module's own cells (opt;
               filled by the router when it chooses one).
  port_records {port key: fkp.PortRec}   committed port tiles from the layout (opt).
  pairs        {"A|B": (A, B)}  two nets sharing one belt (lane A on the left, B on the right).
  lane_of      {net: "A|B"}     the pair each such net belongs to (opt; pairs and lane_of go
               together).
  _in_hold, _out_hold  {(machine or port key, item): [net, ...]}  the nets that name each end
               (what flows in / out of it). Private names; read as written.
  each         {group: [net, ...]}   ``net each`` groups, belt order (opt); bundles the same
               for ``bundle`` lines (opt). Both give ribbons (nets routed as one wide ribbon).
  chain        set of port keys where a belt runs on cell to cell (rates only; opt)
  stacks       {path: ...}  paths of stack instances; only the keys are read (opt).
  dnp          set of instance paths "do not populate"; ``is_dnp(key) -> bool`` is called with a
               machine key or instance path (opt; absent/empty: nothing is DNP).
  buffers      {path: "chest"|"module"} (opt, rates).
  literal_names {instance path: {name: machine key}} a Literal's named machines (opt).
  asserts      [(assert node, scope)]; ``resolve_ref(ref, scope)`` -> (Inst|None, [machine keys])
               (rates' asserts; give [] and any callable if you have none).
  circuit      object with ``.sets`` (rates; opt: None).
  ladders      {"" | instance path: [settings words]}, net_ladders {net: [settings words]}: the
               ``settings`` lines the source wrote; read by ``settingwords.resolve`` (opt).
  Written by the router onto the Flat: ``_hull`` (frame resolver, bound to every module Inst and
  PortInst), ``_own_frames``, ``_port_edges``, ``_fluid_edges``, ``_sizing``. Do not share one
  Flat between concurrent calls.

Machine   (one endpoint of the rate model)
  key        str     as in ``Flat.machines``.
  inst       str     path of the instance it belongs to.
  kind       str     the template kind that made it (connect reads it for chest/port tests).
  prototype  str     the entity name the machine is ("assembling-machine-2", "iron-chest").
  recipe     str|None
  needs      {item: items/s}  what it takes at full speed.
  makes      {item: items/s}  what it puts out at full speed; an unlimited source has
                     float("inf") (``rates.INF``).
  takes      frozenset|None   the items it accepts (None: any).
  sink       bool    it only takes (a chest, a lab, a void).
  drain      float|None  a sink's cap in items/s (None: unlimited).
  source     bool    unlimited supply (a mine without a rate, a provider chest).
  duty       float   its share of full speed (0..1), default 1.0.
  extra      dict    kind-specific facts; the keys the router reads: "port" ("load"/"pump"/
             truthy: the machine is a port conduit), "buffer", "role" (chest roles: provider,
             requester, buffer, void, engine, turbine), "items", "item", "limit", "request",
             "max", "trash", "quality", "recipe_quality", "modules", "spoils", "ug", "each",
             "at", "belt_end", "pipe_end", "mouth", "piece_end", "lit_port", "dnp", "open_port".
             Absent keys read as None; build only what the machine means.
  accepts(item) -> bool   ``takes is None or item in takes``.

FlatNet   (a logical net)
  name       str
  items      [str]   the items it carries (a net of fluids only is a pipe net).
  drivers    [(machine key, item)]     consumers [(machine key, item)]
  width      int     1; ``width 2`` = both lanes of one belt; above 2 a ribbon of one net.
  lane       "L"|"R"|None   its lane where it ends on a belt.
  line       int     source line (report only); declared bool; scope str: not read by the router.
  split      -- (the router reads ``str.split`` of the net *name*, not an attribute).
  stated     {(role, key, item): items/s}   rates the designer wrote on the net's ends (asks).
  intermittent  set of (role, key, item)    ends marked intermittent (asks).
  opt (getattr, default as stated): any (False: each driver reaches a consumer and each
             consumer is reached, not every driver every consumer), mode (None|"reach"|
             "balance"), level ("belt"|"lane"), straight (False: no turn in its route), when
             (None; a gated net), group, chain (None), sushi (``len(items) > 1``), hold (False).

PortInst  (a lane of a sealed module's belt end; the module's own endpoint in the netlist)
  key        "<instance>/<port>"        name  the port's name
  dir        "in" | "out" | "inout"     items [str] the left lane's items
  right      [str]|None   the right lane's items when the port is the pair ``A | B``
             (``right == items`` is the whole belt, ``both``); None for a one-lane port.
  lane       "L"|"R"|None  a one-lane port's pinned lane.
  side       "n"|"e"|"s"|"w"  the edge of the module's frame it opens on (module's own frame).
  pos        int|None   its cell's place along the side, None: chosen facing its partner.
  scope      str        the sealed instance's path.   module str: the module's name.
  box, shape the module's declared frame (as Inst.box / Inst.shape).
  rate       float|None, intermittent bool (opt; asks), cell (x, y)|None pinned cell.
  Methods read: ``all_items`` (items + right), ``both``, ``width_of(item)``, ``lanes()``, ``at()``.

Inst   (a placed or placeable instance)
  path       str    "/"-joined.        kind   str  the kind as written; "Literal" and "Bus" are
             special: a Literal's entities stand in the layout as given (pinned), a Bus is a frame
             of belts.
  params     dict   its parameters as written; kparams (opt) the same with the kind's defaults;
             core (opt) the core kind it resolves to (None: ``kind``).
  hints      dict   the placement hints: "at": (x, y) or (x, y, rot) in its parent's cells;
             "patch": resource name; "gap": int tiles of room round a sealed module.
  machines   [machine key]  every machine in it (recursively for a module).
  module     str|None   non-None: a sub-module instance (the module's name); None: a template
             or machine. A module instance is **sealed** when its path is in ``Flat.sealed``.
  scope      dict|None  name -> Inst for a module instance (also ``Flat.scopes[path]``).
  box        (x0, y0, x1, y1)|None  a module's declared frame: first and last cells about the
             instance's origin cell, in the module's own cells, unturned. None: a template's
             own area, or an undeclared module (then the box of its placed children).
  shape      [(x, y), ...]|None   a polygon frame (vertices about the origin); ``box`` is then
             its bounding box.
  literal    (entities, box, sig)|None  for a Literal: its entities in its file's cells, its
             area (first/last cells) about the file's (0, 0), and a signature.
  Also read by name: ``auto``, ``when``, ``line``.

How the router learns a frame, a sealed marking and where nets attach
  * A **sealed module** (``path in Flat.sealed``, ``inst.module`` set, ``inst.box`` or ``shape``
    declared) is a compile unit with a keep-out frame: no outside net may cross it except at its
    ports; its own nets are routed alone inside it. Its frame in the layout is ``inst.box``/
    ``shape`` placed by the layout's instance record ``lay.insts[path]`` (origin x, y and turn).
  * An unsealed module and a template/machine instance block only the entities they stand as.
  * For a **non-module, non-Literal instance** the router asks ``expand.fragment_of(flat, path,
    cat)`` (the prototype's template kinds in ``fragments.py``: Machine, Chest, Pole, Lab, Bus,
    AsmRow, SmelterRow, MinerRow, ... resolved through ``inst.kind``/``core``/``params``) for its
    area and its attach points ("roles"). A project whose machines are library source should hand
    the router such instances as **Literals** (``kind="Literal"``, ``literal=(entities, box,
    sig)``, entities placed in the layout) or as sealed modules with a declared box and ports,
    which the router reads without any fragment. Nets end on a Literal's machines through the
    machine keys in ``Flat.machines`` (``extra["lit_port"]``, ``extra["role"]``, ...).
  * A net's ends are (machine key, item) pairs in ``drivers`` / ``consumers``; a machine key that
    is a port key (in ``Flat.ports``) is the module's port: the router meets it at the port's
    tile on the module's frame edge (``flat.port_tiles`` / ``port_records``, else chosen facing
    the partner and written back by ``expand.port_edges``).

------------------------------------------------------------------------------------------------
3. The layout, in and out
------------------------------------------------------------------------------------------------
In (what ``calls.route`` takes): ``fkp.Layout`` (``fk.router.carried.fkp``; entities are
``fkp.Entity(key, name, piece, attrs)`` with ``piece = layout.node.piece(x, y, dir)``, the origin
cell and direction in the layout's ``node``; use ``layout.put(key, name, x, y, d, attrs)``).
Fields read: ``level``, ``name``, ``box`` (the frame, first/last cells; None allowed), ``node``,
``insts`` {path: ``fkp.Inst(path, kind, params, x, y, rot, sig)``: the instance's origin cell and
turn in the layout}, ``entities`` {key: fkp.Entity}. An entity's key is "<owner>/<local>": the
owner is the instance path of the machine it belongs to ("a/m0") or ``~<net>`` for a carrier.
Entity ``attrs`` the router reads are plain strings: ``net`` (a carrier's net), ``recipe``,
``ug`` (an underground end: "in" or "out"), ``config`` and the game fields the catalog knows.

Out: the same layout plus **route carriers**, keyed ``~<net>/<letter><k>`` with owner ``~<net>``:
``b<k>`` belts, ``u<k>`` underground belt ends, ``s<k>`` splitters, ``i<k>`` inserters (hands),
``p<k>`` pipes, ``g<k>`` pipe-to-ground ends, ``z<k>`` a lane pair's pieces; ``k`` counts from 0.
Each carries ``attrs["net"] = <net>``; a belt another net rides names its riders by lane
(``a+b``, ``a|b`` forms) and a lane pair's inserter carries ``a+b``. Carriers of the same net
are always one owner, so ``{k for k in lay.entities if k.startswith("~<net>/")}`` is a route.
The router changes nothing else: instances, machines and other nets' entities are untouched.
A net that fails has no carriers and a row in ``Routed.failed``.

Standing routes, held routes and seeds: a net whose ``~<net>/...`` carriers are already in the
layout is *standing* (not searched, judged as a fresh route is; one at fault fails with the
judge's reason and its carriers stay). ``patch`` / ``keep`` / ``stale`` are the committed routes
to keep or mend; ``seeds`` / ``kept_seeds`` pieces to lay a net through; ``on_reach`` answering
entities holds a net as they stand; ``skip`` / ``manual`` leave it to the player; ``units`` says
which sealed units an earlier call laid. All entity lists are ``fkp.Entity`` rows in the node of
their own piece (``entity.node``); ``calls`` reads each in its own node.

The router form (``centres.Layout``) holds ``centres.Entity(key, name, x, y, dir, attrs)`` by game
centre, ``centres.Inst(path, kind, params, rot, sig, origin, corner)`` (``corner`` the first cell
of the turned frame, worked out from ``flat``), claims with their last column/row left out, and a
``centres.Frame`` view of ``frame.Frame``. Convert with ``centres.enter(layout, cat, flat)`` /
``centres.leave(layout, cat, node)`` only.

------------------------------------------------------------------------------------------------
4. Settings, limits, stop, progress, availability
------------------------------------------------------------------------------------------------
Effort / policy settings come in three ways.
  * Keyword arguments of ``route``: hand (``hand``, ``pinned_hand``, ``hand_size``,
    ``hands_allow``), underground reach (``ug``), prices (``costs``), pipe material (``pipe``),
    order (``first``, ``skip``, ``manual``), retry (``retry``, ``again``, ``memo``), search size
    (``limit``, ``margin``, ``bounds``, ``group_budget``).
  * ``net_settings`` {scope: ``routesettings.NetSettings``}; scope "" is the build, a module
    instance path covers the nets inside it, a net name is that net; the most specific wins
    (``RouteCtx.settings_of``). ``NetSettings`` has ``hands`` (``handopts.Settings``: ``types``
    {inserter name: Choice} with modes "auto"/"off"/"only", ``far`` the long-handed row, mode
    "last" (default: only where no short hand routes) / "auto" / "off", ``count`` the number of
    hands at an end, a fixed int or auto), ``ground`` (``Choice("negotiate")`` default: a
    unit's nets negotiate for ground as they are laid; "off": each net laid once in order; its
    ``weight`` scales what a net pays for ground another holds) and ``share`` (``Choice("off")``
    turns riding other nets' carriers off). Each ``Choice(mode, weight=1.0, accept=False)``;
    ``accept`` says a shortfall there is the designer's choice (the judge reads it as limited by
    setting). Nothing escalates on its own: a route is laid under exactly what is set.
    Text form (``"far off, ground weight 2, share off"``, ``far=off,ground=*2``): build it with
    ``settingwords.resolve(flat=flat, build=("far off, share off",), files={net: words})`` ->
    the dict to pass; with nothing passed, the ``settings`` lines already on the Flat apply.
  * Width and lane are the net's own (``FlatNet.width``, ``FlatNet.lane``). The belt tier of
    ribbon tunnels is ``ug``; the tier of belts is the ``tier`` call's (``allow=``), not the
    router's. Sharing (riding) is ``share``; "ground / underground" is ``ground`` above, ``ug``,
    and the prices ``ug`` / ``split`` in ``costs``.
Limits: ``limit`` (states expanded per search), ``group_budget`` (fluid retry passes, counted in
searches). No wall clock decides a route: the same inputs give the same routes (the elapsed
seconds in ``on_net`` and ``Routed.levels`` are reports only).
Stop: ``stop=`` (``calls.Stopped``); or raise your own exception from ``on_net`` / ``on_reach``,
which propagates. Progress: ``progress=`` / ``progress_every=``; per-net results arrive through
``on_net``; ``on_reach`` is the hook that sees each net before it is searched.
Availability: ``buildable=`` is the force's set of buildable prototype names (None: unknown, so
every rung is taken). ``avail.py`` is the pure stand-in for the prototype's game read: it holds
one process snapshot installed for the length of the call (``avail.using``); ``avail.choose``
resolves "any"/"best" (``inserter=any`` on an instance) from that set, else ``avail.set_unread``'s
pick, else ``avail.LIBRARY``. Nothing is read from a file or a game.

------------------------------------------------------------------------------------------------
5. What it stores, and how to turn that off
------------------------------------------------------------------------------------------------
  * **Compile store** (``store=``): sealed units, keyed by everything their routes depend on, are
    written as ``<store>/<module>/<key>.json`` plus ``<store>/<module>/current`` and read back for
    a twin of the unit or a later call. ``store=None`` (the default) reads and writes nothing,
    and the compile keys are still computed. ``store="path/out/compiled"`` or
    ``compiled.Store(dir, more=(read-only dirs...), locked=None, held=False)`` points it at a
    directory; ``held=True`` writes nothing itself: ``store.take()`` returns what was made and
    ``compiled.write`` writes it. The store also looks (read only) for ``<out>/design/modules`` to
    say old entries exist, where ``<out>`` is the folder above ``dir``.
  * **Hull frames** (``hull.py``): when ``flat.path`` is an existing file, the router reads
    ``<dir of flat.path>/out/frames.json`` and ``out/territories.json`` and, **only with a
    store**, writes ``out/frames.json`` there after the units are laid. ``flat.path = None`` (or
    any path that is not a file) turns all of it off.
  * **Memo / process caches**: ``Routed.memo`` is returned, never saved. In-process only:
    ``hull._FILES`` (a file read cache), ``flat._sizing``, ``flat._own_frames``, the lane
    physics table, and ``route`` progress globals. ``stepstore.code_key()`` hashes the files of
    this folder once a process; it is part of every key, so any change to this package (the
    kernel file included) re-lays every stored unit once.
  * Nothing else writes: no log, no temp file, no design database. Environment: ``FK_NATIVE``
    (0 | check) only.

------------------------------------------------------------------------------------------------
6. Things to know
------------------------------------------------------------------------------------------------
  * Cut from the prototype (never carried): layout/territory/placer (automatic placement),
    terrain (the ground is ``blocked``), link and game I/O, surface, design, build, buildrun,
    background, sim, apply, togame, avail's file/game reads. ``steps`` is partial: only the ask
    table (``asks``, ``need_of``, ``table_required``, ``lane_graph``) and what the door needs;
    the door itself is ``calls``. ``expand`` is partial: attach points, port edges, frames and
    fragment lookup. ``terrain.fmt_amount``-style helpers are not present.
  * The ``Check`` type (``elaborate.Check(code, where, msg, line=0)``) is what the judge and
    ``steps`` return as findings.
  * The prototype's docstrings and comments cite documents and release numbers that are not
    here; ignore them.
"""
