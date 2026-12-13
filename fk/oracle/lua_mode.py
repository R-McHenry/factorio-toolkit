"""Lua mode: the design's own figure (O6, O7, C1).

The design's entities stand in the oracle with no route between them. A toolkit script moves
each net's items from its drivers to its consumers; nothing limits a move except the room the
consumer has. Supply and sinks are set as in O2. The measurement is what each consumer takes
and each recipe makes when every route carries all that is asked of it. It has O5's shape and
says nothing about any route. A connection the script cannot move items for is listed (O7).

Every ``EVERY`` ticks the script moves each group's items from its sources to its destinations:
whatever a source holds goes into the destinations, in turn, until they take no more; what does not
fit stays at the source. Nothing else limits a move: no rate, no share. A destination's buffer is
the backpressure (a machine whose output fills stops, one whose input is full takes nothing), and
it is small: a machine is filled to one craft of the ingredient and what it crafts until the next
move, at its speed in the game; a chest that items pass through holds ``CHEST``. A machine's
output is as small: one that holds more than two crafts of a product and what it makes until the
next move stands still (``disabled_by_script``) until a move has taken it down. A deep buffer
reaches the same state far later. So the factory settles at what its machines make with every
route carrying all that is asked of it: the figure a routed layout is measured against.

**Groups.** The connections of the ask table are grouped by joined net and item (``Net.joined``
names the nets that meet at a port). A connection is an end of a group where it is:

- a chest or crafting machine of the design's layout on the port's cells, or the entity the port
  names as ``machine``: a machine is a source (a driver) or a destination (a consumer); a chest no
  net empties is a free supply, a chest no net fills a sink; a chest both fill and empty is a
  place items pass through;
- an edge port of the top level, or one with nothing built at its edge cell: an end of the world:
  a free supply (a driver) or a sink that takes up to the connection's figure (a consumer); an
  intermittent connection takes nothing;
- an edge port of an instance whose edge cell holds a belt (a piece made only of belts, a
  balancer): it does not stand as an end, and the groups it joins are one;
- a mining drill (on the ground ``terrain`` gives, or on its stand-in resource): a source. Its
  output is what it drops: the script takes it where it lands, off the lane of the belt it drops
  on (or off the ground), and nothing takes it when it drops into a container or machine (the
  game moves that itself; so do the design's own carriers, which may take some first). Its row
  is what it mined, read from its ground (a cell two drills reach counts half to each);
- anything else (a pump, an unpinned port): the script cannot move items for it, and the result
  lists it (O7).

**Outside the design** (O2). A machine the script feeds gets the rest of its recipe freely (the
ingredients no net brings: robots or a hand bring them in the game), and its products that no
net takes are emptied, as the oracle does. A lab has no recipe: a research that takes its packs
runs (and never ends), and its row is the force's consumption of those packs, shared by the labs
fed them. A metered supply's or capped sink's unused rate is banked for ``BANK_S`` seconds, so a
row of machines that finish together loses none of it.

**Power.** The surface gets its global electric network and one energy interface, so every machine
has free power whether or not the design has a pole.

**Got.** A sink's row is what the script put into it over the counted ticks; a supply's what it
gave; a machine's row what it took (the cycles that took ingredients) or made
(``products_finished``) of the row's items.
"""
from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass, field

from .. import config
from ..asks.table import PORT, WRITTEN
from ..design.model import CELL, CONSUMER, DRIVER, EDGE
from ..judge.table import JudgeRow
from ..report import Finding
from . import standin as S
from .oracle import CHEST_TYPES, MACHINE_TYPES, Measurement, Oracle, OracleError, top_ports

#: the machines that have a recipe (a lab has none)
CRAFTERS = frozenset({"assembling-machine", "furnace", "rocket-silo"})

__all__ = ["lua_mode", "groups", "Group", "EVERY", "PLENTY", "FEW", "CHEST"]

#: what a free supply offers a destination in one move (a buffer takes what fits)
PLENTY = 1_000_000
#: ticks between moves: a long gap lets a fast machine wait on its next move (a pack maker read
#: 3.500/s at 120 ticks, 3.533 at 30, 3.567 at 10, against 3.571 at full speed)
EVERY = 10
#: seconds of a metered supply's or a capped sink's rate that may wait unused: a row of machines
#: that finish together takes or gives a burst (four stone furnaces: four plates every 3.2 s), and
#: a bank shorter than the burst throws rate away (Lua mode read 87% of a routed row)
BANK_S = 5.0
#: what a lab holds of a pack, a burner of a fuel, and a machine whose recipe is not yet known of
#: an item
FEW = 5
#: what a chest items pass through holds (a net fills it, another empties it)
CHEST = 50
BELT_TYPES = frozenset({"transport-belt", "underground-belt", "splitter"})
DRILL = "mining-drill"


@dataclass
class Group:
    """One item over the nets a port joins."""
    item: str
    fluid: bool
    nets: list
    src: list = field(default_factory=list)        # entity keys that give
    dst: list = field(default_factory=list)        # entity keys that take
    supply: list = field(default_factory=list)     # port paths that supply freely
    sink: list = field(default_factory=list)       # port paths that take what is left


def _items(row, pd) -> tuple:
    if row.items:
        return tuple(row.items)
    if pd is None:
        return ()
    return tuple(dict.fromkeys(it for lane in pd.items
                               for it in (lane if isinstance(lane, (tuple, list)) else (lane,))))


def _end_of(design, layout, cat, node, port):
    """What a port is in Lua mode: (kind, entity key, why). ``kind``: ``machine``, ``chest``,
    ``pass`` (a belt piece's port), ``end`` (an end of the world) or ``left`` (cannot be moved)."""
    pd = design.ports.get(port)
    if pd is None:
        return "left", None, "the design has no such port"
    if pd.kind not in (EDGE, CELL):
        return "left", None, f"a {pd.kind} port carries no items"
    v = design.resolved(port)
    if v is None:
        return "left", None, "an unpinned edge port has no edge yet"
    v = v.in_(node)
    cells = sorted(v.cells(node)) if pd.kind == CELL else [v.at(node)[0]]
    ent = layout.entities.get(pd.machine) if getattr(pd, "machine", None) else None
    if ent is None:
        for c in cells:
            ent = layout.at(cat, c)
            if ent is not None:
                break
    if ent is None:
        if port not in top_ports(design):
            return "internal", None, "no net of the design's top level names it"
        if pd.instance and _nets_at(design, port) > 1:
            # a module's port that a net inside it and a net outside it both name: the place
            # two nets meet, not an end of the design; the nets are one group
            return "join", None, "where two nets meet"
        return "end", None, ""
    typ = cat.kind(ent.name)
    if typ in MACHINE_TYPES or typ == DRILL:
        return "machine", ent.key, ""
    if typ in CHEST_TYPES:
        return "chest", ent.key, ""
    if typ in BELT_TYPES:
        return ("pass" if pd.instance else "end"), ent.key, ""
    return "left", ent.key, f"the script moves no items for a {ent.name} ({typ})"


