"""fkcore.lanes: the lane graph of a layout (CORE-V2.md), by the lane physics measured in the game.

A **connector** is one lane of one belt, underground or splitter, ``(key, "L")`` / ``(key, "R")``
(L and R looking along the flow: the game's transport lines 1 and 2), or one inserter,
``(key, "")``. A machine (anything an inserter reaches, a drill) is an endpoint node ``(key, "")``.
An edge is one way items move from one node into another, built over ``fkcore.connect``'s
carrier graph (V1's geometry: tiles, underground pairing, inserter reach) with the rules of
docs/LAB-LANES-20261020.md (2.0.77). The rules themselves live in ``fkcore.lanephys`` (one table
the router reads too, PLAN-LANES); this module finds where they apply:

- ``straight``: a belt, an underground exit or a splitter onto the next belt, underground
  entrance or splitter from behind; a ``turn`` (V1's ``curve``: fed from one side, nothing
  behind) keeps the lanes too; ``tunnel``: an underground entrance to its exit, lane by lane.
- ``side``: a belt into the side of a belt is a 2-to-1 merge: both of its lanes go onto the
  target's near lane. The lane that enters the target further upstream is served first.
- ``ug_side``: a belt into the side of an underground (either end): only its lane on the open
  side goes through (an entrance is open upstream, an exit downstream), onto the near lane; the
  lane on the closed side is blocked, so it has no edge (``LaneGraph.closed`` lists it, for the
  routed rates' ``WRONG-LANE`` line).
- ``pickup``: an inserter picks from both lanes of a belt tile, or from a machine.
- ``drop``: an inserter across a belt fills the far lane; along it (in line), always the right
  lane; onto a turning belt, the inside lane from either of its outer sides (a left turn's left
  lane) and the outside lane from its inner sides, over the belts that meet there (long-handed;
  2.1.25, all measured on 2.0.77). Onto a splitter half and both underground ends alike: an exit takes drops from
  every side, though V1's connect gives it no drop edge (v4 B-120), so this module adds them.
- ``mine``: a drill drops onto the near lane of a belt across; in line, heading away from it or
  towards it, onto the right lane (measured: 2.0.77, ``tools/laptop_server.py drops``: 11, 13, 12
  and 3 ores, every one on that lane). A recycler drops by the same rule (not measured).
- a splitter's **priorities** (its game settings, ``config``; Rory's bus staircases): with an
  input priority, the edges into its preferred half rank before the other half's (it takes
  what comes there first); with an output priority, the edges out of its preferred half are
  ``first`` (what it passes on goes there first, the rest to the other half). Lane by lane, as
  every splitter edge.

Capacities, in items/s: a belt or underground lane carries ``belt_speed x 60 x 4`` (yellow 7.5); a
splitter's lane node stands for both halves (twice that); an inserter moves one hand per swing,
a swing taking ``2 x floor(0.5 / rotation speed)`` ticks (measured: the fast inserter makes 2.5 a
hand, not the 2.4 of the rule of thumb), less when it drops onto a belt at hand 3 and up. The
inserter's prototype values are the catalog's (``rotation_speed``, ``bulk``, ``stack_size_bonus``:
the stack inserter's own +4 hand; read from the game, 2.0.77, ``docs/LAB-LANES-20261020.md``), so
a modded or new inserter in the catalog is rated like the others; ``ROTATION`` is what the catalog
says for the six of 2.0, for a catalog without them. A machine has no capacity of its own. Pure,
stdlib only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from fk.facts import arms as armsmod
from . import connect as connectmod
from . import centres as fkpmod
from fk.physics import lanephys as phys

__all__ = ["Node", "Edge", "LaneGraph", "build", "lane_rate", "inserter_rate", "ROTATION",
           "contents", "filters_of", "HOLDERS", "INF", "reach"]

INF = float("inf")
_BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})
_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}

#: Turns per tick, read from the game (2.0.77, tools/lab_lanes.py protos), as the catalog has them
#: (``rotation_speed``): for a catalog without them.
ROTATION = {"burner-inserter": 0.013, "inserter": 0.014, "long-handed-inserter": 0.02,
            "fast-inserter": 0.04, "bulk-inserter": 0.04, "stack-inserter": 0.04}
#: A hand's own bonus over the force's (the stack inserter's +4: ``stack_size_bonus``).
_OWN_HAND = {"stack-inserter": 4}
_BULK = frozenset({"bulk-inserter", "stack-inserter"})
#: Dropping onto a moving belt: a hand of n puts its first two items down at once and waits for
#: the belt to carry each one after them a quarter tile on, so a swing takes (n - 2) item
#: spacings longer (measured in the oracle for every inserter, hand 1 to 16 and belt tier:
#: ``tools/measure_onto_belt.py``; a fast hand of 4 moves 10/s chest to chest and 6.0/s onto a
#: yellow belt, 8.6/s onto a turbo one).
_ITEM_TILES = 0.25
#: The belt assumed where a caller says only that the drop is onto a belt: the slowest.
_SLOWEST_BELT = "transport-belt"
_SLOWEST_SPEED = 0.03125


def _belt_speed(cat, onto_belt):
    """Tiles a tick of the belt an inserter drops onto: ``onto_belt`` names it, or is True for
    the slowest belt."""
    name = onto_belt if isinstance(onto_belt, str) else _SLOWEST_BELT
    if cat is not None and cat.has_entity(name) and cat.entity(name).get("belt_speed"):
        return float(cat.entity(name)["belt_speed"])
    return _SLOWEST_SPEED
#: Entity types an inserter or a drill reaches: the machines (connect's endpoints, and drills).
HOLDERS = connectmod.HOLDER_TYPES | {"mining-drill", "infinity-container"}
#: Holders connect leaves out that an inserter still picks from (53-lanetrace: the lab's
#: ``Chest<infinity>`` stand-in source, whose items the lane trace starts from).
_PICK_TOO = frozenset({"infinity-container"})


def lane_rate(cat, name):
    """Items/s one lane of a belt, underground or splitter of ``name`` carries."""
    return float(cat.entity(name)["belt_speed"]) * 60 * 4


def _proto(cat, name):
    """(rotation speed, bulk, own hand bonus) of an inserter: the catalog's, else ROTATION's."""
    row = {}
    if cat is not None and cat.has_entity(name):
        row = cat.entity(name)
    rot = row.get("rotation_speed", ROTATION.get(name))
    bulk = row.get("bulk", name in _BULK)
    return rot, bool(bulk), int(row.get("stack_size_bonus", _OWN_HAND.get(name, 0)) or 0)


def inserter_rate(name, hand=1, bulk_hand=1, onto_belt=False, cat=None, turn=0.5):
    """Items/s an inserter moves: one hand per swing. ``onto_belt``: the drop is onto a moving
    belt, of this name (True: the slowest belt). ``hand`` is the non-bulk hand size (1 + the
    force's inserter bonus), ``bulk_hand`` the bulk one (1 + the bulk bonus); a stack inserter
    adds its own 4. ``turn``: the share of a full turn from pickup to drop (3.0, Bob's vectors,
    ``fkcore.arms.turn``): a corner's 0.25 swings in about half the ticks (measured on a Sea Block
    laptop server: a plain inserter 1.198/s straight, 2.5/s round a corner). The prototype from
    ``cat`` (the catalog), else ``ROTATION``. None for an inserter whose rotation speed is
    unknown."""
    rot, bulk, own = _proto(cat, name)
    if rot is None:
        return None
    n = (bulk_hand if bulk else hand) + own
    swing = max(2, 2 * math.floor(turn / rot + 1e-9))   # ticks per pick-and-drop
    if onto_belt:
        swing += max(0, n - 2) * _ITEM_TILES / _belt_speed(cat, onto_belt)
    return 60.0 / swing * n


@dataclass
class Node:
    id: tuple                      # (key, lane): lane "L" | "R" for a belt carrier, "" otherwise
    kind: str                      # lane | splitter | inserter | machine | hold
    key: str
    lane: str
    cap: float                     # items/s (INF for a machine)
    name: str = ""
    tier: str = ""                 # the carrier's prototype (a belt's tier)


@dataclass
class Edge:
    src: tuple
    dst: tuple
    via: str                       # straight turn tunnel side ug_side pickup drop mine
    rank: int = 0                  # priority at dst: lower is served first
    cap: float = INF               # items/s the edge carries: one half of a splitter's lane
    first: bool = False            # a splitter's preferred output: served before its other one


@dataclass
class LaneGraph:
    nodes: dict = field(default_factory=dict)     # id -> Node
    out: dict = field(default_factory=dict)       # id -> [Edge]
    inn: dict = field(default_factory=dict)       # id -> [Edge]
    graph: object = None                          # the connect.Graph under it
    problems: list = field(default_factory=list)
    closed: list = field(default_factory=list)    # [(lane node, underground key)]: the lane of a
                                                  # belt that side-loads an underground from its
                                                  # closed side (blocked: no edge)

    def edges(self):
        for v in self.nodes:
            yield from self.out.get(v, ())

    def add(self, src, dst, via, rank=0, first=False):
        if src not in self.nodes or dst not in self.nodes or src == dst:
            return
        for e in self.out.get(src, ()):
            if e.dst == dst:
                return
        e = Edge(src, dst, via, rank, first=first)
        # a splitter's lane node stands for both halves; what goes in or out of one half is one
        # lane of its tier (a yellow splitter passes 7.5/s a lane per side, whatever feeds it)
        for end in (src, dst):
            n = self.nodes[end]
            other = self.nodes[dst if end == src else src]
            if n.kind == "splitter" and other.kind != "inserter" or \
                    n.kind == "splitter" and via == "drop":
                e.cap = min(e.cap, n.cap / 2)
        self.out.setdefault(src, []).append(e)
        self.inn.setdefault(dst, []).append(e)


# the rules' helpers, from the table (PLAN-LANES phase 1)
_left, _right, _near, _drop_lane = phys.left, phys.right, phys.near, phys.drop_lane


def _halves(n):
    """{"left": tile, "right": tile} of a splitter node, looking along its flow."""
    lx, ly = _STEP[_left(n.dir)]
    return {"left": (math.floor(n.x + 0.5 * lx), math.floor(n.y + 0.5 * ly)),
            "right": (math.floor(n.x - 0.5 * lx), math.floor(n.y - 0.5 * ly))}


def _half(g, s, other, out):
    """The half of splitter node ``s`` ("left" or "right") that an edge to (``out``) or from
    node ``other`` uses; None where both do (two splitters side by side)."""
    ns, no = g.nodes[s], g.nodes[other]
    if out:
        sx, sy = _STEP[ns.dir]
        hit = [h for h, t in _halves(ns).items() if (t[0] + sx, t[1] + sy) in no.tiles]
    else:
        step = _STEP.get(no.dir)
        if step is None:
            return None
        land = {(t[0] + step[0], t[1] + step[1]) for t in no.tiles}
        hit = [h for h, t in _halves(ns).items() if t in land]
    return hit[0] if len(hit) == 1 else None


def _priorities(g, a, b):
    """(rank at b, first out of a) of a belt edge a -> b, by the splitters' priorities."""
    rank, first = 0, False
    nb, na = g.nodes[b], g.nodes[a]
    if nb.kind == "splitter" and nb.prio and nb.prio[0]:
        half = _half(g, b, a, False)
        rank = 1 if half is not None and half != nb.prio[0] else 0
    if na.kind == "splitter" and na.prio and na.prio[1]:
        first = _half(g, a, b, True) == na.prio[1]
    return rank, first


