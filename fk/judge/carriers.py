"""The directed carrier graph of a layout: which piece feeds which (N2, J1).

Nodes are the layout's entities (belts, underground ends, splitter halves, inserters, pipes,
pumps, and the machines and chests they serve); an edge is "items can move from here to there"
by the game's rules of facing, underground pairing, inserter pick-up and drop, and fluid box
connection. An inserter is a route piece like a belt (N2).

Everything is whole cells (G1): a node's ``tiles`` are the cells its entity occupies
(``layout.cells``), its ``cell`` the origin cell and ``dir`` its direction (0 N, 4 E, 8 S,
12 W). Nothing here converts to game positions (G7).

**Edges** (``Graph.succ`` / ``Graph.pred``, each ``(key, via)``):

- ``belt``: a belt, an underground output or a splitter half moves items onto the cell ahead.
  A transport belt there takes them unless it faces back (head-on), an underground entrance
  only from behind, a splitter only from behind.
- ``curve`` / ``sideload``: the same into the side of a belt; a curve when it is that belt's only
  input (nothing from behind), else a side-load. ``ug_sideload``: into the side of an
  underground (either end).
- ``ug``: an underground entrance to the exit the game pairs it with: each end looks along its
  tunnel side up to the prototype's ``max_distance``; the first underground of the same name on
  that axis decides.
- ``pickup`` / ``drop``: an inserter faces the side it picks from and reaches ``arms.REACH``
  cells (a long-handed one two); it picks from a belt, an underground, a splitter or a machine
  and drops onto the same. ``mine``: a drill (or anything with a drop vector) drops onto its
  front cell.

**Fluids** are a second graph over fluid boxes (``Graph.fluid``): one node per live box
``(key, box)``, joined as the game joins them (two normal connections facing each other across a
cell edge; a pipe-to-ground pairs underground within its distance).

A **carrier** is an entity of a carrying type or one that names a ``net`` attribute. Its
``net`` attribute names the nets it carries, with the sharing convention of H1: ``a`` (both
lanes), ``a|b`` (a on the left lane, b on the right) and ``a+b`` (both on one lane, together).
A machine is an endpoint: reached, never passed through.
"""
from __future__ import annotations

import functools
import json
import re
from collections import deque
from dataclasses import dataclass, field

from ..facts import arms as armsmod

__all__ = ["Node", "Graph", "graph", "pipe_runs", "long_pipes", "PipeRun", "net_names",
           "net_lanes", "lane_nets", "pair_net", "HOLDER_TYPES", "PIPE_EXTENT"]

_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
_BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})
_FLUID = frozenset({"pipe", "pipe-to-ground", "pump"})
_CARRIER_TYPES = frozenset({"transport-belt", "underground-belt", "splitter", "inserter", "pipe",
                            "pipe-to-ground", "pump", "loader", "loader-1x1", "linked-belt"})
_GIVES_FLUID = frozenset({"output", "input-output"})
_TAKES_FLUID = frozenset({"input", "input-output"})
_FLUID_DRILLS = frozenset({"pumpjack"})
_UG_REACH = 5                      # a tier the catalog gives no max_distance
#: Entity types an inserter drops into or picks from: the machine endpoints.
HOLDER_TYPES = frozenset({"assembling-machine", "furnace", "mining-drill", "lab", "container",
                          "logistic-container", "boiler", "reactor", "ammo-turret", "roboport",
                          "rocket-silo", "asteroid-collector", "fusion-reactor",
                          "cargo-landing-pad", "space-platform-hub", "cargo-bay",
                          "agricultural-tower", "infinity-container"})
#: A fluid segment wider or taller than this, by the tiles of what stands in it, moves nothing
#: ("pipeline_overextended"; the game's ``default_pipeline_extent``, which no vanilla box overrides;
#: measured in 2.1.28: 320 runs, 321 does not, each way on its own; a pump ends the segment)
# NOTE: this is a game fact and belongs in fk.facts (F2, Q9); no data file carries it yet.
PIPE_EXTENT = 320
_RUN_KINDS = frozenset({"pipe", "pipe-to-ground", "storage-tank"})