def _nets_at(design, port) -> int:
    """How many of the design's nets name ``port``."""
    return sum(1 for n in design.nets.values() if any(c.port == port for c in n.connections))


def _joined(design, net) -> str:
    n = design.nets.get(net)
    return n.joined if n is not None and n.joined else net


def groups(design, table, *, layout=None, catalog=None) -> tuple:
    """For each net and item: the entities its drivers give from and its consumers take into, and
    the ports that end in the world, resolved from the ports (cells, edges and what stands on
    them). -> ``(groups, left_out)``, ``left_out`` being ``(port, why)`` pairs (O7)."""
    # TEST: O6 a group's ends are the machines, chests and ports of the ask table's rows
    if catalog is None:
        from ..facts import catalog as _catalog
        catalog = _catalog.Catalog.load()
    layout = layout if layout is not None else design.layout
    node = layout.node or design.root
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    info = {}
    for r in table.rows:
        if r.port not in info:
            info[r.port] = _end_of(design, layout, catalog, node, r.port)
    # who drives and who is driven, by entity
    drives = {k for r in table.rows if r.role == DRIVER
              for kind, k, _w in [info[r.port]] if k and kind in ("machine", "chest")}
    driven = {k for r in table.rows if r.role == CONSUMER
              for kind, k, _w in [info[r.port]] if k and kind in ("machine", "chest")}
    left, seen_left = [], set()
    rows = []
    for r in table.rows:
        kind, key, why = info[r.port]
        pd = design.ports.get(r.port)
        joined = _joined(design, r.net)
        for item in _items(r, pd):
            node_ = (joined, item)
            find(node_)
            if kind == "pass":
                union(node_, ("belts", pd.instance, item))
            elif kind == "join":
                union(node_, ("port", r.port, item))
            rows.append((r, kind, key, item))
        if kind == "left" and r.port not in seen_left:
            seen_left.add(r.port)
            left.append((r.port, why))
    out = {}
    for r, kind, key, item in rows:
        if kind in ("pass", "left", "internal", "join"):
            continue
        root = find((_joined(design, r.net), item))
        g = out.get(root)
        if g is None:
            g = out[root] = Group(item, bool(catalog.is_fluid(item)), [])
        if r.net not in g.nets:
            g.nets.append(r.net)
        if kind == "end":
            if r.role == DRIVER:
                if r.port not in g.supply:
                    g.supply.append(r.port)
            elif r.port not in g.sink:
                g.sink.append(r.port)
            continue
        if kind == "chest":
            # a chest a net fills and another empties is a place items pass through
            if r.role == DRIVER and key not in driven:
                if r.port not in g.supply:
                    g.supply.append(r.port)
                continue
            if r.role == CONSUMER and key not in drives:
                if r.port not in g.sink:
                    g.sink.append(r.port)
                continue
        side = g.src if r.role == DRIVER else g.dst
        if key not in side:
            side.append(key)
    return tuple(g for g in out.values() if g.src or g.dst or g.supply or g.sink), tuple(left)


def lua_mode(design, table, *, ticks: int = 3600, warmup: int = 1800, factorio=None,
             settle_tol: float = 0.01, settle_n: int = 3, settle_max=None, every: int = EVERY,
             layout=None, terrain=None, research=None, hands=False) -> Measurement:
    """Run a design in Lua mode (O6): its own entities in the oracle, its nets carried by script.
    Windows of ``ticks`` run (after ``warmup`` ticks) until the figures of the last ``settle_n``
    windows are within ``settle_tol`` of the ``settle_n`` before (or one item) and the machines'
    inputs have stopped filling, or ``settle_max`` ticks have run (default ten windows, at least an
    hour of game time); a move every ``every`` ticks. -> a ``Measurement``: one row for each row
    of the ask table the script could move items for, from the mean of the last ``settle_n``
    windows; ``unmoved`` lists the others (O7); a line for each recipe says how many machines ran
    it and what they made. ``terrain`` is the ground (``Oracle.place``), ``research`` the
    force's (``Oracle``; None: the force the build stated, F2); the first line names the force. ``hands`` (a trial, off by default:
    O6 says the script moves into the consumer itself): a machine the player's own inserters
    feed or empty is fed onto what they pick from and emptied from where they drop, so only
    routes are replaced; which belt of a machine's several gets which item is not known, so an
    item may land on the wrong one."""
    # TEST: O6 no route piece stands; a move is limited only by the consumer's room
    # TEST: O7 a drill on its ore is a source: its row is what it dropped
    # TEST: O7 the result has O5's shape and lists the connections it could not move
    layout = layout if layout is not None else design.layout
    from .oracle import stated_research
    research = stated_research(research)                # F2: the build's force
    with Oracle(factorio=factorio, research=research) as o:
        return _run(o, design, table, layout, ticks, warmup, settle_tol, settle_n, settle_max,
                    every, terrain, hands)