def drops_onto(g, key, cat):
    """The belt inserter ``key`` of a ``connect.Graph`` drops onto (the slowest, of several), or
    False."""
    names = [g.nodes[b].name for b, via in g.succ.get(key, ())
             if via == "drop" and g.nodes[b].kind in _BELTS]
    if not names:
        return False
    return min(names, key=lambda n: _belt_speed(cat, n))


def build(ents, cat, hand=1, bulk_hand=1) -> LaneGraph:
    """The lane graph of a Layout, a Surface, a list of entities or a ``connect.Graph``."""
    g = ents if isinstance(ents, connectmod.Graph) else connectmod.graph(ents, cat)
    lg = LaneGraph(graph=g, problems=list(g.problems))
    belts = {}
    for key, n in g.nodes.items():
        if n.kind in _BELTS:
            if not cat.entity(n.name).get("belt_speed"):
                lg.problems.append(f"{key}: {n.name} has no belt speed")
                continue
            rate = lane_rate(cat, n.name)
            kind = "splitter" if n.kind == "splitter" else "lane"
            for lane in ("L", "R"):
                lg.nodes[(key, lane)] = Node((key, lane), kind, key, lane,
                                             rate * (2 if kind == "splitter" else 1), n.name, n.name)
            belts[key] = n
        elif n.kind == "inserter":
            onto = drops_onto(g, key, cat)
            rate = inserter_rate(n.name, hand, bulk_hand, onto_belt=onto, cat=cat,
                                 turn=_turn_of(n))
            if rate is None:
                lg.problems.append(f"{key}: {n.name} has no known rotation speed")
                rate = INF
            lg.nodes[(key, "")] = Node((key, ""), "inserter", key, "", rate, n.name)
        elif n.kind in HOLDERS:
            # 4.1: a route's own chest (a hold tile between two carry inserters, ``~net/c0``) is
            # a carrier, not an end: what is dropped into it is there to pick
            hold = key.startswith("~") and n.kind in PASS_THROUGH
            lg.nodes[(key, "")] = Node((key, ""), "hold" if hold else "machine", key, "", INF,
                                       n.name)
    drops = set()
    for a, b, via in g.edges():
        na, nb = g.nodes[a], g.nodes[b]
        if via in ("belt", "curve"):
            if a in belts and b in belts:
                rank, first = _priorities(g, a, b)
                kind = "straight" if via == "belt" else "turn"
                for la, lb, _r in phys.moves(kind)[0]:
                    lg.add((a, la), (b, lb), kind, rank, first)
        elif via == "ug":
            for la, lb, rank in phys.moves("tunnel")[0]:
                lg.add((a, la), (b, lb), "tunnel", rank)
        elif via in ("sideload", "ug_sideload"):
            kind = "side" if via == "sideload" else "ug_side"
            edges, blocked = phys.moves(kind, na.dir, nb.dir, nb.ug)
            for la, lb, rank in edges:
                lg.add((a, la), (b, lb), kind, rank)
            if edges and blocked is not None and (a, blocked) in lg.nodes:
                lg.closed.append(((a, blocked), b))
        elif via == "pickup":
            if a in belts:
                for lane in ("L", "R"):
                    lg.add((a, lane), (b, ""), "pickup", 0)
            else:
                lg.add((a, ""), (b, ""), "pickup", 0)
        elif via == "drop":
            drops.add((a, b))
            _drop(lg, g, belts, a, b)
        elif via == "mine":
            if b in belts:
                lg.add((a, ""), (b, phys.mine_lane(na.dir, nb.dir)), "mine", phys.DROP_RANK)
            else:
                lg.add((a, ""), (b, ""), "mine", 0)
    # an underground exit takes drops too (measured); connect has the edge since 3.0, so this
    # only adds what an older graph lacks
    for key, n in g.nodes.items():
        if n.kind != "inserter":
            continue
        hand_tiles = g.inserter_tiles(key)
        if hand_tiles is None:
            continue
        b = g.at.get(hand_tiles[1])
        if b is not None and (key, b) not in drops and b in belts \
                and g.nodes[b].kind == "underground-belt" and g.nodes[b].ug == "out":
            _drop(lg, g, belts, key, b)
        a = g.at.get(hand_tiles[0])
        if a is not None and g.nodes[a].kind in _PICK_TOO:
            lg.add((a, ""), (key, ""), "pickup", 0)
    return lg