# -- the net= convention (H1) --------------------------------------------------------------------
@functools.lru_cache(maxsize=1 << 14)
def _names(text):
    out = []
    for part in re.split(r"[|+]", text):
        if part and part not in out:
            out.append(part)
    return tuple(out)


def net_names(text) -> tuple:
    """Every net a ``net`` attribute names, in order and once each: ``iron|copper`` ->
    ``(iron, copper)``; ``a+b`` -> ``(a, b)``."""
    return _names(text or "")


def net_lanes(text):
    """``{"L": (nets), "R": (nets)}`` of a ``net`` written with lanes (``a|b``, ``a|``, ``a+c|b``),
    ``None`` for one written without (``a``: both lanes; ``a+b``: both nets on one lane)."""
    if not text or "|" not in text:
        return None
    left, right = text.split("|", 1)
    return {"L": tuple(p for p in left.split("+") if p), "R": tuple(p for p in right.split("+") if p)}


def pair_net(left, right) -> str:
    """The ``net`` of a belt with ``left`` on its left lane and ``right`` on its right."""
    return f"{left}|{right}"


def lane_nets(text, lane):
    """The nets a ``net`` attribute puts on lane ``lane`` ("L" or "R"), as a tuple; ``None``
    where the attribute names none at all (a piece nobody labelled: any net may pass)."""
    if not text:
        return None
    lanes = net_lanes(text)
    if lanes is None:
        return net_names(text)
    return lanes.get(lane, ())


# -- the graph -----------------------------------------------------------------------------------
@dataclass
class Node:
    key: str
    name: str
    kind: str                      # the prototype's entity type
    net: str | None                # its net attribute as written
    cell: tuple                    # origin cell
    dir: int                       # 0..15, N = 0; no direction counts as north
    tiles: tuple                   # the cells it occupies, sorted
    ug: str | None = None          # "in" | "out" for an underground end
    recipe: str | None = None
    prio: tuple | None = None      # a splitter's (input, output) priority: "left", "right" or None
    resource: str | None = None
    arms: dict | None = None       # an inserter's own vectors: {"pick": "dx,dy", "drop": ...}
    filt: frozenset = frozenset()  # an inserter's item filter
    own: str = ""                  # the entity's own attribute (player | "")
    sfilt: str | None = None       # a splitter's ``filter``: the one item it sorts (F1)

    @property
    def carrier(self) -> bool:
        return self.kind in _CARRIER_TYPES or self.net is not None

    @property
    def nets(self) -> tuple:
        """The nets it carries: ``ore|fuel`` -> (ore, fuel)."""
        return net_names(self.net)

    @property
    def owner(self) -> str:
        return self.key.rsplit("/", 1)[0] if "/" in self.key else ""