def _run(o, design, table, layout, ticks, warmup, settle_tol, settle_n, settle_max, every,
         terrain=None, hands=False):
    cat = o.catalog
    got = o._send(_LUA_POWER.replace("__SURFACE__", S.SURFACE).replace("__FORCE__", S.FORCE)
                  .replace("__POWER__", str(S.POWER)))
    if got != "ok":
        raise OracleError(f"the Lua mode's power: {got}")
    things = {}
    if layout.entities:
        p = o.place(layout, terrain=terrain)
        if p.dark:
            raise OracleError(f"{p.name}: {p.dark} powered entities have no power")
        things = p.things
    grps, left = groups(design, table, layout=layout, catalog=cat)
    by_row = {}                                 # (port, role) -> row, for the figures
    for r in table.rows:
        by_row.setdefault((r.port, r.role), r)

    def ref(key):
        t = things[key]
        return S.ref(cat, S.Unit(t.name, t.cell, t.d))

    pl = plan(grps, {k: cat.kind(t.name) for k, t in things.items()})
    sinks, supplies, machines, drills = pl.sinks, pl.supplies, pl.machines, pl.drills
    routed, taken, free, labs, packs = pl.routed, pl.taken, pl.free, pl.labs, pl.packs
    rows_lua = ["{" + f"{S.lua_q(item)},{1 if fluid else 0},"
                f"{{{','.join(ref(k) for k in src)}}},"
                f"{{{','.join(ref(k) for k in dst)}}},{{{','.join(map(str, su))}}},"
                f"{{{','.join(map(str, si))}}}" + "}"
                for item, fluid, src, dst, su, si in pl.rows]
    for i in range(0, max(len(rows_lua), 1), 60):
        got = o._send(_LUA_SETUP.replace("__ROWS__", ",".join(rows_lua[i:i + 60]))
                      .replace("__FIRST__", "1" if i == 0 else "0")
                      .replace("__HANDS__", "true" if hands else "false")
                      .replace("__SURFACE__", S.SURFACE))
        if got != "ok":
            raise OracleError(f"{design.name}: the Lua mode's groups: {got}")
    for i in range(0, len(machines), 200):
        got = o._send(_LUA_MACHINES.replace("__ROWS__", ",".join(ref(k) for k in machines[i:i + 200]))
                      .replace("__FIRST__", "1" if i == 0 else "0")
                      .replace("__SURFACE__", S.SURFACE))
        if got != "ok":
            raise OracleError(f"{design.name}: the Lua mode's machines: {got}")
    idle = labs and not o.research_for(packs)
    got = o._send(_LUA_FREE.replace("__ROWS__", ",".join(
        "{" + f"{ref(k)},{S.lua_items(sorted(routed[k]))},{S.lua_items(sorted(taken.get(k, ())))}"
        + "}" for k in free)).replace("__SURFACE__", S.SURFACE))
    if got != "ok":
        raise OracleError(f"{design.name}: the Lua mode's free ingredients: {got}")
    got = o._send(_LUA_DRILLS.replace("__ROWS__", ",".join(ref(k) for k in drills))
                  .replace("__SURFACE__", S.SURFACE))
    if got != "ok":
        raise OracleError(f"{design.name}: the Lua mode's drills: {got}")

    bank = Bank([sink_cap(by_row.get((port, CONSUMER))) for port, _item in sinks],
                [supply_rate(by_row.get((port, DRIVER)), design.ports.get(port))
                 for port, _item in supplies])
    recipes = {}

    def move(dt):
        allow, sallow = bank.accrue(dt)
        al = ",".join(repr(a) for a in allow)
        sl = ",".join(repr(a) for a in sallow)
        got = json.loads(o._send(_LUA_MOVE.replace("__ALLOW__", al).replace("__SALLOW__", sl)
                                 .replace("__PLENTY__", str(PLENTY))
                                 .replace("__EVERY__", str(int(every)))
                                 .replace("__FEW__", str(FEW)).replace("__CHEST__", str(CHEST))))
        took = _list(got.get("sink"), len(sinks))
        gave = _list(got.get("supply"), len(supplies))
        bank.spend(took, gave)
        return took, gave + _list(got.get("drill"), len(drills))

    def consumed():
        return o.consumed(packs) if packs else {}

    def read():
        got = json.loads(o._send(_LUA_READ))
        m = got.get("m")
        return (m if isinstance(m, list) else []), float(got.get("held") or 0), \
            _list(got.get("d"), len(drills))

    fill = []                 # per window: what the machines' buffers gained, what was supplied

    def window():
        took = [0.0] * len(sinks)
        gave = [0.0] * (len(supplies) + len(drills) + len(labs))
        before, held0, ground0 = read()
        used0 = consumed()
        now = o.tick()
        left_ticks = ticks
        while left_ticks > 0:
            n = min(every, left_ticks)
            o._run(n, now)
            now += n
            left_ticks -= n
            t, s = move(n)
            took = [a + b for a, b in zip(took, t)]
            gave = [a + b for a, b in zip(gave, s + [0.0] * len(labs))]
        after, held1, ground1 = read()
        used1 = consumed()
        lab_rate = {}
        for k, items in labs.items():
            lab_rate[k] = sum((used1.get(i, 0) - used0.get(i, 0))
                              / sum(1 for v in labs.values() if i in v) for i in items)
        for j, k in enumerate(labs):
            gave[len(supplies) + len(drills) + j] = lab_rate[k]
        # a drill's row is what it mined: its ground's amount went down by as much
        for i, (a, b) in enumerate(zip(ground0, ground1)):
            gave[len(supplies) + i] = a - b
        fill.append((held1 - held0, sum(gave[:len(supplies)])))
        made = {}
        per = []                                  # each machine's (cycles, sets, recipe)
        for b, a in zip(before, after):
            rec = a[1] or b[1]
            if not rec:
                per.append(None)
                continue
            if rec not in recipes:
                recipes[rec] = json.loads(o._send(S.lua_recipe(rec)))
            sets = a[0] - b[0]
            cyc = _cycles(a) - _cycles(b)
            per.append((cyc, sets, rec))
            secs = ticks / 60.0
            d = made.setdefault(rec, {"machines": 0, "ran": 0, "products": {}})
            d["machines"] += 1
            d["ran"] += 1 if sets > 0 else 0
            for it, amount in recipes[rec]["products"]:
                d["products"][it] = d["products"].get(it, 0.0) + sets * amount / secs
        secs = ticks / 60.0
        return [x / secs for x in took], [x / secs for x in gave], made, per

    move(0)
    if warmup:
        now = o.tick()
        left_ticks = int(warmup)
        while left_ticks > 0:
            n = min(every, left_ticks)
            o._run(n, now)
            now += n
            left_ticks -= n
            move(n)
    limit = int(settle_max) if settle_max else max(10 * ticks, 216000)
    k = max(1, int(settle_n))
    floor = 60.0 / (k * ticks)
    wins, t0 = [], o.tick()
    settled = False
    while True:
        wins.append(window())
        if len(wins) >= 2 * k:
            a, b = _mean(wins[-2 * k:-k]), _mean(wins[-k:])
            if all(abs(x - y) <= max(settle_tol * max(abs(x), abs(y)), floor)
                   for x, y in zip(_steady(a), _steady(b))) \
                    and abs(sum(f[0] for f in fill[-k:])) <= max(
                        settle_tol * sum(f[1] for f in fill[-k:]), k):
                settled = True
                break
        if o.tick() - t0 + ticks > limit:
            break
    took, gave, made, per = _mean(wins[-k:])
    jrows, unmoved = result_rows(table, lambda port: _kind(design, layout, cat, port), pl,
                                 took, gave, per, recipes, ticks / 60.0, left)
    lines = [o.force_line(), f"lua mode: {len(grps)} groups, {len(wins)} windows of {ticks} ticks, "
             + ("settled" if settled else "not settled")]
    for rec in sorted(made):
        d = made[rec]
        lines.append(f"  {rec}: {d['ran']} of {d['machines']} machines made "
                     + ", ".join(f"{it} {v:.3f}/s" for it, v in sorted(d["products"].items())))
    for jr in jrows:
        lines.append(f"  {jr.net} {jr.port} ({jr.role}): asked {jr.asked:g}, "
                     f"got {'-' if jr.got is None else format(jr.got, '.4g')}")
    for port, why in unmoved:
        lines.append(f"  not moved: {port}: {why}")
    findings = tuple(Finding("unmoved", port, f"{port}: the script cannot move items for it: {why}")
                     for port, why in unmoved)
    if idle:
        findings += (Finding("lab-idle", ",".join(packs), "no technology left to research takes "
                             f"{', '.join(packs)}: the labs stand still", warning=True),)
    return Measurement(findings=findings, lines=tuple(lines), rows=tuple(jrows),
                       ticks=ticks * min(k, len(wins)), game_version=o.version,
                       unmoved=tuple(unmoved))