def reach(lg, seeds):
    """{node: labels} the labelled items reach (PLAN-LANES phase 3): ``seeds`` [(node, label)]
    (an inserter that drops a net's items, a lane a net's belt end carries) flow along every edge
    of the lane graph, each lane as the physics says (a side-load onto the near lane, a closed
    underground lane nowhere, a turn keeping its lanes); a machine takes items in and passes none
    on. What a router's own belts carry, by the same rules the judge reads."""
    out, todo = {}, []
    for node, label in seeds:
        if node in lg.nodes and label not in out.setdefault(node, set()):
            out[node].add(label)
            todo.append((node, label))
    while todo:
        node, label = todo.pop()
        for e in lg.out.get(node, ()):
            if lg.nodes[e.dst].kind == "machine":
                out.setdefault(e.dst, set()).add(label)
                continue
            got = out.setdefault(e.dst, set())
            if label not in got:
                got.add(label)
                todo.append((e.dst, label))
    return out


#: Holders that hand on what they are given, unchanged: a chest one inserter fills and another
#: empties (a buffer, an arm chest).
PASS_THROUGH = frozenset({"container", "logistic-container", "cargo-bay", "cargo-landing-pad",
                          "space-platform-hub"})


def contents(lg, cat, makes=None, seeds=(), filters=None):
    """{node: frozenset(items)}: every item that can physically reach each node of the lane graph
    (53-lanetrace, Rory 11-10: "the lane model should only have one way to know what nets are on
    lanes and it's by tracing all of it"). Items start only where they really get onto belts:

    - a machine's products, picked by an inserter or dropped by a drill: ``makes`` {graph key:
      items} where the netlist knows them (an infinity chest's item, a stand-in source), else its
      recipe's products, a drill's ore, a furnace's smelting of what reaches it; a chest hands on
      what it is given (``PASS_THROUGH``); anything else (a lab, a turret) takes and gives nothing;
    - ``seeds`` [(node, items)]: where items come from outside the layout (a port nothing laid
      feeds: its declared lane items).

    An inserter in ``filters`` {key: items} (``filters_of``) moves only those items.

    From there they move along every edge by the lane physics (``build``): a side-load puts both
    of a belt's lanes onto the near lane, a closed underground lane passes nothing, a splitter
    keeps lanes. A machine takes what reaches it and passes on only what it makes, but a belt
    passes on everything: what no inserter picks rides on to the belt's end, wanted there or
    not. No net, no label and no declared item of a belt goes in: only what is made upstream.
    Fluids are left out. Pure."""
    g = lg.graph
    makes = makes or {}
    filters = filters or {}
    have, taken, todo = {}, {}, []

    def made(key):
        if key in makes:
            got = set(makes[key])
        else:
            n = g.nodes.get(key) if g is not None else None
            got = set()
            if n is None:
                pass
            elif n.kind in PASS_THROUGH:
                got = set(taken.get(key, ()))
            elif n.recipe and cat is not None and cat.has_recipe(n.recipe):
                got = {p["name"] for p in cat.recipe(n.recipe).get("products", ())}
            elif n.kind == "mining-drill" and n.resource:
                got = {n.resource}
            elif n.kind == "furnace" and cat is not None:
                for item in taken.get(key, ()):
                    try:
                        rec = cat.recipe(cat.smelting_recipe(item))
                    except KeyError:
                        continue
                    got |= {p["name"] for p in rec.get("products", ())}
        return {i for i in got if cat is None or not cat.is_fluid(i)}

    def put(node, items):
        got = have.setdefault(node, set())
        new = set(items) - got
        if new:
            got |= new
            todo.append(node)

    for node, n in lg.nodes.items():
        if n.kind == "machine":
            put(node, made(n.key))
    for node, items in seeds:
        if node in lg.nodes:
            put(node, items)
    while todo:
        node = todo.pop()
        items = have[node]
        for e in lg.out.get(node, ()):
            dst = lg.nodes[e.dst]
            if dst.kind == "machine":
                t = taken.setdefault(dst.key, set())
                if items - t:
                    t |= items
                    put(e.dst, made(dst.key))
                continue
            if dst.kind == "inserter" and dst.key in filters:
                put(e.dst, items & filters[dst.key])
                continue
            put(e.dst, items)
    return {k: frozenset(v) for k, v in have.items()}