@dataclass
class Graph:
    nodes: dict = field(default_factory=dict)       # key -> Node, in key order
    at: dict = field(default_factory=dict)          # cell -> key
    succ: dict = field(default_factory=dict)        # key -> [(key, via)]
    pred: dict = field(default_factory=dict)        # key -> [(key, via)]
    pairs: dict = field(default_factory=dict)       # underground end -> its partner, both ways
    problems: list = field(default_factory=list)    # entities the graph could not place
    boxes: dict = field(default_factory=dict)       # (key, box) -> catalog.FluidBox
    fluid: dict = field(default_factory=dict)       # (key, box) -> [((key, box), via)]
    joins: list = field(default_factory=list)       # [((key, box), (key, box), via)]
    fluid_pairs: dict = field(default_factory=dict)  # pipe-to-ground -> its partner, both ways
    facing: list = field(default_factory=list)      # [(a, b)] ends the game turns round
    order: list = field(default_factory=list)       # [(a, b)] the same with ends between them
    layout: object = None

    @property
    def unpaired(self):
        return [k for k, n in self.nodes.items() if n.kind == "underground-belt"
                and k not in self.pairs]

    def edges(self):
        """Every edge as (from, to, via), in key order."""
        for a in self.nodes:
            for b, via in self.succ.get(a, ()):
                yield a, b, via

    def reach(self, starts, ok=None):
        """Every node reached from ``starts`` along the edges, passing only through carriers for
        which ``ok(node)`` holds (default: every carrier); a machine is reached, never passed
        through."""
        seen = set(starts)
        todo = deque(sorted(seen))
        while todo:
            for k, _via in self.succ.get(todo.popleft(), ()):
                if k in seen:
                    continue
                n = self.nodes[k]
                if n.carrier and ok is not None and not ok(n):
                    continue
                seen.add(k)
                if n.carrier:
                    todo.append(k)
        return seen

    def fluid_reach(self, starts, ok=None, stops=()):
        """Every fluid box reached from ``starts`` along the fluid moves, passing through
        carriers (and, with ``ok(nid)`` true, machine boxes); any other box is reached, never
        passed through. No move is made from a key to another where ``stops`` has the two."""
        seen = set(starts)
        todo = deque(sorted(seen))
        while todo:
            at = todo.popleft()
            for nid, _via in self.fluid.get(at, ()):
                if nid in seen or (at[0], nid[0]) in stops:
                    continue
                n = self.nodes[nid[0]]
                if n.carrier:
                    if ok is not None and not ok(nid):
                        continue
                    seen.add(nid)
                    todo.append(nid)
                else:
                    seen.add(nid)
                    if ok is not None and ok(nid):
                        todo.append(nid)
        return seen

    def inserter_tiles(self, key):
        """(pickup cell, drop cell) of an inserter, or None when it faces no cardinal."""
        n = self.nodes[key]
        return armsmod.tiles(n.name, n.dir, n.arms, n.cell)


def graph(layout, catalog) -> Graph:
    """The carrier graph of a layout."""
    g = Graph(layout=layout)
    for key in sorted(layout.entities):
        _add_node(g, layout, layout.entities[key], catalog)
    _belt_edges(g)
    _pair_undergrounds(g, catalog)
    _fluid_joins(g, catalog)
    for key, n in g.nodes.items():
        if n.kind == "inserter":
            hand = g.inserter_tiles(key)
            if hand is None:
                continue
            src, dst = g.at.get(hand[0]), g.at.get(hand[1])
            if src is not None and _gives(g.nodes[src]):
                _edge(g, src, key, "pickup")
            if dst is not None and _takes(g.nodes[dst]):
                _edge(g, key, dst, "drop")
        elif n.name not in _FLUID_DRILLS and n.dir in _STEP and hasattr(catalog, "drop_cell"):
            cell = _drop_cell(catalog, n)
            if cell is not None:
                dst = g.at.get(cell)
                if dst is not None and dst != key and _takes(g.nodes[dst]):
                    _edge(g, key, dst, "mine")
    order = {k: i for i, k in enumerate(g.nodes)}
    for adj in (g.succ, g.pred):
        for k in adj:
            adj[k].sort(key=lambda kv: order[kv[0]])
    return g


def _drop_cell(catalog, n):
    try:
        got = catalog.drop_cell(n.name, n.cell, n.dir)
    except (KeyError, ValueError):
        return None
    return None if got is None else (int(got[0]), int(got[1]))


def _add_node(g, layout, e, cat):
    try:
        kind = cat.kind(e.name)
    except KeyError:
        g.problems.append(f"{e.key}: unknown prototype {e.name}")
        return
    d = int(layout.dir(e) or 0) % 16
    try:
        tiles = tuple(sorted(layout.cells(cat, e)))
    except ValueError as exc:
        g.problems.append(f"{e.key}: {exc}")
        return
    cell = tuple(layout.xy(e))
    ug = None
    if kind == "underground-belt":
        ug = e.attr("ug")
        if ug not in ("in", "out"):
            g.problems.append(f"{e.key}: an underground with no ug=in|out")
            ug = None
    filt = frozenset()
    if kind == "inserter" and e.attr("filter"):
        filt = frozenset(x.strip() for x in str(e.attr("filter")).replace(",", "|").split("|")
                         if x.strip())
    g.nodes[e.key] = Node(
        e.key, e.name, kind, e.attr("net"), cell, d, tiles, ug, e.attr("recipe"),
        _priority(e) if kind == "splitter" else None,
        e.attr("resource") if kind == "mining-drill" else None,
        {k: e.attr(k) for k in ("pick", "drop") if e.attr(k)} if kind == "inserter" else None,
        filt, e.attr("own") or "",
        splitter_filter(e.attr("filter")) if kind == "splitter" else None)
    for t in tiles:
        if t in g.at:
            g.problems.append(f"{e.key}: cell {t[0]},{t[1]} is already {g.at[t]}")
        else:
            g.at[t] = e.key