# -- what moves where, and what it reads as (no game: tests\test_oracle_lua_moves.py) ------------
@dataclass
class Plan:
    """What the script moves, decided from the groups before the game runs.

    ``sinks`` and ``supplies``: ``(port, item)`` in the order the move's arrays count them (a
    port in two groups is two entries); ``rows``: per group ``(item, fluid, src keys, dst keys,
    supply indexes, sink indexes)``, the keys those that stand in the game, the indexes 1-based
    into ``supplies`` and ``sinks``: a source's items go to the group's destinations, what they
    do not take to its sinks. ``machines``: every crafting machine and lab that stands (the
    read's order); ``drills``: the groups' sources that are mining drills. ``routed`` /
    ``taken``: per entity key the items its nets bring / take. ``free``: the crafters a net
    feeds (they get the rest of their recipe freely, their untaken products emptied); ``labs``:
    the labs a net feeds, with their packs; ``packs``: every pack the labs are fed."""
    sinks: list
    supplies: list
    rows: list
    machines: list
    drills: list
    routed: dict
    taken: dict
    free: list
    labs: dict
    packs: list


def plan(grps, kinds) -> Plan:
    """The ``Plan`` of the groups ``grps`` over the entities that stand: ``kinds`` maps each
    entity key that stands in the game to its prototype's kind (in the placement's order)."""
    # TEST: O6 a group's sources give to its destinations and its sinks, indexed in order
    sinks, supplies, rows = [], [], []
    for g in grps:
        si = []
        for port in g.sink:
            sinks.append((port, g.item))
            si.append(len(sinks))
        su = []
        for port in g.supply:
            supplies.append((port, g.item))
            su.append(len(supplies))
        rows.append((g.item, bool(g.fluid), [k for k in g.src if k in kinds],
                     [k for k in g.dst if k in kinds], su, si))
    machines = [k for k, kind in kinds.items() if kind in MACHINE_TYPES]
    drills = sorted({k for g in grps for k in g.src if kinds.get(k) == DRILL})
    # a machine the script feeds gets the rest of its recipe freely, and its products that no
    # net takes are emptied: they are outside the design, as in the oracle (O2)
    routed, taken = {}, {}
    for g in grps:
        for k in g.dst:
            routed.setdefault(k, set()).add(g.item)
        for k in g.src:
            taken.setdefault(k, set()).add(g.item)
    free = [k for k in sorted(routed) if kinds.get(k) in CRAFTERS]
    # a lab has no recipe: it consumes while research runs, so one is started that takes what
    # its routes bring; its row is the force's consumption of those packs, shared by the labs
    labs = {k: routed[k] for k in sorted(routed) if kinds.get(k) == "lab"}
    packs = sorted({i for v in labs.values() for i in v})
    return Plan(sinks, supplies, rows, machines, drills, routed, taken, free, labs, packs)


def sink_cap(row) -> float:
    """What a sink takes a second: its row's figure; one with no figure, or an intermittent one,
    takes nothing."""
    return 0.0 if row is None or row.intermittent or not row.figure else float(row.figure)


def supply_rate(row, pd) -> float:
    """A driver's written rate (O2: supplied at its written rate, else freely): -1 is free."""
    if row is not None and row.figure and (row.source == WRITTEN or (
            row.source == PORT and pd is not None and pd.rate_written)):
        return float(row.figure)
    return -1.0


class Bank:
    """The metering of the sinks' caps and the metered supplies' rates between moves (O2, O6).

    Each move, ``accrue(dt)`` adds ``dt`` ticks of each rate to its allowance, what was left
    unused kept up to ``BANK_S`` seconds of it (at least two items), and gives the allowances the
    move may spend (a free supply's is -1); ``spend`` takes off what the move took and gave."""

    def __init__(self, caps, scaps):
        self.caps = list(caps)
        self.scaps = list(scaps)
        self.allow = [0.0] * len(self.caps)
        self.sallow = [0.0 if c >= 0 else -1.0 for c in self.scaps]

    def accrue(self, dt):
        for i, c in enumerate(self.caps):
            self.allow[i] = min(self.allow[i], max(2.0, c * BANK_S)) + c * dt / 60.0
        for i, c in enumerate(self.scaps):
            if c >= 0:
                self.sallow[i] = min(self.sallow[i], max(2.0, c * BANK_S)) + c * dt / 60.0
        return self.allow, self.sallow

    def spend(self, took, gave):
        for i, n in enumerate(took):
            self.allow[i] -= n
        for i, n in enumerate(gave):
            if self.sallow[i] >= 0:
                self.sallow[i] -= n


