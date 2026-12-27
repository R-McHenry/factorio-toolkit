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
        self.lane_cap = None            # one lane of the tier the net is placed at (P2), None: the lowest tier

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


@dataclass(frozen=True)
class Connector:
    """An edge port as a route's end (M16, pass 55): the edge itself, taking no tile on either
    side. ``src`` -> ``dst`` is the way items cross it (the cell they leave, the cell they enter),
    ``inside`` / ``outside`` the module's cells either side. The net it ends (``rank`` 0: the
    items leave the net across it) has its last belt on ``src`` pointing across; the net it
    starts (``rank`` 1) has its first belt on ``dst``, fed across. Nothing stands on either
    cell for it: what the other side places there, if anything, is that side's own route. The
    search reads it as a port node threaded into that edge (``search.connect._port_joints``)."""
    src: tuple
    dst: tuple
    inside: tuple
    outside: tuple
    rank: int = 0
    fluid: object = None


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
        self.end_lane = {}              # {(net, end key): lane}: a net's ends on different lanes (F1)
        self.pair_ends = {}             # {lane pair: {end key: {net: {its lanes there}}}} (F1, H1)
        self.circuit, self.ladders, self.net_ladders = None, {}, {}
        self.connectors = {}            # {end key: Connector}: the edge ports ended at (M16)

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
    fresh: tuple                        # nets placed with nothing standing
    standing_ends: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)      # {net: why}: not given to the router
    chosen: dict = field(default_factory=dict)      # {net: ((port, Edge), ...)}
    stand_ins: frozenset = frozenset()  # keys of stand-in entities
    originals: dict = field(default_factory=dict)   # {net: [project Entity]} player's pieces
    stale: dict = field(default_factory=dict)       # {net: why}: the judge says it falls short
    no_ground: frozenset = frozenset()  # nets whose effort does not allow going underground (P2)
    no_underground: frozenset = frozenset()  # tiles underground tunnels may not pass through
    ug_ends: tuple = ()                      # ((x, y), name, heading, kind) single-ug combine hazards
    joined: set = field(default_factory=set)        # nets the player's own pieces already join
    lane_names: dict = field(default_factory=dict)  # {group: {carried lane net or pair: the layout's name}} (a net joined lane by lane)
    pair_groups: dict = field(default_factory=dict)  # {lane pair A|B: (A, B)}: two groups placed as one pair job (F1, H1)
    parts: dict = field(default_factory=dict)       # {carried net of a cut group: the group} (_split)
    notes: dict = field(default_factory=dict)       # {group: text}: added to its reason if it fails
    kept_seeds: dict = field(default_factory=dict)  # {net: the player's pieces in its patch} (S4)
    #: B9 S2 (pass 44): {group: {key: module}}: the pieces of an inside part of the group that
    #: stood carrying it (a module routed alone and pasted), kept as they stand
    kept_inside: dict = field(default_factory=dict)
    #: {group: [text]}: what became of each standing inside part, added to the group's row
    inside_notes: dict = field(default_factory=dict)
    kept_whole: set = field(default_factory=set)    # groups whose every part is kept inside
    found: list = field(default_factory=list)       # findings of the posing (B9: an inside part placed again)
    kept_off: frozenset = frozenset()   # cells nothing may be built on (Z5): no net's end either


# -- posing a call ---------------------------------------------------------------------------------

def _area_of(design, path, node):
    inst = design.instances.get(path)
    if inst is None or inst.area is None:
        return None
    a = inst.area.in_(node)
    return set(C.box_cells(a.tuple(node))) if hasattr(a, "tuple") else set(a.cells(node))