def _priority(e):
    """A splitter's (input, output) priority from its attributes ``input_priority`` and
    ``output_priority``, named as the game's blueprint names the fields (L1): "left", "right"
    or None each; None for a splitter without any."""
    got = tuple(e.attr(k) if e.attr(k) in ("left", "right") else None
                for k in ("input_priority", "output_priority"))
    return got if any(got) else None

# TEST: L1 F1 a splitter written output_priority=left is ranked by the judge


def splitter_filter(value):
    """The item a splitter's ``filter`` attribute names, or None. The attribute is the game's
    blueprint field (L1): its JSON object (``{"name":"iron-plate"}``, a quality other than
    normal written ``iron-plate@rare``), or the item's name as plain text."""
    if not value:
        return None
    text = str(value).strip()
    if text.startswith("{"):
        try:
            obj = json.loads(text)
        except ValueError:
            return None
        name = obj.get("name") if isinstance(obj, dict) else None
        if not name:
            return None
        q = obj.get("quality")
        return f"{name}@{q}" if q and q != "normal" else str(name)
    return text or None


def _edge(g, a, b, via):
    if a == b or any(k == b for k, _v in g.succ.get(a, ())):
        return
    g.succ.setdefault(a, []).append((b, via))
    g.pred.setdefault(b, []).append((a, via))


def _entry(m, d):
    """How items moving in direction ``d`` enter ``m``: "straight", "side" or None."""
    if m.kind not in _BELTS or m.dir not in _STEP or (m.kind == "underground-belt" and not m.ug):
        return None
    if m.dir == d:                                   # from behind; an output's back is its hood
        return None if m.ug == "out" else "straight"
    if m.dir == (d + 8) % 16 or m.kind == "splitter":    # head-on; a splitter has no side entry
        return None
    return "side"


def _belt_edges(g):
    raw = []
    for key, n in g.nodes.items():
        step = _STEP.get(n.dir)
        if n.kind not in _BELTS or step is None or (n.kind == "underground-belt" and n.ug != "out"):
            continue
        for tx, ty in n.tiles:
            dst = g.at.get((tx + step[0], ty + step[1]))
            if dst is not None and dst != key:
                rel = _entry(g.nodes[dst], n.dir)
                if rel:
                    raw.append((key, dst, rel))
    behind = {b for _a, b, rel in raw if rel == "straight"}
    sides = {}
    for _a, b, rel in raw:
        if rel == "side":
            sides[b] = sides.get(b, 0) + 1
    for a, b, rel in raw:
        if rel == "straight":
            via = "belt"
        elif g.nodes[b].kind == "underground-belt":
            via = "ug_sideload"
        elif b not in behind and sides[b] == 1:
            via = "curve"
        else:
            via = "sideload"
        _edge(g, a, b, via)


def tunnel_side(n):
    """The heading of an underground end's tunnel: ahead of an entrance, behind an exit."""
    if n.ug == "in":
        return n.dir
    if n.ug == "out":
        return (n.dir + 8) % 16
    return None