def result_rows(table, kind_of, pl, took, gave, per, recipes, secs, left=()):
    """The measurement's rows (O5's shape) from the counted means: ``took`` per sink, ``gave``
    per supply then drill then lab, ``per`` per machine ``(cycles, sets, recipe)`` or None,
    ``recipes`` {recipe: {ingredients, products}}, over windows of ``secs``. ``kind_of(port)`` is
    ``_end_of``'s ``(kind, key, why)``. -> (rows, unmoved): a row the script moved nothing for
    is listed with why (O7), after ``left``."""
    # TEST: O7 a row with no figure is listed once, an internal or joining port never
    sinks, supplies, drills, labs = pl.sinks, pl.supplies, pl.drills, pl.labs
    machine_at = {key: i for i, key in enumerate(pl.machines)}
    jrows, unmoved = [], list(left)
    sink_at = {port: i for i, (port, _item) in enumerate(sinks)}
    supply_at = {port: i for i, (port, _item) in enumerate(supplies)}
    drill_at = {key: len(supplies) + i for i, key in enumerate(drills)}
    lab_at = {key: len(supplies) + len(drills) + i for i, key in enumerate(labs)}
    for r in table.rows:
        kind, key, why = kind_of(r.port)
        if r.intermittent:
            jrows.append(JudgeRow(r.net, r.port, r.role, r.figure, None, None, True, True, True))
            continue
        got_ = None
        if r.role == CONSUMER and r.port in sink_at:
            got_ = sum(took[i] for i, (port, _it) in enumerate(sinks) if port == r.port)
        elif r.role == DRIVER and r.port in supply_at:
            got_ = sum(gave[i] for i, (port, _it) in enumerate(supplies) if port == r.port)
        elif r.role == DRIVER and kind == "machine" and key in drill_at:
            got_ = gave[drill_at[key]]
        elif r.role == CONSUMER and kind == "machine" and key in lab_at:
            got_ = gave[lab_at[key]]
        elif kind == "machine" and key in machine_at and per[machine_at[key]] is not None:
            cyc, sets, rec = per[machine_at[key]]
            want = set(r.items) or None
            side = "ingredients" if r.role == CONSUMER else "products"
            n = cyc if r.role == CONSUMER else sets
            got_ = sum(n * amount / secs for it, amount in recipes[rec][side]
                       if want is None or it in want)
        if got_ is None:
            if kind not in ("internal", "join") and not any(u[0] == r.port for u in unmoved):
                unmoved.append((r.port, why or "no figure: nothing the script moves ends here"))
            jrows.append(JudgeRow(r.net, r.port, r.role, r.figure, None, None, False, False,
                                  False))
            continue
        met = (got_ > 0) if not r.figure else config.met(r.figure, got_)
        jrows.append(JudgeRow(r.net, r.port, r.role, r.figure, None, got_, bool(met), got_ > 0,
                              False))
    return jrows, unmoved


def _kind(design, layout, cat, port):
    node = layout.node or design.root
    return _end_of(design, layout, cat, node, port)


def _cycles(m) -> float:
    """A machine's crafting cycles so far, from its read (products_finished, recipe, bonus
    progress, productivity): the cycles that took ingredients are (products_finished +
    bonus_progress) / (1 + productivity)."""
    return (m[0] + (m[2] if len(m) > 2 else 0.0)) / (1.0 + (m[3] if len(m) > 3 else 0.0))


def _list(v, n):
    """A Lua array that came back as a list, or as {} when it was empty."""
    if isinstance(v, dict):                    # a Lua table with gaps comes back as an object
        out = [0.0] * n
        for k, x in v.items():
            if k.isdigit() and 1 <= int(k) <= n:
                out[int(k) - 1] = float(x)
        return out
    return [float(x) for x in v] if isinstance(v, list) else [0.0] * n


def _mean(ws):
    n = len(ws)
    took = [sum(w[0][i] for w in ws) / n for i in range(len(ws[0][0]))]
    gave = [sum(w[1][i] for w in ws) / n for i in range(len(ws[0][1]))]
    made = {}
    for w in ws:
        for rec, d in w[2].items():
            m = made.setdefault(rec, {"machines": 0, "ran": 0, "products": {}})
            # a furnace's recipe is unread while it idles: the most machines any window read
            m["machines"] = max(m["machines"], d["machines"])
            m["ran"] = max(m["ran"], d["ran"])
            for it, v in d["products"].items():
                m["products"][it] = m["products"].get(it, 0.0) + v / n
    # each machine's cycles and sets, summed over the windows: rates come from the totals
    per = []
    for i in range(len(ws[0][3])):
        parts = [w[3][i] for w in ws if w[3][i] is not None]
        per.append(None if not parts else (sum(x[0] for x in parts) / n,
                                           sum(x[1] for x in parts) / n, parts[-1][2]))
    return took, gave, made, per


def _steady(w):
    """The figures the settle test reads: the sinks', else (a design with none) the recipes'. A
    recipe's figure steps by whole crafts, so it never holds a design with sinks back."""
    return list(w[0]) or _flat(w)


def _flat(w):
    took, _gave, made = w[0], w[1], w[2]
    return list(took) + [v for rec in sorted(made) for _it, v in sorted(made[rec]["products"].items())]


# -- the Lua ---------------------------------------------------------------------------------------
#: free power everywhere: the surface's global electric network and one energy interface on it,
#: so a design with no pole of its own runs
_LUA_POWER = """
local s = game.get_surface('__SURFACE__')
local ok, err = pcall(function()
  if not s.has_global_electric_network then s.create_global_electric_network() end
  if #s.find_entities_filtered{name = 'electric-energy-interface', position = {-200.5, -200.5}} == 0 then
    s.request_to_generate_chunks({-200, -200}, 1)
    s.force_generate_chunk_requests()
    local e = s.create_entity{name = 'electric-energy-interface', position = {-200.5, -200.5},
                              force = '__FORCE__'}
    e.power_production = __POWER__ * 100
    e.electric_buffer_size = __POWER__ * 100
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

#: the groups, kept in the scenario's storage: {item, fluid, {src}, {dst}, supply index, {sink
#: indexes}, turn}
_LUA_SETUP = """
local s = game.get_surface('__SURFACE__')
if __FIRST__ == 1 then storage.fkm = {groups = {}, machines = {}} end
local function find(r)
  local e = s.find_entity(r[1], {r[2], r[3]})
  if not e then error('no ' .. r[1] .. ' at ' .. r[2] .. ',' .. r[3]) end
  return e