def _inside_standing(design, table, layout, cat, g0, parts, joint, own, cellsets):
    """The inside parts of group ``g0`` (cut at module edges, ``ends._cut_modules``) whose own
    pieces stand inside the module's area (B9, S2, pass 44): [(group, part name, module path,
    keys, (carried?, text))]. A part is carried where its pieces reach each of its cut ports'
    inside cells and the judge, reading the module alone (``readings.part_carried``), finds it
    connected, leaking nothing and meeting its own asks."""
    from .readings import part_carried
    node = layout.node
    out = []
    for base, gp in parts:
        inner = [c for c in gp.conns if c.port in joint and c.inner and c.edge is not None]
        if not inner:
            continue                            # the outside part
        m = gp.scope
        area = _area_of(design, m, node)
        if area is None:
            continue
        keys = tuple(sorted(k for k in own
                            if all(c in area for c in layout.cells(cat, layout.entities[k]))))
        if not keys:
            continue                            # nothing stands inside: placed as pass 43 places it
        missing = [c.port for c in inner
                   if cellsets.get(tuple(c.edge[0])) is None
                   or cellsets[tuple(c.edge[0])].key not in keys]
        if missing:
            out.append((g0.name, base, m, keys, (False, "the standing pieces do not reach "
                                                 + ", ".join(sorted(missing)))))
            continue
        _loose, met, text = part_carried(design, layout, table, m, gp.parts, catalog=cat)
        out.append((g0.name, base, m, keys, (bool(met), text or "not judged")))
    return out


def _outside_standing(design, table, layout, cat, g0, parts, inside_keys, own, cellsets):
    """The other parts of cut group ``g0`` whose own pieces still carry them (N6, S2), in the
    form of ``_inside_standing`` with no module: the run of the group's standing pieces, outside
    the inside parts, that reaches the part's ports and no other part's, where the judge,
    reading the part with that run alone, finds it connected, leaking nothing and meeting its own
    asks. So a bus grown by a lane or a consumer keeps every leg that still serves, whatever
    number the part has now."""
    from ..judge import carriers as carriersmod
    from ..judge import flat as fl
    from .readings import part_carried
    free = set(own) - set(inside_keys)
    if not free:
        return []
    ends = {}                                   # part -> the cells its own side ends on
    for base, gp in parts:
        if any(c.inner and c.edge is not None and layout.entities.get(c.machine) is None
               and design.ports[c.port].instance for c in gp.conns):
            continue                            # an inside part (``_inside_standing``)
        if gp.conns and all(c.edge is not None for c in gp.conns):
            ends[base] = [tuple(c.edge[0]) if c.inner else tuple(fl.across(c.edge))
                          for c in gp.conns]
    graph = carriersmod.graph(layout, cat)
    near = {}
    for a, to in graph.succ.items():
        for b, _via in to:
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
    for a, b, _via in graph.joins:
        near.setdefault(a[0], set()).add(b[0])
        near.setdefault(b[0], set()).add(a[0])
    at = {c: k for k in free for c in layout.cells(cat, layout.entities[k])}
    out = []
    for base, gp in parts:
        cells = ends.get(base)
        if not cells or not all(c in at for c in cells):
            continue
        run, todo = set(), [at[c] for c in cells]
        while todo:
            k = todo.pop()
            if k not in run:
                run.add(k)
                todo.extend(x for x in near.get(k, ()) if x in free)
        others = {c for b, cs in ends.items() if b != base for c in cs} - set(cells)
        if any(at.get(c) in run for c in others):
            continue
        alone = layout.with_entities(remove=[k for k, e in layout.entities.items()
                                             if owner_kind(e.owner) == "net" and k not in run
                                             and e.owned_by != "player"])
        _loose, met, text = part_carried(design, alone, table, "", gp.parts, catalog=cat)
        if met:
            out.append((g0.name, base, "", tuple(sorted(run)), (True, text)))
    return out