def traced(lay, cat, flat, ports=None, lg=None):
    """(lane graph, {node: items}): the whole layout's lane trace from where items are made (the
    netlist's ``makes``) and from the ``in`` ports nothing laid feeds, at their declared lanes:
    a port a net ends at outside, and a port of the design with a stated rate.
    Physics only: no ``net=`` label enters."""
    lg = lg or build(list(lay.entities.values()), cat)
    g = lg.graph
    makes = {k: [i for i in m.makes if not cat.is_fluid(i)] for k, m in flat.machines.items()
             if m.makes and not m.extra.get("port") and k in g.nodes}
    seeds = []
    # an in-port that no net ends at outside (a stack's last cell's chain end, nothing laid
    # against it) brings nothing in (exp10: phase 2's furnace column, whose bottom cell's plate
    # port was taken as plates on both lanes of the column's belt); one with a stated rate is a
    # supply of the design (SPEC A5): its items come in there
    fed = {e for n in flat.nets.values() for e, _i in n.consumers}
    for key, pe in (ports or {}).items():
        port = flat.ports.get(key)
        if port is None or port.dir != "in" or pe.fluid or g.at.get(tuple(pe.outside)):
            continue
        if key not in fed and not getattr(port, "rate", None) \
                and any(key in (e for e, _i in n.drivers) for n in flat.nets.values()):
            continue
        inside = g.at.get(tuple(pe.inside))
        if inside is None:
            continue
        left = list(port.items)
        right = list(port.right) if port.right else left
        one = shared_port_lane(flat, key)
        if one is not None:
            # an in-port of one item into a lane pair's net: its item on its own lane alone
            left, right = (left, []) if one == "L" else ([], right)
        seeds += [((inside, "L"), left), ((inside, "R"), right)]
    return lg, contents(lg, cat, makes=makes, seeds=seeds, filters=filters_of(lay.entities))


