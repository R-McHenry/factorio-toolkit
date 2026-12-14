"""The router's problem form: what the search reads for one call, and ``pose``, which makes it.

``Problem`` is the netlist of a call: its ends as machines (``Machine``), its nets with their
lanes, widths and figures (``NetSpec``), the instances the ends belong to (``Owner``), lane
pairs and holds. ``Call`` is one call's inputs (the problem, the layout the search
starts from, the ground, bounds and settings) with what is needed to read its answer. ``pose``
makes them from the design, the layout, the ask table and the options; the search reads them
(``route.jobs``, ``rates``, ``lanejob``) and ``answer.read`` reads its answer through them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..geom import cells as C
from ..layout.record import owner_kind
from . import standing as st


class Machine:
    """One end of a net as the search reads it: a machine of a Literal (its key, its owner, its
    prototype and recipe, what it needs, makes and takes)."""

    def __init__(self, key, inst, prototype, recipe=None):
        self.key, self.inst, self.kind = key, inst, "Literal"
        self.prototype, self.recipe = prototype, recipe
        self.needs, self.makes = {}, {}
        self.takes, self.sink, self.drain, self.source, self.duty = None, False, None, False, 1.0
        self.extra = {}

    def accepts(self, item):
        return self.takes is None or item in self.takes


class NetSpec:
    """One net of the call as the search reads it: its items, its ends (``drivers``,
    ``consumers``: (machine key, item)), its width and lane, its figures."""

    def __init__(self, name):
        self.name = name
        self.items, self.drivers, self.consumers = [], [], []
        self.width, self.lane = 1, None
        self.line, self.declared, self.scope = 0, True, ""
        self.stated, self.intermittent = {}, set()
        self.any, self.mode, self.level, self.straight = False, None, None, False
        self.when, self.group, self.chain, self.hold = None, None, None, False
        self.lane_cap = None            # the lane a wide net is dealt out at (P2), None: the lowest tier

    @property
    def sushi(self):
        return len(self.items) > 1


class Owner:
    """The instance an end belongs to, as the search reads one (a Literal of its machines)."""

    def __init__(self, path, box):
        self.path, self.kind, self.params, self.kparams, self.core = path, "Literal", {}, {}, None
        self.hints, self.machines, self.module, self.scope = {}, [], None, None
        self.box, self.shape = None, None
        self.literal = ((), tuple(box), "")
        self.auto, self.when, self.line = False, None, 0


class Problem:
    """The netlist of one call: ``machines`` {key: Machine}, ``nets`` {name: NetSpec}, ``insts``
    {path: Owner}, lane ``pairs`` and ``lane_of``, and holds."""

    def __init__(self, name):
        self.name, self.path = name, None
        self.machines, self.nets, self.insts, self.scopes, self.ports = {}, {}, {}, {}, {}
        self.sealed, self.port_tiles, self.port_records = set(), {}, {}
        self.pairs, self.lane_of, self._in_hold, self._out_hold = {}, {}, {}, {}
        self.each, self.bundles, self.chain, self.stacks, self.dnp = {}, {}, set(), {}, set()
        self.buffers, self.literal_names, self.asserts = {}, {}, []
        self.start_lane = {}            # {(net, belt end key): lane}: a lane stop at its start (F1)
        self.shared_ends = set()        # {(net, end key)}: a held net's end another net shares (F1)
        self.circuit, self.ladders, self.net_ladders = None, {}, {}

    def is_dnp(self, key):
        return False

    def resolve_ref(self, ref, scope=""):
        return None, []


@dataclass
class Call:
    """One call's inputs to the search, with what is needed to read its answer."""
    flat: object
    layout: object                      # the search's rows.Layout: rows by origin cell
    cat: object
    asks: object
    bounds: tuple
    blocked: frozenset
    net_settings: dict
    limit: int
    ug: str
    costs: dict
    hands_allow: list | None
    seeds: dict                         # {net: [rows.Entity]}
    patch: dict
    keep: tuple
    node: object                        # the project layout's node
    source: object                      # the project layout the call started from
    groups: dict                        # {name: standing.Group} given to the router
    fresh: tuple                        # nets laid with nothing standing
    standing_ends: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)      # {net: why}: not given to the router
    chosen: dict = field(default_factory=dict)      # {net: ((port, Edge), ...)}
    stand_ins: frozenset = frozenset()  # keys of stand-in entities
    originals: dict = field(default_factory=dict)   # {net: [project Entity]} player's pieces
    stale: dict = field(default_factory=dict)       # {net: why}: the judge says it falls short
    no_ground: frozenset = frozenset()  # nets whose effort does not allow going underground (P2)
    joined: set = field(default_factory=set)        # nets the player's own pieces already join
    lane_names: dict = field(default_factory=dict)  # {group: {carried lane net or pair: the layout's name}} (a net joined lane by lane)
    pair_groups: dict = field(default_factory=dict)  # {lane pair A|B: (A, B)}: two groups laid as one pair job (F1, H1)
    parts: dict = field(default_factory=dict)       # {carried net of a cut group: the group} (_split)
    #: {stand-in key: carried part}: an end of a part of a group cut at a module's edge
    #: (``ends._cut_modules``), laid as that part's belt where the part routes
    joints: dict = field(default_factory=dict)
    notes: dict = field(default_factory=dict)       # {group: text}: added to its reason if it fails
    kept_seeds: dict = field(default_factory=dict)  # {net: the player's pieces in its patch} (S4)