def _legs_of(design, layout, cat, parts, keys) -> dict:
    """{key: part name} of the player's pieces ``keys`` of a cut group (S5): each run of them that
    joins is the part's whose ends it stands on, where it stands on the ends of one part alone."""
    from ..judge import carriers as carriersmod
    from ..judge import flat as fl
    keys = {k for k in keys if k in layout.entities}
    at = {c: k for k in keys for c in layout.cells(cat, layout.entities[k])}
    graph = carriersmod.graph(layout, cat)
    near = {}
    for a, b in [(a, b) for a, to in graph.succ.items() for b, _via in to] + [
            (a[0], b[0]) for a, b, _via in graph.joins]:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    touch = {}                              # a piece on an end -> the parts it is an end of
    for base, gp in parts:
        for c in gp.conns:
            if c.edge is not None:
                cell = tuple(c.edge[0]) if c.inner else tuple(fl.across(c.edge))
                if cell in at:
                    touch.setdefault(at[cell], set()).add(base)
    out, seen = {}, set()
    for first in sorted(keys):
        if first in seen:
            continue
        run, todo = set(), [first]
        while todo:
            k = todo.pop()
            if k not in run:
                run.add(k)
                todo.extend(x for x in near.get(k, ()) if x in keys)
        seen |= run
        whose = set().union(*(touch.get(k, set()) for k in run))
        if len(whose) == 1:
            out.update(dict.fromkeys(run, next(iter(whose))))
    return out


def _standing_parts(design, table, layout, cat, g0, parts, joint, own, cellsets):
    """Every part of cut group ``g0`` that its standing pieces may still carry (S2, N6)."""
    inside = _inside_standing(design, table, layout, cat, g0, parts, joint, own, cellsets)
    held = {k for _g, _b, _m, keys, _r in inside for k in keys}
    return inside + _outside_standing(design, table, layout, cat, g0, parts, held, own, cellsets)


def _kept_inside(cands, gs, out) -> dict:
    """{(group, part name): keys} of the standing inside parts kept (B9, S2, pass 44), and the
    notes and findings of the rest in ``out``. A piece two groups share (a lane pair's belt) is
    kept only where both groups' parts there are kept."""
    from ..report import Finding
    kept = {(g, b): (m, keys) for g, b, m, keys, (ok, _t) in cands if ok}
    names = {g.name for g in gs}
    while True:
        drop = None
        for (g, b), (m, ks) in kept.items():
            for k in ks:
                others = [x for x in k.rpartition("/")[0][1:].replace("+", "|").split("|")
                          if x and x != g and x in names]
                if any(not any(og == o and k in oks for (og, _ob), (_om, oks) in kept.items())
                       for o in others):
                    drop = (g, b)
                    break
            if drop:
                break
        if drop is None:
            break
        kept.pop(drop)
        cands = [c if (c[0], c[1]) != drop else (c[0], c[1], c[2], c[3], (
            False, "a piece it shares with another net's part there is placed again"))
            for c in cands]
    for g, b, m, keys, (ok, text) in cands:
        if (g, b) in kept:
            out.kept_inside.setdefault(g, {}).update({k: m for k in keys})
            out.inside_notes.setdefault(g, []).append(
                f"its part inside {m} stands and is kept ({len(keys)} pieces, nothing placed or "
                "taken up there): the outside part ends at the module's ports (B9, S2)" if m else
                f"a leg outside the modules stands and is kept ({len(keys)} pieces, N6)")
        else:
            out.inside_notes.setdefault(g, []).append(
                f"its part inside {m} is placed again: {text}")
            out.found.append(Finding(
                "inside-not-carried", m,
                f"net {g}: the pieces standing inside {m} do not carry its part there ({text}); "
                "that part is placed again", step="route", warning=True))
    return {k: v[1] for k, v in kept.items()}


def taken_up(layout, names, car) -> list:
    """The keys of the toolkit's pieces of ``names`` in ``layout`` a placing again takes up: all
    but a standing inside part the call kept (B9, S2, pass 44: never taken up)."""
    keep = {k for ks in getattr(car, "kept_inside", {}).values() for k in ks}
    return [e.key for n in names for e in layout.route_of(n)
            if e.owned_by != "player" and e.key not in keep]