end
-- the player's own hands at a machine: inserters of the design that drop into it (feed) or pick
-- from it (take), with a chest or a belt at their other end. Lua mode replaces only routes:
-- such a machine is fed onto what its hands pick from, and emptied from where they drop
local HOLD = {container = true, ['logistic-container'] = true, ['infinity-container'] = true,
              ['transport-belt'] = true, ['underground-belt'] = true, splitter = true}
local function hands(m, side)
  local out, seen = {}, {}
  if not __HANDS__ or m.type == 'mining-drill' then return out end
  local b = m.bounding_box
  for _, i in pairs(s.find_entities_filtered{type = 'inserter', area = {{b.left_top.x - 3, b.left_top.y - 3},
                                                                      {b.right_bottom.x + 3, b.right_bottom.y + 3}}}) do
    -- by the hand's positions: its targets are not known until it has moved
    local function at(pos)
      for _, x in pairs(s.find_entities_filtered{position = pos}) do
        if x ~= i and (x == m or HOLD[x.type]) then return x end
      end
    end
    local t, o
    if side == 'feed' then t, o = at(i.drop_position), at(i.pickup_position)
    else t, o = at(i.pickup_position), at(i.drop_position) end
    if t == m and o and o.valid and o ~= m and HOLD[o.type] and not seen[o.unit_number] then
      seen[o.unit_number] = true
      out[#out + 1] = o
    end
  end
  return out
end
local ok, err = pcall(function()
  for _, g in pairs({__ROWS__}) do
    local src, dst, feed, take = {}, {}, {}, {}
    for i, r in pairs(g[3]) do src[i] = find(r) take[i] = hands(src[i], 'take') end
    for i, r in pairs(g[4]) do dst[i] = find(r) feed[i] = hands(dst[i], 'feed') end
    table.insert(storage.fkm.groups, {item = g[1], fluid = g[2] == 1, src = src, dst = dst,
                                      supply = g[5], sink = g[6], turn = 0, feed = feed, take = take})
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

_LUA_MACHINES = """
local s = game.get_surface('__SURFACE__')
if __FIRST__ == 1 then storage.fkm.machines = {} end
local ok, err = pcall(function()
  for _, r in pairs({__ROWS__}) do
    local e = s.find_entity(r[1], {r[2], r[3]})
    if not e then error('no ' .. r[1] .. ' at ' .. r[2] .. ',' .. r[3]) end
    table.insert(storage.fkm.machines, e)
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

_LUA_FREE = """
local s = game.get_surface('__SURFACE__')
local ok, err = pcall(function()
  storage.fkm.free = {}
  for _, r in pairs({__ROWS__}) do
    local e = s.find_entity(r[1][1], {r[1][2], r[1][3]})
    if not e then error('no ' .. r[1][1] .. ' at ' .. r[1][2] .. ',' .. r[1][3]) end
    local routed, taken = {}, {}
    for _, n in pairs(r[2]) do routed[n] = true end
    for _, n in pairs(r[3]) do taken[n] = true end
    table.insert(storage.fkm.free, {e = e, routed = routed, taken = taken})
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

_LUA_DRILLS = """
local s = game.get_surface('__SURFACE__')
local ok, err = pcall(function()
  storage.fkm.drills, storage.fkm.dtiles = {}, {}
  local cover, found = {}, {}
  for i, r in pairs({__ROWS__}) do
    local e = s.find_entity(r[1], {r[2], r[3]})
    if not e then error('no ' .. r[1] .. ' at ' .. r[2] .. ',' .. r[3]) end
    storage.fkm.drills[e.unit_number] = i
    -- the resource cells it mines: a cell two drills reach counts half to each
    local ok, rad = pcall(function() return e.prototype.get_mining_drill_radius(e.quality) end)
    if not ok then rad = e.prototype.mining_drill_radius end
    local p = e.position
    found[i] = s.find_entities_filtered{type = 'resource', area = {{p.x - rad, p.y - rad}, {p.x + rad, p.y + rad}}}
    for _, x in pairs(found[i]) do cover[x.unit_number or x] = (cover[x.unit_number or x] or 0) + 1 end
  end
  for i, xs in pairs(found) do
    local t = {}
    for _, x in pairs(xs) do t[#t + 1] = {x, 1 / cover[x.unit_number or x]} end
    storage.fkm.dtiles[i] = t
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

#: one move of every group. A destination takes into the inventory its kind is fed through; a
#: source gives from the one its kind is emptied from. -> {sink = {n}, supply = {n}}
_LUA_MOVE = S.LUA_KEEP_RESEARCH + """
local allow = {__ALLOW__}
local sallow = {__SALLOW__}
local sunk, gave = {}, {}
for i = 1, #allow do sunk[i] = 0 end
local inv = defines.inventory
local function into(e)
  local t = e.type
  if t == 'lab' then return e.get_inventory(inv.lab_input) end
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then
    return e.get_inventory(inv.chest)
  end
  return e.get_inventory(inv.crafter_input)
end
local function outof(e)
  local t = e.type
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then
    return e.get_inventory(inv.chest)
  end
  return e.get_output_inventory()
end
local function cap(d, item)
  local t = d.type
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then return __CHEST__ end
  if t == 'lab' then return __FEW__ end
  if t ~= 'assembling-machine' and t ~= 'furnace' and t ~= 'rocket-silo' then return false end
  local r = d.get_recipe()
  if not r then return nil end
  for _, x in pairs(r.ingredients) do
    if x.name == item then
      local crafts = __EVERY__ * d.crafting_speed / (r.energy * 60)
      return x.amount * (1 + math.ceil(crafts))
    end
  end
  return nil
end
local function full(e, item)
  local t = e.type
  if t ~= 'assembling-machine' and t ~= 'furnace' and t ~= 'rocket-silo' then return nil end
  local r = e.get_recipe()
  if not r then return nil end
  for _, x in pairs(r.products) do
    if x.name == item then
      local crafts = __EVERY__ * e.crafting_speed / (r.energy * 60)
      return (x.amount or x.amount_max) * (2 + math.ceil(crafts))
    end
  end
  return nil
end
for _, f in pairs(storage.fkm.free or {}) do
  local e = f.e
  local r = e.valid and e.get_recipe()
  if r then
    local crafts = __EVERY__ * e.crafting_speed / (r.energy * 60)
    for _, x in pairs(r.ingredients) do
      if x.type == 'item' and not f.routed[x.name] then
        local want = x.amount * (2 + math.ceil(crafts))
        local have = e.get_item_count(x.name)
        if have < want then e.insert{name = x.name, count = want - have} end
      end
    end
    local out = e.get_output_inventory()
    if out then
      for _, x in pairs(r.products) do
        if x.type == 'item' and not f.taken[x.name] then
          local n = out.get_item_count(x.name)
          if n > 0 then out.remove{name = x.name, count = n} end
        end
      end
    end
  end
end
local mined = {}
local DIR = {[defines.direction.north] = {0, -1}, [defines.direction.east] = {1, 0},
             [defines.direction.south] = {0, 1}, [defines.direction.west] = {-1, 0}}
local BELTS = {['transport-belt'] = true, ['underground-belt'] = true, splitter = true,
               ['linked-belt'] = true, ['lane-splitter'] = true}
-- what a drill has dropped of an item, where it landed: the lane of the belt it drops on (every
-- line of an underground or splitter), else the ground at its drop position; a container or
-- machine it drops into is the game's own move. -> count, and a function that takes n of it
local function dropped(e, item)
  local t = e.drop_target
  if t and t.valid and BELTS[t.type] then
    local lines = {}
    if t.type == 'transport-belt' and DIR[t.direction] then
      local u, dp, c = DIR[t.direction], e.drop_position, t.position
      local side = (dp.x - c.x) * u[2] - (dp.y - c.y) * u[1]
      lines[1] = t.get_transport_line(side > 0 and 1 or 2)
    else
      for i = 1, t.get_max_transport_line_index() do lines[#lines + 1] = t.get_transport_line(i) end
    end
    local n = 0
    for _, l in pairs(lines) do n = n + l.get_item_count(item) end
    return n, function(k)
      for _, l in pairs(lines) do
        if k <= 0 then break end
        k = k - l.remove_item{name = item, count = k}
      end
    end
  elseif t and t.valid then
    return 0, nil
  end
  local stacks = e.surface.find_entities_filtered{type = 'item-entity', position = e.drop_position, radius = 0.7}
  local n = 0
  for _, x in pairs(stacks) do if x.stack.valid_for_read and x.stack.name == item then n = n + x.stack.count end end
  return n, function(k)
    for _, x in pairs(stacks) do
      if k <= 0 then break end
      if x.valid and x.stack.valid_for_read and x.stack.name == item then
        local c = math.min(k, x.stack.count)
        k = k - c
        if c == x.stack.count then x.destroy() else x.stack.count = x.stack.count - c end
      end
    end
  end
end
-- what a holder (a chest or a belt piece a player's hand reaches) has of an item; put up to n
-- of it there (a belt: onto either lane while there is room); take n of it
local function lines(h)
  local out = {}
  for i = 1, h.get_max_transport_line_index() do out[#out + 1] = h.get_transport_line(i) end
  return out
end
local function held(h, item)
  if not h.valid then return 0 end
  if h.type == 'container' or h.type == 'logistic-container' or h.type == 'infinity-container' then
    return h.get_inventory(defines.inventory.chest).get_item_count(item)
  end
  local n = 0
  for _, l in pairs(lines(h)) do n = n + l.get_item_count(item) end
  return n
end
local function put_on(h, item, n)
  if n <= 0 or not h.valid then return 0 end
  if h.type == 'container' or h.type == 'logistic-container' or h.type == 'infinity-container' then
    return h.get_inventory(defines.inventory.chest).insert{name = item, count = n}
  end
  local done = 0
  for _, l in pairs(lines(h)) do
    for _, at in pairs({0.2, 0.45, 0.7}) do
      if done < n then
        local ok, can = pcall(function() return l.can_insert_at(at) end)
        if ok and can and l.insert_at(at, {name = item, count = 1}) then done = done + 1 end
      end
    end
  end
  return done
end
local function takeout(h, item, n)
  if n <= 0 or not h.valid then return 0 end
  if h.type == 'container' or h.type == 'logistic-container' or h.type == 'infinity-container' then
    return h.get_inventory(defines.inventory.chest).remove{name = item, count = n}
  end
  local done = 0
  for _, l in pairs(lines(h)) do
    if done < n then done = done + l.remove_item{name = item, count = n - done} end
  end
  return done
end
local seen, over = {}, {}
for _, g in pairs(storage.fkm.groups) do
  local nd = #g.dst
  g.cap = g.cap or {}
  g.turn = g.turn + 1
  local ix_of = {}
  for k = 1, nd do if g.dst[k].valid then ix_of[g.dst[k].unit_number] = k end end
  local function stock(d)
    -- what the destination holds of the item now: the emptiest is served first, so a thin
    -- supply (one that is metered) goes where it is needed and not where the turn falls
    if g.fluid then return d.get_fluid_count(g.item) end
    local fh = g.feed and g.feed[ix_of[d.unit_number] or 0]
    local extra = 0
    if fh then for _, h in pairs(fh) do extra = extra + held(h, g.item) end end
    local di = into(d)
    local n = di and di.get_item_count(g.item) or 0
    if n == 0 and d.burner then
      local fi = d.get_fuel_inventory()
      if fi then n = fi.get_item_count(g.item) end
    end
    return n + extra
  end
  local function give(have)
    local left = have
    local order = {}
    for k = 1, nd do order[k] = {stock(g.dst[k]), (k + g.turn - 2) % nd + 1} end
    table.sort(order, function(a, b) if a[1] ~= b[1] then return a[1] < b[1] end return a[2] < b[2] end)
    for k = 1, nd do
      if left <= 0 then break end
      local ix = order[k][2]
      local d = g.dst[ix]
      local put = 0
      local room = left
      local c = g.cap[ix]
      if not c then c = cap(d, g.item) g.cap[ix] = c end
      if c == nil then c = __FEW__ end
      local fh = (not g.fluid) and g.feed and g.feed[ix]
      if fh and #fh > 0 then
        -- the player's own hands feed it: onto what they pick from, a craft's worth or so
        local lim = math.max(c or __FEW__, 2)
        for _, h in pairs(fh) do
          if left - put <= 0 then break end
          put = put + put_on(h, g.item, math.min(left - put, lim - held(h, g.item)))
        end
      elseif g.fluid then
        if c then room = math.min(left, c - d.get_fluid_count(g.item)) end
        if room > 0 then put = d.insert_fluid({name = g.item, amount = room}) end
      else
        local di = into(d)
        if di then
          if c then room = math.min(left, c - di.get_item_count(g.item)) end
          if room > 0 then put = di.insert({name = g.item, count = room}) end
        end
        if put == 0 and d.burner then
          local fi = d.get_fuel_inventory()
          if fi and fi.get_item_count(g.item) < __FEW__ then
            put = fi.insert({name = g.item, count = math.min(left, __FEW__)})
          end
        end
      end
      left = left - put
    end
    return have - left
  end
  -- the machines' and chests' own items first; a free supply then fills what room is left
  local ns = #g.src
  for k = 1, ns do
    local e = g.src[(k + g.turn - 2) % ns + 1]
    local have
    local si, take = nil, nil
    local dix = storage.fkm.drills and storage.fkm.drills[e.unit_number]
    local th = (not g.fluid) and g.take and g.take[(k + g.turn - 2) % ns + 1]
    if th and #th == 0 then th = nil end
    if dix then have, take = dropped(e, g.item)
    elseif th then
      -- the player's own hands empty it: take from where they drop
      have = 0
      for _, h in pairs(th) do have = have + held(h, g.item) end
      take = function(n) for _, h in pairs(th) do if n <= 0 then break end n = n - takeout(h, g.item, n) end end
    elseif g.fluid then have = e.get_fluid_count(g.item)
    else si = outof(e) have = si and si.get_item_count(g.item) or 0 end
    if have > 0 then
      local moved = 0
      if nd > 0 then moved = give(have) end
      local left = have - moved
      for _, ix in pairs(g.sink) do
        if left <= 0 then break end
        local n = left
        if allow[ix] >= 0 then
          n = math.min(n, g.fluid and allow[ix] or math.floor(allow[ix]))
          allow[ix] = allow[ix] - n
        end
        sunk[ix] = sunk[ix] + n
        moved = moved + n
        left = left - n
      end
      if moved > 0 then
        if dix then take(moved) mined[dix] = (mined[dix] or 0) + moved
        elseif th then take(moved)
        elseif g.fluid then e.remove_fluid({name = g.item, amount = moved})
        else si.remove({name = g.item, count = moved}) end
      end
      local u = e.unit_number
      seen[u] = e
      if left > (full(e, g.item) or left) then over[u] = true end
    end
  end
  for _, su in pairs(g.supply) do
    local n = 0
    if nd > 0 then
      local a = sallow[su]
      n = give((a == nil or a < 0) and __PLENTY__ or math.floor(a))
      if a ~= nil and a >= 0 then sallow[su] = a - n end
    end
    gave[su] = (gave[su] or 0) + n
  end
  if #g.supply > 0 and #g.src == 0 and nd == 0 then
    -- supplies with no machine between them and the sinks: the sinks take what the supplies
    -- have (a metered one a second's worth at most), each supply charged in turn
    local avail, total = {}, 0
    for k, su in pairs(g.supply) do
      local a = sallow[su]
      avail[k] = (a == nil or a < 0) and __PLENTY__ or math.floor(a)
      total = total + avail[k]
    end
    local took = 0
    for _, si in pairs(g.sink) do
      if allow[si] >= 0 then
        local n2 = math.min(math.floor(allow[si]), total - took)
        sunk[si] = sunk[si] + n2 allow[si] = allow[si] - n2 took = took + n2
      end
    end
    local left = took
    for k, su in pairs(g.supply) do
      local n = math.min(avail[k], left)
      left = left - n
      gave[su] = (gave[su] or 0) + n
      if sallow[su] ~= nil and sallow[su] >= 0 then sallow[su] = sallow[su] - n end
    end
  elseif #g.supply > 0 and #g.src == 0 then
    for _, si in pairs(g.sink) do
      if allow[si] >= 0 then
        local n2 = math.floor(allow[si]) sunk[si] = sunk[si] + n2 allow[si] = allow[si] - n2
      end
    end
  end
end
-- a machine stands still while its output is over; one the script stopped whose output went
-- down by other means (the design's own inserters took it: a bigger hand under more research
-- empties it between moves) has nothing over and runs again, though no move saw it this time
storage.fkm.off = storage.fkm.off or {}
local off = storage.fkm.off
for u, e in pairs(seen) do
  e.disabled_by_script = over[u] or false
  off[u] = over[u] and e or nil
end
for u, e in pairs(off) do
  if not seen[u] then
    if e.valid then e.disabled_by_script = false end
    off[u] = nil
  end
end
local drill = {}
for _, i in pairs(storage.fkm.drills or {}) do drill[i] = mined[i] or 0 end
rcon.print(helpers.table_to_json({sink = sunk, supply = gave, drill = drill}))
"""

#: every crafting machine's {products_finished, recipe}
_LUA_READ = """
local out = {}
local held = 0
for i, e in pairs(storage.fkm.machines) do
  if e.type == 'lab' then
    out[i] = {0, false, 0, 0}
  else
    local r = e.get_recipe()
    out[i] = {e.products_finished, r and r.name or false, e.bonus_progress or 0,
              e.productivity_bonus or 0}
  end
  local v = e.get_inventory(defines.inventory.crafter_input)
  if v then held = held + v.get_item_count() end
end
local mined = {}
for i, t in pairs(storage.fkm.dtiles or {}) do
  local n = 0
  for _, x in pairs(t) do if x[1].valid then n = n + x[1].amount * x[2] end end
  mined[i] = n
end
rcon.print(helpers.table_to_json({m = out, held = held, d = mined}))
"""