def shared_port_lane(flat, key):
    """The lane, "L" or "R", of an in-port of one item whose net inside is one net of a lane
    pair (``lanes A | B``): the lane the source declares (``@s5R``) or, with none, the lane the
    pair gives that net (A the left, B the right). Its item comes in on that lane alone (the
    net outside is asked to arrive on it), so the pair's other net may take the other lane of
    the belt from the port on. None for any other port. Pure."""
    port = flat.ports.get(key)
    pairs = getattr(flat, "pairs", None) or {}
    if port is None or port.right is not None or port.dir != "in" or not pairs:
        return None
    if not any(e == key for n in flat.nets.values() for e, _i in n.consumers):
        return None     # an open port (a module built alone): what comes in is not the build's
    for a, b in pairs.values():
        for n, side in ((a, "L"), (b, "R")):
            if n in flat.nets and any(e == key for e, _i in flat.nets[n].drivers):
                lane = port.lane or side
                return lane if lane in ("L", "R") else None
    return None


def foreign_connections(lay, cat, flat, ports=None, lg=None, nets=None, have=None):
    """{(net, connection, role): (lane node, foreign items, the owners of the carriers they ride
    in on)}: each connection of each net (``nets``: these only) where a lane the connection uses
    carries an item its net does not. Physics and the source only, never the ``net=`` labels a
    router wrote:
    - a port: the lane the port declares for the connection's item, at the belt on the net's
      side of the edge, against the items the port declares on that lane;
    - a machine that takes: the lanes its hands pick from that carry its item, against the net's
      items; a machine that puts on: the lanes its hands drop onto, likewise;
    - a holder that is a belt (a bus load or tap): its lanes that carry the item.
    A net whose items are declared together (sushi, spoilage) carries them all, and a connection whose
    item a sushi net declares may share that net's lane: its items are allowed there too."""
    if have is None:
        lg, have = traced(lay, cat, flat, ports, lg)
    g = lg.graph
    at = {}
    for e in lay.entities.values():
        at.setdefault((int(float(e.x) // 1), int(float(e.y) // 1)), e.key)
    ports = ports or {}
    lane_kinds = ("lane", "splitter")

    def hands(node, inward):
        out = []
        for e1 in (lg.inn if inward else lg.out).get(node, ()):
            ins = e1.src if inward else e1.dst
            if lg.nodes[ins].kind != "inserter":
                continue
            for e2 in (lg.inn if inward else lg.out).get(ins, ()):
                lane = e2.src if inward else e2.dst
                if e2.via == ("pickup" if inward else "drop") and lg.nodes[lane].kind in lane_kinds:
                    out.append(lane)
        return out
    sushi = [set(n.items) for n in flat.nets.values() if getattr(n, "sushi", False)]

    def shared(item):
        """The items of the sushi nets that declare ``item``: a lane it may share with them."""
        return set().union(*[s for s in sushi if item in s]) if sushi else set()
    out = {}
    wanted = set(nets) if nets is not None else None
    for name in flat.nets:
        fn = flat.nets.get(name)
        if fn is None:
            continue
        own = set(fn.items)
        rows = [(e, i, "driver") for e, i in fn.drivers] + \
               [(e, i, "consumer") for e, i in fn.consumers]
        roles = {}
        for end, _i, role in rows:
            pe = ports.get(end)
            if pe is not None:
                roles.setdefault((tuple(pe.src), tuple(pe.dst)), set()).add(role)
        for end, item, role in rows:
            if not item or cat.is_fluid(item):
                continue
            checks = []
            pe = ports.get(end)
            if pe is not None:
                if pe.fluid or end not in flat.ports:
                    continue
                port = flat.ports[end]
                if port.right is not None:
                    lanes_ = [(ln, set(its)) for ln, its in (("L", port.items), ("R", port.right))
                              if item in its]
                else:
                    lanes_ = [(ln, set(port.items) | own) for ln in ("L", "R")
                              if not port.lane or port.lane == ln]
                tile = pe.src if role == "consumer" else pe.dst
                if len(roles.get((tuple(pe.src), tuple(pe.dst)), ())) == 2:
                    tile = pe.dst if role == "consumer" else pe.src      # the net is the crossing
                key = at.get(tuple(tile))
                checks = [((key, ln), allowed) for ln, allowed in lanes_ if (key, ln) in lg.nodes]
                if role == "driver" and port.right is None and not port.lane \
                        and len(roles.get((tuple(pe.src), tuple(pe.dst)), ())) < 2:
                    # an out-port of one item puts it on the lanes that carry it there, as a
                    # driver machine's hands do (below): a lane of that first belt its items
                    # never reach is no lane it puts on (exp10, P5-NOTES item 14: the ore
                    # side-loaded onto the free lane of the belt just past the coal's port read
                    # as the coal port putting coal beside iron ore)
                    checks = [(node, allowed) for node, allowed in checks
                              if item in have.get(node, ())]
            elif (end, "") in lg.nodes:
                # the lanes its hands use that carry its item (a machine that drives two nets,
                # a product and its spoilage, has a hand for each, onto a lane of each)
                lanes_ = hands((end, ""), inward=(role == "consumer"))
                checks = [(ln, own | shared(item)) for ln in lanes_ if item in have.get(ln, ())]
            else:
                checks = [((end, ln), own | shared(item)) for ln in ("L", "R")
                          if (end, ln) in lg.nodes and item in have.get((end, ln), ())]
            if wanted is not None and name not in wanted:
                continue
            # fk: a lane of a pair's belt that is no flow of this net (the red circuits left over
            # on the PU line's tail, ``crossing._live_lanes``) passes its items on to the net's
            # ends: they are no foreign items there, as the judge reads them (F1, H1)
            spare = frozenset(getattr(flat, "leftovers", {}).get(name, ()))
            for node, allowed in checks:
                extra = frozenset(have.get(node, ())) - allowed - spare
                if extra:
                    out[(name, end, role)] = (node, extra, _came_from(lg, have, node, extra))
                    break
    return out


def _came_from(lg, have, node, extra):
    """The carriers the ``extra`` items ride on to reach ``node``: upstream along every lane
    that holds them, back to where they are made or come in. -> (owner key prefix, lane) of
    those carriers (each once, nearest first), so a caller can find the route that put them
    there."""
    owners, seen, todo = [], {node}, [node]
    while todo:
        n = todo.pop(0)
        for ed in lg.inn.get(n, ()):
            src = ed.src
            if src in seen or not (extra & frozenset(have.get(src, ()))):
                continue
            seen.add(src)
            todo.append(src)
            if lg.nodes[src].kind in ("lane", "splitter"):
                own = (src[0].rsplit("/", 1)[0] + "/", src[1])
                if own not in owners:
                    owners.append(own)
    return tuple(owners)


def foreign_text(name, end, role, node, extra):
    side = {"L": "left", "R": "right"}.get(node[1], "")
    what = "takes from" if role == "consumer" else ("puts on" if node[1] else "is")
    return (f"{end} {what} {'the ' + side + ' lane of ' if side else ''}{node[0]}, which carries "
            f"{', '.join(sorted(extra))}: not {name}'s")


def filters_of(ents, items_of=None):
    """{inserter key: items} for ``contents``: an inserter's own ``filter=``, and with
    ``items_of`` {net: items}, a route inserter that has none yet gets its net's items (the
    router filters every route inserter that loads from a chest of more items to its net's,
    after routing: ``route._filter_loads``; a pair judged while routing must count on it)."""
    out = {}
    for e in (ents.values() if isinstance(ents, dict) else ents):
        if "inserter" not in e.name:
            continue
        flt = e.attrs.get("filter")
        if flt:
            out[e.key] = frozenset(x.strip() for x in str(flt).replace(",", "|").split("|")
                                   if x.strip())
        elif items_of is not None and e.owner.startswith("~"):
            names = fkpmod.net_names(e.attrs.get("net") or "")
            if names and all(n in items_of for n in names):
                out[e.key] = frozenset(i for n in names for i in items_of[n])
    return out


def _turn(g, b, side):
    """The lane a drop from ``side`` of belt ``b`` fills when ``b`` turns, or None when it runs
    straight: from an outer side the inside lane (a left turn's left lane), from an inner side,
    where the belt comes in or goes out, the outside lane."""
    for a, via in g.pred.get(b, ()):
        if via == "curve":
            return phys.turn_drop_lane(g.nodes[a].dir, g.nodes[b].dir, side)
    return None


def _turn_of(n):
    """The share of a full turn inserter node ``n`` swings: 0.5 but for its own vectors."""
    if not n.arms:
        return 0.5
    v = armsmod.vectors(n.name, n.dir, n.arms)
    return armsmod.turn(*v) if v else 0.5


def _drop(lg, g, belts, a, b):
    na, nb = g.nodes[a], g.nodes[b]
    if b in belts:
        # onto a turn by its sides (2.1.25, measured: 2.0.77); an inserter faces its pickup, on
        # its side of the belt: with its own vectors (3.0), the way its drop vector points
        v = armsmod.vectors(na.name, na.dir, na.arms) if na.arms else None
        drop_dir = (armsmod.heading(v[1]) if v else None)
        drop_dir = (na.dir + 8) % 16 if drop_dir is None else drop_dir
        lane = _turn(g, b, (drop_dir + 8) % 16) if nb.kind == "transport-belt" else None
        lane = lane or phys.drop_lane(drop_dir, nb.dir)
        lg.add((a, ""), (b, lane), "drop", phys.DROP_RANK)
    else:
        lg.add((a, ""), (b, ""), "drop", 0)