def _kept_row(e, groups):
    """A kept inside piece as the search's layout holds it (B9, pass 44): standing, named by no
    net the call places (``<group>:k``), so the search neither counts it as the group's route
    nor places over it."""
    import dataclasses as dc

    def nm(v):
        if not isinstance(v, str):
            return v
        return "|".join("+".join(f"{x}:k" if x in groups else x for x in lane.split("+"))
                        for lane in v.split("|"))
    owner, _, local = e.key.rpartition("/")
    key = "~" + nm(owner[1:]) + "/" + local
    attrs = {a: (nm(v) if a in ("net", "host") else v) for a, v in e.attrs.items()}
    return dc.replace(e, key=key, attrs=attrs)


#: a splitter's game settings, named as the game's blueprint names them: the layout's form (L1).
#: The carried search holds them as one ``config`` JSON attribute of its own; ``search_attrs``
#: and ``layout_attrs`` are the one crossing between the two forms.
SPLITTER_FIELDS = ("filter", "input_priority", "output_priority")


def _is_splitter(name) -> bool:
    return str(name).endswith("splitter")


def search_attrs(name, attrs) -> dict:
    """A layout entity's attributes as the search holds them: a splitter's settings
    (``SPLITTER_FIELDS``) in one ``config`` JSON attribute."""
    out = dict(attrs)
    if not _is_splitter(name) or not any(k in out for k in SPLITTER_FIELDS):
        return out
    from ..layout.blueprint import _dec
    from .search.codec import config_text
    fields = {k: _dec(str(out.pop(k))) for k in SPLITTER_FIELDS if k in out}
    out["config"] = config_text(fields)
    return out


def layout_attrs(name, attrs) -> dict:
    """The search's attributes of a piece as the layout holds them: a splitter's ``config`` JSON
    as its fields, each its own attribute (``SPLITTER_FIELDS``, the codec's text form)."""
    import json
    out = dict(attrs)
    if not _is_splitter(name) or "config" not in out:
        return out
    try:
        fields = json.loads(out["config"] or "{}")
    except (TypeError, ValueError):
        return out
    if not isinstance(fields, dict) or any(k not in SPLITTER_FIELDS for k in fields):
        return out
    from ..layout.blueprint import _enc
    del out["config"]
    for k, v in fields.items():
        if v is not None:
            out[k] = _enc(v)
    return out

# TEST: L1 a splitter's priority the search sets reaches the layout as output_priority (and the
#   blueprint); a layout's output_priority reaches the search as its config


def _row(rows, e, node):
    """A layout's entity as the search's row: its origin cell and direction read in ``node``
    (G22), its attributes the layout's values in a dict of their own (a splitter's settings in
    the search's ``config``, ``search_attrs``)."""
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    return rows.Entity(e.key, e.name, piece.xy(node), piece.dir(node),
                       search_attrs(e.name, e.attrs))