# -- posing a call ---------------------------------------------------------------------------------

def _row(rows, e, node):
    """A layout's entity as the search's row: its origin cell and direction read in ``node``
    (G22), its attributes the layout's values in a dict of their own."""
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    return rows.Entity(e.key, e.name, piece.xy(node), piece.dir(node), dict(e.attrs))


def pose(design, layout, table, options, catalog, gs, plan, boost=None, shared=(),
         bal_min=None) -> Call:
    """The search's inputs for the groups ``gs`` (``standing.Group``): their flat netlist,
    the layout, the sizing table and the settings. ``plan`` is the ``standing.Plan`` the groups
    were sorted by; the nets it sends to be grown or seeded have their standing pieces moved from
    the layout to the router's ``patch`` and ``seeds`` (S2, S4). ``boost``: {driver port: factor}
    the router sizes that driver end's hands for its figure times the factor (``_busy_again``:
    a drop onto a busy lane delivers less than the hand's rate, F1). ``shared``: {(net, end
    key)} ends known shared from a call over more nets (``lanes.shared_ends``; a net laid again
    alone beside partners that stand). ``bal_min``: {carried net: size} the smallest balancer a wide net may be laid
    with (N2: the next size after one whose laying the judge found short)."""
    from .search import fkp, rows as rowsmod
    from .ends import _cut_modules, _own_seed, _split
    from .ends import pose as _pose_ends
    from .ground import pose as _pose_ground
    from .lanes import belt_pairs, lane_stops, shared_ends
    from .lanes import pose as _pose_lanes
    from .settings import pose as _pose_settings
    from .ends import _ask_table
    node = layout.node
    cat = catalog
    flat = Problem(layout.name or design.name or "fk")
    ents = {}
    for k, e in layout.entities.items():
        ents[k] = _row(rowsmod, e, node)

    # the standing pieces of nets that are searched again leave the layout and go as patch/seeds
    patch, seeds, originals, out_stale, kept = {}, {}, {}, {}, {}
    # two nets on the two lanes of one belt, laid by the search's pair job ``A|B`` (F1, H1)
    pairs = belt_pairs(design, gs, node)
    for g in gs:
        word = plan.word(g.name) if plan is not None else st.FRESH
        route = layout.route_of(g.name)
        mine = [e for e in route if e.owned_by != "player"]
        player = [e for e in route if e.owned_by == "player"]
        if g.name in pairs:
            # one lane of a lane pair (F1) under the standing rules (S2, N6): a sorted GROW of
            # either lane goes to the search as a patch of the pair net ``A|B``, its pieces (the
            # pair's, owned ``~A|B``, and each lane's own) as they stand; a fresh one is laid
            # whole. A piece of the player's stays as ground
            pair = pairs[g.name][0]
            if word == st.GROW and mine:
                have = {e.key for e in patch.get(pair, ())}
                patch[pair] = patch.get(pair, []) + [ents[e.key] for e in mine
                                                     if e.key in ents and e.key not in have]
                out_stale[pair] = ("the judge says the standing route falls short of what the "
                                   "net asks now (S2)")
            for e in mine:
                ents.pop(e.key, None)
            continue
        if word in (st.GROW,) and mine:
            # S3, S4, H4: a net with seeds of the player's grows from its seeds (the carried
            # router's seeded search, its own pieces laid again around them); patched from its own
            # pieces alone, it was laid again beside the seeds, which then carried nothing
            patch[g.name] = [ents[e.key] for e in mine if e.key in ents]
            # the judge says the route falls short of its asks (S2): the router grows it over
            # what stands even where it finds the route whole by its own reading
            out_stale[g.name] = ("the judge says the standing route falls short of what the "
                                 "net asks now (S2)")
        elif word in (st.FRESH, st.GROW, st.SEEDED, st.DISCARD):
            pass
        if word == st.GROW and mine and player and g.name in patch and any(
                "|" in str(e.attr("net") or "") or "+" in str(e.attr("net") or "")
                for e in player):
            # S3, S4, H4: seeds on a shared belt (another net rides them) are part of the
            # committed route that is grown: they go with the toolkit's pieces in the patch and
            # are kept whole (the search's ``kept_seeds``). Handed over as seeds beside a
            # patch, the patch grew from the toolkit's pieces alone and laid the host again one
            # row over, the seeds left idle. (Plain seeds keep the seeded search: S7's gap
            # upstream of a patched belt is filled there, and the patch's growth detoured.)
            own = [_own_seed(ents[e.key], g.name) for e in player]
            patch[g.name] = patch[g.name] + own
            kept[g.name] = own
            originals[g.name] = list(player)
        elif word in (st.SEEDED, st.GROW, st.HELD) and player:
            seeds[g.name] = [_own_seed(ents[e.key], g.name) for e in player]
            originals[g.name] = list(player)
        for e in route:
            ents.pop(e.key, None)
        if word == st.FRESH or word == st.DISCARD:
            for e in mine:
                ents.pop(e.key, None)

    lay = rowsmod.Layout("factory", layout.name or "fk", node=node)
    insts = {}
    for path, rec in layout.insts.items():
        insts[path] = fkp.Inst(path, "Literal", {}, rec.x, rec.y, int(rec.rot) % 4, "")
    lay.insts = insts
    lay.entities = ents

    out = Call(flat=flat, layout=lay, cat=cat, asks=None, bounds=(0, 0, 0, 0),
                  blocked=frozenset(), net_settings={}, limit=int(options.work or 60000),
                  ug="yellow", costs={}, hands_allow=None, seeds=seeds, patch=patch,
                  keep=(), node=node, source=layout, groups={}, fresh=(),
                  originals=originals, stale=out_stale, kept_seeds=kept)

    # ends -> machines -------------------------------------------------------------------------
    stand = {}
    cellsets = {}
    for e in layout.entities.values():
        for c in layout.cells(cat, e):
            cellsets.setdefault(c, e)
    anchors = {}
    for g in gs:
        pts = []
        for c in g.conns:
            if c.cells:
                pts.append(c.cells[0])
            elif c.edge is not None:
                (x, y), side = c.edge
                dx, dy = C.side_step(side)
                pts.append((x + dx, y + dy))
        anchors[g.name] = pts
    from ..judge import carriers as carriersmod
    # S4 S5: a net's own seeds (a held route that does not connect, the player's seed pieces)
    # go to the router as its seeds, the route grown through them: they are no player's belt
    # an end is moved onto (``_reduce``), which would leave the net with ends on pieces the
    # carried layout no longer holds
    seeded = {e.key for rows in seeds.values() for e in rows}
    base_graph = carriersmod.graph(layout.with_entities(
        remove=[k for k, e in layout.entities.items()
                if owner_kind(e.owner) == "net" and (e.owned_by != "player" or k in seeded)]),
        cat)
    flat.__dict__.update(_graph=base_graph, _cellsets=cellsets, _anchors=anchors,
                         _bal_min=dict(bal_min or {}))
    rows = []                       # (name, role, key, item, rate, conn) for the sizing table
    taken_by_edges = set()
    work = []
    for g0 in sorted(gs, key=lambda g: g.name):
        # a group the player's own belts carry through (a module's hand-laid belts) is routed
        # as its parts outside them, each to the player's belt at the port (N1, S3)
        parts = _split(design, table, layout, g0, base_graph, cellsets)
        if len(parts) == 1 and parts[0][1] is g0:
            # I1 M13: a group crossing a module's edge with nothing standing there is laid as
            # its parts each side, the inside one held to the module's area
            parts = _cut_modules(design, table, layout, g0, cellsets)
            if len(parts) > 1:
                seen_at = {}
                for _b, gp in parts:
                    for c in gp.conns:
                        seen_at.setdefault(c.port, set()).add(_b)
                flat.__dict__.setdefault("_joint_ports", set()).update(
                    p for p, bs in seen_at.items() if len(bs) > 1)
        if len(parts) > 1 or parts[0][1] is not g0:
            patch.pop(g0.name, None)
            out_stale.pop(g0.name, None)
        for base, g in parts:
            work.append((base, g0, g))
    posed = []
    for base, g0, g in work:
        if base != g0.name:
            out.parts[base] = g0.name
        flat.__dict__["_part"] = base
        problems, chosen, is_joined, ends, belt_ends, carrier_ends = _pose_ends(
            design, layout, cat, flat, lay, gs, g, base_graph, cellsets, anchors, taken_by_edges,
            stand, options)
        _pose_lanes(design, layout, cat, flat, out, options, g0, base, g, ends, belt_ends,
                    carrier_ends, problems, chosen, is_joined, seeds, patch, out_stale, base_graph,
                    rows, boost, pairs)
        posed.append((base, g, ends))
    # F1, J1: a net that starts on a belt whose other lane carries what goes no further holds
    # its own lane there, and its route stops the other (``lanes.lane_stops``)
    flat.start_lane = {nk: ln for nk, ln in lane_stops(design, posed, base_graph, cat).items()
                       if nk[0] in flat.nets and nk[0] not in flat.lane_of}
    # F1, H1: a net held to one lane that ends at a belt another net brings on the other lane
    flat.shared_ends = shared_ends(posed, flat) | {(n, k) for n, k in shared
                                                   if n in flat.nets and n not in flat.lane_of
                                                   and flat.nets[n].lane in ("L", "R")}
    # a lane pair one of whose nets could not be posed is no pair: its other net fails with it
    # (the pair job lays the two lanes together, F1)
    for pair, (a, b) in list(out.pair_groups.items()):
        lost = [n for n in (a, b) if n not in flat.nets]
        if not lost:
            continue
        for n in (a, b):
            if n in flat.nets:
                del flat.nets[n]
                out.failed[n] = (f"its lane partner {lost[0]} on the pair's belt could not be "
                                 f"posed: {out.failed.get(lost[0], 'no end')}")
            flat.lane_of.pop(n, None)
            out.groups.pop(n, None)
        flat.pairs.pop(pair, None)
        del out.pair_groups[pair]
        for hold in list(flat._in_hold.values()) + list(flat._out_hold.values()):
            if pair in hold:
                hold.remove(pair)
    for m in flat.machines.values():
        drives = any(k == m.key for fn in flat.nets.values() for k, _i in fn.drivers)
        takes = any(k == m.key for fn in flat.nets.values() for k, _i in fn.consumers)
        if drives and not takes:
            m.source, m.makes = True, {}
        elif takes and not drives:
            m.sink, m.needs = True, {}
        if m.takes is None and m.recipe and cat.has_recipe(m.recipe):
            # what a hand puts into it: its recipe's items (``World.takes`` adds what the game
            # lets a hand put in beyond them, ``Catalog.hand_takes``). Unset, every machine
            # took anything, so another net's item on a host's lane read as picked into any
            # consumer beside it and no host was ever usable (H1, H3)
            # TEST: H1 H3 tests/test_router_p26_h3_sharing.py (the copper net rides the gears)
            m.takes = frozenset(i["name"] for i in cat.recipe(m.recipe).get("ingredients") or ()
                                if i.get("type") != "fluid")
    out.stand_ins = frozenset(stand)
    out.joints = {k: n for k, n in flat.__dict__.get("joints", {}).items() if k in stand}
    # a lane group's patch that the ends did not make a pair is laid whole (F1, S2)
    for k in [k for k in patch if "|" in k and k not in flat.pairs]:
        patch.pop(k)
        out_stale.pop(k, None)
    out.asks = _ask_table(flat, rows, out.groups)

    # the ground ---------------------------------------------------------------------------------
    _pose_ground(design, options, node, cat, lay, flat, stand, out)

    # settings -----------------------------------------------------------------------------------
    _pose_settings(options, cat, out)
    return out