def _pair_undergrounds(g, cat):
    """The game's pairing (measured in the game): each end looks along its tunnel side up to its
    reach; the first underground of the same name on that axis decides: one whose tunnel faces
    back links with it, any other stops it. Two entrances (or two exits) that face each other are
    a pair the game makes by turning one round: no pair and no edge, ``g.facing`` (``g.order``
    when other ends stand between them)."""
    ends = {k: n for k, n in g.nodes.items() if n.kind == "underground-belt" and n.dir in _STEP}
    seen = set()
    for key, n in ends.items():
        t = tunnel_side(n)
        if t is None:
            continue
        step = _STEP[t]
        reach = int(cat.entity(n.name).get("max_distance") or _UG_REACH)
        tx, ty = n.cell
        first = True
        for k in range(1, reach + 1):
            other = g.at.get((tx + k * step[0], ty + k * step[1]))
            m = ends.get(other)
            if m is None or m.name != n.name or m.dir % 8 != n.dir % 8:
                continue
            facing = tunnel_side(m) == (t + 8) % 16
            pair = (key, other) if key <= other else (other, key)
            if facing and m.ug == n.ug:
                if pair not in seen:
                    seen.add(pair)
                    (g.facing if first else g.order).append(pair)
            elif facing and first and n.ug == "in":
                g.pairs[key], g.pairs[other] = other, key
                _edge(g, key, other, "ug")
            first = False


def _fluid_joins(g, cat):
    """Every live fluid box, and the joins between them as the game makes them."""
    normal, under = {}, {}
    for key, n in g.nodes.items():
        if not cat.has_fluid_boxes(n.name):
            continue
        for b in cat.fluid_boxes(n.name, cell=n.cell, d=n.dir, recipe=n.recipe,
                                 resource=n.resource):
            nid = (key, b.box)
            g.boxes[nid] = b
            for c in b.conns:
                table = normal if c.type == "normal" else under
                table.setdefault((c.tile, c.dir), []).append((nid, c))
    done = set()
    for (_tile, d), rows in sorted(normal.items()):
        for nid, c in rows:
            for mid, mc in normal.get((c.target, (d + 8) % 16), ()):
                if mid[0] != nid[0] and set(c.categories) & set(mc.categories):
                    _fluid_join(g, (nid, c.flow), (mid, mc.flow), "pipe", done)
    ends = {}
    for (tile, d), rows in under.items():
        for nid, c in rows:
            ends.setdefault(tile, []).append((d, nid, c))
    for (tile, d), rows in sorted(under.items()):
        step = _STEP.get(d)
        for nid, c in rows:
            for k in range(1, int(c.reach or 0) + 1) if step else ():
                t = (tile[0] + k * step[0], tile[1] + k * step[1])
                hits = [h for h in ends.get(t, ()) if h[0] % 8 == d % 8]
                if not hits:
                    continue                         # passed under it
                md, mid, mc = hits[0]
                if md == (d + 8) % 16 and set(c.categories) & set(mc.categories):
                    g.fluid_pairs[nid[0]], g.fluid_pairs[mid[0]] = mid[0], nid[0]
                    _fluid_join(g, (nid, c.flow), (mid, mc.flow), "pipe_ug", done)
                break
    # Q9 N5: a pump moves its fluid from its input box to its output box, one way: the move
    # through it (its rated flow is the cap the judge applies to a net through it)
    for key, n in g.nodes.items():
        if n.kind != "pump":
            continue
        mine = [nid for nid in g.boxes if nid[0] == key]
        ins = [nid for nid in mine if g.boxes[nid].production == "input"]
        outs = [nid for nid in mine if g.boxes[nid].production == "output"]
        for a in ins:
            for b in outs:
                g.fluid.setdefault(a, []).append((b, "pump"))
    order = {k: i for i, k in enumerate(g.nodes)}
    for k in g.fluid:
        g.fluid[k].sort(key=lambda kv: (order[kv[0][0]], kv[0][1]))


def _fluid_join(g, a, b, via, done):
    (na, fa), (nb, fb) = sorted((a, b), key=lambda x: (x[0][0], x[0][1]))
    if (na, nb, via) in done:
        return
    done.add((na, nb, via))
    g.joins.append((na, nb, via))
    if fa in _GIVES_FLUID and fb in _TAKES_FLUID:
        g.fluid.setdefault(na, []).append((nb, via))
    if fb in _GIVES_FLUID and fa in _TAKES_FLUID:
        g.fluid.setdefault(nb, []).append((na, via))