def pose(design, layout, table, options, catalog, gs, plan, boost=None, shared=(),
         bal_min=None) -> Call:
    """The search's inputs for the groups ``gs`` (``standing.Group``): their flat netlist,
    the layout, the sizing table and the settings. ``plan`` is the ``standing.Plan`` the groups
    were sorted by; the nets it sends to be grown or seeded have their standing pieces moved from
    the layout to the router's ``patch`` and ``seeds`` (S2, S4). ``boost``: {driver port: factor}
    the router sizes that driver end's hands for its figure times the factor (``_busy_again``:
    a drop onto a busy lane delivers less than the hand's rate, F1). ``shared``: {(net, end
    key)} ends known shared from a call over more nets (``lanes.shared_ends``; a net placed again
    alone beside partners that stand). ``bal_min``: {carried net: size} the smallest balancer a wide net may be placed
    with (N2: the next size after one whose placing the judge found short)."""
    from .search import fkp, rows as rowsmod
    from .ends import _cut_modules, _own_seed, _split
    from .ends import pose as _pose_ends
    from .ground import pose as _pose_ground
    from .lanes import belt_pairs, connector_stops, end_lanes, lane_stops, shared_ends
    from .lanes import pose as _pose_lanes
    from .settings import pose as _pose_settings
    from .tiers import named_rate
    from .ends import _ask_table
    node = layout.node
    cat = catalog
    flat = Problem(layout.name or design.name or "fk")
    ents = {}
    for k, e in layout.entities.items():
        ents[k] = _row(rowsmod, e, node)
    ents_all = dict(ents)

    # the standing pieces of nets that are searched again leave the layout and go as patch/seeds
    patch, seeds, originals, out_stale, kept = {}, {}, {}, {}, {}
    # two nets on the two lanes of one belt, placed by the search's pair job ``A|B`` (F1, H1)
    def lane_rate(g):
        return named_rate(cat, options.effort.of(g.name, g.scope)) / 2.0
    pairs = belt_pairs(design, gs, node, lane_rate)
    for g in gs:
        word = plan.word(g.name) if plan is not None else st.FRESH
        route = layout.route_of(g.name)
        mine = [e for e in route if e.owned_by != "player"]
        player = [e for e in route if e.owned_by == "player"]
        if g.name in pairs:
            # one lane of a lane pair (F1) under the standing rules (S2, N6): a sorted GROW of
            # either lane goes to the search as a patch of the pair net ``A|B``, its pieces (the
            # pair's, owned ``~A|B``, and each lane's own) as they stand; a fresh one is placed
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
            # router's seeded search, its own pieces placed again around them); patched from its own
            # pieces alone, it was placed again beside the seeds, which then carried nothing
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
            # patch, the patch grew from the toolkit's pieces alone and placed the host again one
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
    inside_cands = []               # (group, part name, module, keys, reading) (B9, pass 44)
    nested_by = {}                  # {group: (group, its parts holding a module with an area, pieces)}
    for g0 in sorted(gs, key=lambda g: g.name):
        # a group the player's own belts carry through (a module's hand-placed belts) is routed
        # as its parts outside them, each to the player's belt at the port (N1, S3)
        parts = _split(design, table, layout, cat, g0, base_graph, cellsets,
                       handed=flat.__dict__.setdefault("_handed", {}))
        word0 = plan.word(g0.name) if plan is not None else st.FRESH
        own = frozenset(e.key for e in layout.route_of(g0.name) if e.owned_by != "player") \
            if word0 in (st.GROW, st.FRESH) else frozenset()
        if not (len(parts) == 1 and parts[0][1] is g0):
            # B9 (pass 44): a group cut at the player's belts whose own pieces stand at a
            # module's port: each part is cut there too, and its inside part may be kept.
            # M14 (card 0032): a module that states an area is shut: each part is cut at its
            # ports whether or not anything stands there
            # (a group with seeds of the player's keeps pass 44's cut, only where its own pieces
            # stand: its seeds go to the search under the group's name, and a part cut off them
            # placed over them, the story's i7m3 at pass 46: found, not built)
            sub, nested_at = [], []
            for _b, gp in parts:
                info = {}
                got = _cut_modules(design, table, layout, gp, cellsets, own=own, info=info,
                                   options=options)
                nested_at += [b in info.get("nested", ()) for b, _g in got]
                sub.extend(got)
            if len(sub) > len(parts):
                before = list(parts)
                names = [g0.name] + [f"{g0.name}:p{k}" for k in range(1, len(sub))]
                nest = {names[k] for k, x in enumerate(nested_at) if x}
                parts = list(zip(names, [gp for _b, gp in sub]))
                seen_at = {}
                for _b, gp in parts:
                    for c in gp.conns:
                        seen_at.setdefault(c.port, set()).add(_b)
                joint = {p for p, bs in seen_at.items() if len(bs) > 1 and p in {
                    q for q in seen_at if design.ports.get(q) is not None
                    and design.ports[q].kind == "edge"}}
                if own:
                    inside_cands.extend(_standing_parts(design, table, layout, cat, g0, parts,
                                                        joint, own, cellsets))
                if nest:
                    nested_by[g0.name] = (g0, nest, [], before)
        elif len(parts) == 1 and parts[0][1] is g0:
            # I1 M13: a group crossing a module's edge with nothing standing there is placed as
            # its parts each side, the inside one held to the module's area. B9 (pass 44): where
            # the group's own pieces stand on the port's inside cell (a module routed alone and
            # pasted), it is cut there too, and the inside part may be kept (below)
            info = {}
            parts = _cut_modules(design, table, layout, g0, cellsets, own=own, info=info,
                                 options=options)
            if info.get("nested"):
                nested_by[g0.name] = (g0, info["nested"], [e for e in layout.route_of(g0.name)
                                                          if e.owned_by != "player"], None)
            if len(parts) > 1:
                seen_at = {}
                for _b, gp in parts:
                    for c in gp.conns:
                        seen_at.setdefault(c.port, set()).add(_b)
                joint = {p for p, bs in seen_at.items() if len(bs) > 1}
                if own:
                    inside_cands.extend(_standing_parts(design, table, layout, cat, g0, parts,
                                                        joint, own, cellsets))
        if len(parts) > 1 or parts[0][1] is not g0:
            patch.pop(g0.name, None)
            out_stale.pop(g0.name, None)
        for base, g in parts:
            work.append((base, g0, g))
    # B9 S2 (pass 44): the inside parts the standing pieces carry are kept: nothing placed, nothing
    # taken up; the outside part ends at the module's port and meets them there
    kept_parts = _kept_inside(inside_cands, gs, out)
    # a part holding a module that states an area of its own is cut only to be kept: where it is
    # not kept, the group is placed whole, as before (its nested cut is not made, pass 43)
    for gname, (g0, names, mine, fallback) in nested_by.items():
        if all((gname, b) in kept_parts for b in names):
            continue
        for b in [b for g, b in kept_parts if g == gname]:
            del kept_parts[(gname, b)]
        out.kept_inside.pop(gname, None)
        out.inside_notes[gname] = [x.replace("is kept (", "is not kept (").split(" (")[0]
                                   for x in out.inside_notes.get(gname, ())] + [
            "the group is placed as before, uncut at the module's ports (a part holding a module "
            "with an area of its own is cut there only where it stands carried)"]
        work = [w for w in work if w[1].name != gname] + (
            [(b, g0, gp) for b, gp in fallback] if fallback else [(gname, g0, g0)])
        if not fallback and mine and gname not in pairs:
            patch[gname] = [ents_all[e.key] for e in mine if e.key in ents_all]
            out_stale[gname] = ("the judge says the standing route falls short of what the net "
                                "asks now (S2)")
    if kept_parts:
        work =[w for w in work if (w[1].name, w[0]) not in kept_parts]
        keys = {k for ks in kept_parts.values() for k in ks}
        for n in list(patch):
            patch[n] = [e for e in patch[n] if e.key not in keys]
        for k in sorted(keys):
            e = layout.entities[k]
            r = _kept_row(_row(rowsmod, e, node), {g for g, _b in kept_parts})
            ents[r.key] = r
        posed_groups = {w[1].name for w in work}
        for g0 in gs:
            if g0.name not in posed_groups and any(g == g0.name for g, _b in kept_parts):
                out.kept_whole.add(g0.name)
    # F1 H1 (pass 55): a connector carries both lanes of the belt crossing it, so the lane
    # pairs are read on the parts: two parts on the two lanes of one connector, on one side of
    # it, are one belt there (``lanes.belt_pairs``)
    import dataclasses as _dc
    part_pairs = belt_pairs(design, [_dc.replace(g, name=base) for base, _g0, g in work], node,
                            lane_rate)
    # S4 M14 (pass 57): a seeded group is cut and shut as any other; each seed of the player's
    # goes to the search with the part whose box it stands in (the innermost part's whose
    # module's area holds it; the outermost part's otherwise), named by that part, so a part never
    # (legs of a bus stand in no module's area: a run of seeds that reaches one leg's ends and no
    # other's is that leg's, S5)
    # places over a seed it was not told of
    # TEST: S4 M14 tests/test_router_p57_cut_every_port.py a seed inside the box is the inside
    #       part's
    by_group = {}
    for base, g0, g in work:
        by_group.setdefault(g0.name, []).append((base, g))
    for gname, plist in by_group.items():
        if len(plist) < 2 or gname not in seeds:
            continue
        areas = []
        for base, g in plist:
            area = _area_of(design, g.scope, node) if g.scope else None
            areas.append((g.scope.count("/") + 1 if g.scope else 0, base, area))
        areas.sort(key=lambda r: -r[0])
        outer = min(plist, key=lambda bg: (bg[1].scope.count("/") + 1 if bg[1].scope else 0))[0]
        rows_ = seeds.pop(gname)
        legs = _legs_of(design, layout, cat, plist, {e.key for e in originals.get(gname, ())})
        for e in rows_:
            base = legs.get(e.key) or next(
                (b for _d, b, a in areas if a is not None and tuple(e.cell) in a), outer)
            attrs = dict(e.attrs)
            v = attrs.get("net")
            if isinstance(v, str):
                attrs["net"] = "|".join("+".join(base if x == gname else x for x in lane.split("+"))
                                        for lane in v.split("|"))
            # (called by its part, so that no piece the search numbers for another part takes its
            # key; the answer knows the player's piece by its place)
            key = f"~{base}/held.{e.key.rpartition('/')[2]}" if e.key in legs else e.key
            seeds.setdefault(base, []).append(rowsmod.Entity(key, e.name, e.cell, e.dir, attrs))
    posed = []
    for base, g0, g in work:
        if base != g0.name:
            out.parts[base] = g0.name
        # M14 (card 0032): the modules each part's nets are written in (``ground.pose`` shuts a
        # box to a part none of whose nets is written inside it)
        flat.__dict__.setdefault("_part_scopes", {})[base] = frozenset(
            design.nets[p].scope for p in g.parts if p in design.nets)
        flat.__dict__["_part"] = base
        problems, chosen, is_joined, ends, belt_ends, carrier_ends = _pose_ends(
            design, layout, cat, flat, lay, gs, g, base_graph, cellsets, anchors, taken_by_edges,
            stand, options)
        _pose_lanes(design, layout, cat, flat, out, options, g0, base, g, ends, belt_ends,
                    carrier_ends, problems, chosen, is_joined, seeds, patch, out_stale, base_graph,
                    rows, boost, part_pairs)
        posed.append((base, g, ends))
    # F1, J1: a net that starts on a belt whose other lane carries what goes no further holds
    # its own lane there, and its route stops the other (``lanes.lane_stops``)
    stops = dict(lane_stops(design, posed, base_graph, cat, flat))
    stops.update(connector_stops(design, posed, flat))
    flat.start_lane = {nk: ln for nk, ln in stops.items()
                       if nk[0] in flat.nets and nk[0] not in flat.lane_of}
    # F1, H1: a net whose belt ends name different lanes asks each end's own lane there
    flat.end_lane = end_lanes(posed, flat)
    # F1, H1: a net held to one lane that ends at a belt another net brings on the other lane
    flat.shared_ends = shared_ends(posed, flat) | {(n, k) for n, k in shared
                                                   if n in flat.nets and n not in flat.lane_of
                                                   and flat.nets[n].lane in ("L", "R")}
    # a lane pair one of whose nets could not be posed is no pair: its other net fails with it
    # (the pair job places the two lanes together, F1)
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
    # a lane group's patch that the ends did not make a pair is placed whole (F1, S2)
    for k in [k for k in patch if "|" in k and k not in flat.pairs]:
        patch.pop(k)
        out_stale.pop(k, None)
    out.asks = _ask_table(flat, rows, out.groups)

    # the ground ---------------------------------------------------------------------------------
    _pose_ground(design, options, node, cat, lay, flat, stand, out)

    # settings -----------------------------------------------------------------------------------
    _pose_settings(options, cat, out)
    return out