def _gives(m):
    """An inserter can pick from ``m``."""
    if m.kind in _BELTS:
        return m.kind != "underground-belt" or m.ug is not None
    return m.kind in HOLDER_TYPES and m.kind != "mining-drill"


def _takes(m):
    """An inserter or a drill can drop into ``m``."""
    return m.kind in _BELTS or m.kind in HOLDER_TYPES


def endpoint_box(boxes, item, side):
    """The FluidBox of a machine that is its endpoint for fluid ``item`` on ``side`` ("out": it
    drives the net, "in": it consumes): the box holding that fluid, else the first box with no
    fixed fluid that can give (or take) it. None if none."""
    for b in boxes:
        if item is not None and b.fluid == item:
            return b
    fits = {"out": _GIVES_FLUID | {"none"}, "in": _TAKES_FLUID | {"none"}}[side]
    return next((b for b in boxes if b.fluid is None and b.production in fits), None)


# -- pipe runs ------------------------------------------------------------------------------------
@dataclass(frozen=True)
class PipeRun:
    """One connected run of pipe: its keys, its box (x0, y0, x1, y1, cells, inclusive), the
    nets its pipes name and its fluid boxes ``(key, box)``."""
    keys: tuple
    box: tuple
    nets: tuple
    boxes: tuple = ()

    @property
    def width(self):
        return self.box[2] - self.box[0] + 1

    @property
    def height(self):
        return self.box[3] - self.box[1] + 1


def pipe_runs(graph_) -> tuple:
    """The connected runs of pipe, the game's fluid segments: pipes, pipes-to-ground and tanks
    joined to each other, and the machines that pass a fluid through (a box with two or more
    connections: a boiler's water, a steam engine's steam). A pump ends a run; so does any other
    machine, whose box is no part of it."""
    through = {nid for nid, box in graph_.boxes.items()
               if len(box.conns) > 1 and graph_.nodes[nid[0]].kind not in _RUN_KINDS
               and graph_.nodes[nid[0]].kind != "pump"}

    def member(nid):
        """What a box is in a run: its entity (a pipe, a tank), itself (a passing machine's
        box), or None."""
        if graph_.nodes[nid[0]].kind in _RUN_KINDS:
            return (nid[0], None)
        return nid if nid in through else None
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for k, n in graph_.nodes.items():
        if n.kind in _RUN_KINDS:
            find((k, None))
    for nid in sorted(through):
        find(nid)
    for a, b, _via in graph_.joins:
        ma, mb = member(a), member(b)
        if ma is not None and mb is not None:
            parent[find(ma)] = find(mb)
    for a, b in graph_.fluid_pairs.items():
        if (a, None) in parent and (b, None) in parent:
            parent[find((a, None))] = find((b, None))
    groups = {}
    for m in list(parent):
        groups.setdefault(find(m), set()).add(m)
    wet = {}
    for nid in graph_.boxes:
        m = member(nid)
        if m is not None:
            wet.setdefault(find(m), []).append(nid)
    out = []
    for root, members in groups.items():
        keys = {m[0] for m in members}
        tiles = [t for k in keys for t in graph_.nodes[k].tiles]
        xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
        nets = tuple(sorted({n for k in keys for n in graph_.nodes[k].nets}))
        boxes = tuple(sorted(wet.get(root, ())))
        out.append(PipeRun(tuple(sorted(keys)), (min(xs), min(ys), max(xs), max(ys)), nets, boxes))
    return tuple(sorted(out, key=lambda r: r.keys))


def long_pipes(graph_, catalog=None) -> tuple:
    """The fluid runs too long to join without a pump (N5): each pipe run wider or taller than
    ``PIPE_EXTENT`` cells. Reported as design-bound, "needs a pump"."""
    # TEST: N5 a run past the game's limit is reported design-bound with the words "needs a pump"
    return tuple(r for r in pipe_runs(graph_) if max(r.width, r.height) > PIPE_EXTENT)
