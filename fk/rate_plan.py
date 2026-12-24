"""The rate planner (K24, A2, O7): what each machine connection of a design as built carries in
steady state when its output ends take their asks, and so which ``duty=`` to write.

The ratio calculator (``fk.ratio``) sizes a factory from an item and a rate with every machine at
full speed. The rate planner reads a design that is already built: its machines, as many as the
player placed, and the asks of its ends. Asks stop at a machine (a machine port asks its nominal
rate times its ``duty=``, A2), so where a design has more machines than its output ask needs only
the output net is throttled by the ask; the nets upstream are asked at full speed. The planner
says what each of those connections really carries when the factory stands in equilibrium with
its outputs taken at exactly their asks and everything upstream backed up to that: the figure
Lua mode measures (O7), worked out without a game.

**The model** is Lua mode's (``fk.oracle.lua_mode``), so the two can be compared:

- The connections are grouped by joined net and item, and each port read as Lua mode reads it
  (``lua_mode.groups``): a machine or a chest on the port's cells, an end of the world, a belt
  piece's port where nets meet, or a port the script cannot move items for.
- A machine runs at a fraction ``u`` of its nominal speed (``fk.asks.nominal.machine_rates``
  without ``duty=``: its recipe, crafting speed, quality, modules and beacons, and a burner's
  fuel). It takes ``u`` times each ingredient and makes ``u`` times each product. An ingredient
  no net brings is given freely and a product no net takes is emptied (O2), so neither limits it.
- A supply end gives at its written rate, else freely; a sink end takes up to its ask-table
  figure, and one with no figure, or an intermittent one, takes nothing
  (``lua_mode.supply_rate``, ``lua_mode.sink_cap``). A chest that one net fills and another
  empties passes on what it gets (planned as a node that can pass 10^9 a second).
- The demand is worked back from the outputs, consumers before their makers: a group's draw is
  its sinks' rates and its consumers' runs times their needs; a maker runs at what its share of
  the draw on its products asks. A design that cannot give its outputs their asks gives them the
  most it can: every output rises together (as a share of its ask) until one cannot rise
  without a group being drawn past what its drivers can give; that one stays, the others rise
  on. A machine whose products all leave the design (emptied) is an output that rises to full
  speed. A machine held below its speed by a group drawn to the full (a rated supply, or makers
  at full speed) gives no more, and its share of its products moves to the makers beside it.

**The split where the spec is silent** (NOTES, Planner pass 34): a group's draw is shared over
its drivers in proportion to what each can give (a machine its nominal rate, a rated supply its
rate), so drivers that are alike run alike; a source with no rate gives what the bounded drivers
cannot. A consumer gets what it draws. Lua mode moves items first come, so its split between
like drivers or consumers can differ from the planner's even where the totals agree.

**Not counted**: research. The nominal rate (A2) is the machine's speed with its modules and
beacons; a force's recipe-productivity research (steel, plastic, low density structure,
processing unit, rocket fuel and rocket part productivity, +10% a level) is in the game and so
in Lua mode, and not here (NOTES, Planner pass 34).

**Output.** For every machine connection: the planned rate, its nominal (full-speed) rate, and
``duty`` = planned / nominal (1.0 where the machine is the bottleneck). For every end: what it
gives or takes. Per design: each output end that cannot take its ask (``short``: asked, made, by
how much), and the machines at full speed and supplies at their rate upstream of it (the
bottleneck); then the planned rates are the most the design can make. Each recipe's machines and
what they make (Lua mode's per-recipe line). What is not planned is listed with its reason
(``not_planned``), never guessed: a port the script cannot move items for (a pipe: a machine fed
through it is given that ingredient freely, as in Lua mode), an intermittent connection (A6: its
rate is stated and drawn alone), a machine with no rate of its own (a lab: its packs depend on
the research; it is planned as taking nothing), a port whose cells hold more than one machine,
a machine with several products leaving by nets (planned at the largest demand of them; the
game stands it still when one backs up). An output within ``_ROUNDING`` of its ask is not short.
Handled and noted on the row: a sushi net (per item, as Lua mode moves it; its ask is 0, N10), a
written ``duty=`` (the nominal is full speed; the written duty is shown beside the planned one),
a written ``rate=``, a buffer's port (a chest or an end, M34), fluids (as items).

``duty_words`` are the ``duty=`` words to write: one for each connection as the source writes it
(a connection written once in a module stands for each instance; where the instances' duties
differ the word says so and gives their range).
"""
from __future__ import annotations

import importlib
import math
from dataclasses import dataclass

from .asks import nominal as _nominal
from .design.model import CELL, CONSUMER, DRIVER
from .facts import catalog as _catalog
from .report import Finding, Misuse, Result

__all__ = ["RateRow", "MachineRun", "RatePlan", "rate_plan"]

#: below this a figure is nothing; within it two figures are the same
_EPS = 1e-9
#: what a chest items pass through can pass a second (no limit of its own)
_BIG = 1e9
#: sweeps of a loop of nodes before it is said not to have settled
_PASSES = 50
#: an output this close to its ask is not short: the stated rates carry four or five figures, so
#: a design whose supplies are written at what it needs makes its ask less a few millionths
_ROUNDING = 1e-5


@dataclass(frozen=True)
class RateRow:
    """One connection's planned rate, items per second. ``kind``: ``machine``, ``end`` (an end of
    the world or a chest no net fills or empties) or ``chest`` (one items pass through).
    ``nominal`` is the machine's full-speed rate of the row's items (A2, without ``duty=``); for
    an end its ask-table figure. ``duty`` = planned / nominal for a machine row (None for an
    end). ``written_duty``: the ``duty=`` the source wrote, if any. ``note``: what was handled."""
    net: str
    port: str
    role: str
    items: tuple
    kind: str
    machine: str                    # entity key ("" for an end)
    recipe: str
    planned: float
    nominal: float
    duty: float | None = None
    written_duty: float | None = None
    note: str = ""


@dataclass(frozen=True)
class MachineRun:
    """One machine: its run fraction ``u`` of nominal speed and what limits it."""
    key: str
    recipe: str
    u: float
    limit: str                      # "full", "input ITEM", "output ITEM", "no rate"


@dataclass(frozen=True)
class RatePlan(Result):
    design: str = ""
    rows: tuple = ()                # (RateRow, ...), by net then port
    machines: tuple = ()            # (MachineRun, ...)
    recipes: tuple = ()             # ((recipe, machines, ((product, rate), ...)), ...)
    short: tuple = ()               # ((port, asked, made), ...): an output short by design
    bottleneck: tuple = ()          # entity keys at full speed, and supply ports at their rate
    not_planned: tuple = ()         # ((port, why), ...)
    duty_words: tuple = ()          # lines: the duty= words to write
    settled: bool = True
    supplies: tuple = ()             # (port, item, planned/s, cap/s or None)
    demands: tuple = ()              # (port, item, requested/s, planned/s)
    unconnected: tuple = ()          # (machine, freely supplied ingredient, planned/s)

    def depletion(self, stock, refill=None):
        """Seconds until depletion at planned draw, keyed by (port, item). Missing refill is unknown."""
        refill = refill or {}
        result = {}
        for port, item, draw, _ in self.supplies:
            key = port, item
            if key not in stock or key not in refill:
                result[key] = None
                continue
            qty, incoming = stock[key], refill[key]
            if not all(math.isfinite(v) and v >= 0 for v in (qty, incoming)):
                raise Misuse("stock and refill must be finite and nonnegative")
            result[key] = qty / (draw - incoming) if draw > incoming + _EPS else math.inf
        return result

    def of(self, net: str, port: str) -> RateRow | None:
        for r in self.rows:
            if r.net == net and r.port == port:
                return r
        return None

    def made(self, recipe: str) -> dict:
        """What the machines on ``recipe`` make, {product: items per second}."""
        for rec, _n, prods in self.recipes:
            if rec == recipe:
                return dict(prods)
        return {}


def _lua():
    # the module, not the function fk.oracle exports under the same name
    return importlib.import_module("fk.oracle.lua_mode")


def _items_of(row, pd) -> tuple:
    if row.items:
        return tuple(row.items)
    if pd is None:
        return ()
    return tuple(dict.fromkeys(it for lane in pd.items
                               for it in (lane if isinstance(lane, (tuple, list)) else (lane,))))


def rate_plan(design, table=None, *, catalog=None, layout=None, outputs=None,
              terminal_rates=None, refill=None) -> RatePlan:
    """The planned rate of every machine connection of ``design`` in steady state, its outputs
    taken at their asks (K24, O7). ``table``: the design's ask table (default ``asks(design)``);
    ``outputs``: {sink port: rate} in place of the table's figures (to plan a design at the rate
    it makes rather than the rate it asks). terminal_rates maps lab or roboport input ports
    to {item: assumed demand/s}. refill limits external supplies by {(port, item): items/s}.
    Both describe conditional flows. Neither changes the oracle or proves physical delivery."""
    # TEST: K24 a straight chain: every machine at the fraction the output ask needs
    # TEST: K24 an over-built stage: two gear makers asked 1/s share it, duty 1/3 each
    # TEST: K24 a design short by design names its bottleneck and the shortfall
    # TEST: O7 the planned figures match Lua mode's within the tolerance on the corpus
    L = _lua()
    if table is None:
        from .asks.step import asks as _asks
        table = _asks(design, catalog=catalog)
    cat = catalog or _catalog.Catalog.load()
    layout = layout if layout is not None else design.layout
    if layout is None:
        raise Misuse("rate_plan: the design has no layout of its entities")
    outputs = dict(outputs or {})
    node = layout.node or design.root
    terminal_rates = terminal_rates or {}
    refill = refill or {}
    info = {r.port: L._end_of(design, layout, cat, node, r.port) for r in table.rows}
    for p, values in terminal_rates.items():
        key = info.get(p, (None, None))[1]
        rows = [r for r in table.rows if r.port == p]
        expected = {it for r in rows for it in _items_of(r, design.ports.get(p))}
        if (not key or cat.kind(layout.entities[key].name) not in ("lab", "roboport")
                or any(r.role != CONSUMER for r in rows) or not expected
                or set(values) != expected or p in outputs):
            raise Misuse(f"terminal_rates: specify every item of a lab or roboport input once: {p}")
        info[p] = ("end", key, "")
    grps, left = L.groups(design, table, layout=layout, catalog=cat, terminals=terminal_rates)
    sources = {(p, g.item) for g in grps for p in g.supply}
    for pair in refill:
        if pair not in sources:
            raise Misuse(f"refill: no such supply {pair}")
    for v in [*refill.values(), *(v for values in terminal_rates.values() for v in values.values())]:
        if not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise Misuse(f"expected a finite nonnegative rate, got {v!r}")
    by_row = {}
    for r in table.rows:
        by_row.setdefault((r.port, r.role), r)
    conn_of = {}
    for n in design.nets.values():
        for c in n.connections:
            conn_of[(n.path, c.port)] = c

    # -- the machines and what they take and make at full speed (A2, no duty) -----------------
    rates, sides, recipe_of, relays, no_rate = {}, {}, {}, set(), {}
    keys = {k for g in grps for k in (*g.src, *g.dst)}
    for k in sorted(keys):
        ent = layout.entities.get(k)
        if ent is None:
            continue
        typ = cat.kind(ent.name.split("@")[0]) if cat.has_entity(ent.name.split("@")[0]) else ""
        if typ in L.CHEST_TYPES:
            relays.add(k)
            continue
        r = _nominal.machine_rates(layout, ent, cat)
        recipe_of[k] = str(ent.attr("recipe") or "")
        if not r:
            no_rate[k] = (f"a {ent.name} with no rate of its own"
                          + (": a lab's packs depend on the research" if typ == "lab" else "")
                          + "; planned as taking and making nothing")
            continue
        rates[k] = r
        sides[k] = _nominal.machine_sides(layout, ent, cat)     # an item it takes and makes, on each

    # -- the nodes: what each takes and makes through the groups, at full speed ---------------
    # an ingredient no group brings is given freely and a product no group takes is emptied (O2):
    # neither is a node's need or make here
    caps = [[(p, L.supply_rate(by_row.get((p, DRIVER)), design.ports.get(p))) for p in g.supply]
            for g in grps]
    sinks = [[(p, float(outputs[p]) if p in outputs else L.sink_cap(by_row.get((p, CONSUMER))))
              for p in g.sink] for g in grps]
    for gi, g in enumerate(grps):
        for j, (p, cap) in enumerate(caps[gi]):
            if (p, g.item) in refill:
                v = refill[p, g.item]
                caps[gi][j] = (p, min(v, cap) if cap >= 0 else v)
        for j, (p, cap) in enumerate(sinks[gi]):
            if p in terminal_rates:
                sinks[gi][j] = (p, terminal_rates[p][g.item])
    need, make = {}, {}
    for g in grps:
        i = g.item
        for k in g.dst:
            if k in rates and sides[k][0].get(i, 0.0) > _EPS:
                need.setdefault(k, {})[i] = sides[k][0][i]
            elif k in relays:
                need.setdefault(k, {})[i] = _BIG
        for k in g.src:
            if k in rates and sides[k][1].get(i, 0.0) > _EPS:
                make.setdefault(k, {})[i] = sides[k][1][i]
            elif k in relays:
                make.setdefault(k, {})[i] = _BIG
    nodes = sorted(set(rates) | (relays & (set(need) | set(make))))
    for k in nodes:
        need.setdefault(k, {})
        make.setdefault(k, {})
    src_of = {}                                 # node -> the groups it gives into
    for gi, g in enumerate(grps):
        for k in g.src:
            if k in make and g.item in make[k]:
                src_of.setdefault(k, []).append(gi)
    # consumers before their makers: a node is worked out once every node it gives to is
    edges = {k: {d for gi in src_of.get(k, ()) for d in grps[gi].dst if d in need} for k in nodes}
    indeg = {k: 0 for k in nodes}
    for k, ds in edges.items():
        for d in ds:
            indeg[d] += 1
    order, ready = [], sorted(k for k in nodes if not indeg[k])
    while ready:
        k = ready.pop()
        order.append(k)
        for d in sorted(edges[k]):
            indeg[d] -= 1
            if not indeg[d]:
                ready.append(d)
    looped = [k for k in nodes if k not in set(order)]
    order = list(reversed(order)) + looped      # a loop is swept until it stands still
    free_running = [k for k in nodes if not make[k] and k not in relays]

    def backward(target, run, cap):
        """The demand worked back from the outputs: ``target`` {(group, sink port): rate},
        ``run`` {free-running node: fraction} (a node whose products all leave the design runs
        as fast as it is let), ``cap`` {node: the most of its speed it can run}. -> (want,
        took, gave, short): what each node runs at, what each source gives into each group,
        and the groups whose drivers cannot give what is drawn {group: how much is missing}."""
        want = {k: (run.get(k, 0.0) * cap[k] if k in run else 0.0) for k in nodes}
        took, gave, short = {}, {}, {}
        for _sweep in range(_PASSES if looped else 1):
            took, gave, short = {}, {}, {}
            done = set()
            before = dict(want)

            def allocate(gi):
                done.add(gi)
                g = grps[gi]
                i = g.item
                d = sum(target.get((gi, p), 0.0) for p, _c in sinks[gi])
                d += sum(want[k] * need[k][i] for k in g.dst if k in need and i in need[k])
                bounded = [(k, cap[k] * make[k][i]) for k in g.src if k in make and i in make[k]]
                rated = [(p, c) for p, c in caps[gi] if c >= 0]
                free = [p for p, c in caps[gi] if c < 0]
                total = sum(v for _k, v in bounded) + sum(c for _p, c in rated)
                if d <= total * (1 + 1e-12) + 1e-15:
                    f = d / total if total > _EPS else 0.0
                    for k, v in bounded:
                        took[(gi, k)] = took.get((gi, k), 0.0) + v * f
                    for p, c in rated:
                        gave[(gi, p)] = gave.get((gi, p), 0.0) + c * f
                    for p in free:
                        gave[(gi, p)] = gave.get((gi, p), 0.0)
                else:
                    for k, v in bounded:
                        took[(gi, k)] = took.get((gi, k), 0.0) + v
                    for p, c in rated:
                        gave[(gi, p)] = gave.get((gi, p), 0.0) + c
                    if free:
                        for p in free:
                            gave[(gi, p)] = gave.get((gi, p), 0.0) + (d - total) / len(free)
                    else:
                        short[gi] = d - total

            for k in order:
                if not make[k]:
                    continue
                for gi in src_of.get(k, ()):
                    if gi not in done:
                        allocate(gi)
                w = max(took.get((gi, k), 0.0) / make[k][grps[gi].item]
                        for gi in src_of.get(k, ()))
                want[k] = min(w, cap[k]) if k not in relays else w
            for gi in range(len(grps)):
                if gi not in done:
                    allocate(gi)
            if not looped or max((abs(want[k] - before[k]) for k in nodes), default=0) < 1e-13:
                break
        return want, took, gave, short

    # progressive filling: every output rises together until one cannot; that one stays, the
    # others rise on (the most each output can take, the others taking theirs)
    outs_ = [("sink", (gi, p), c) for gi in range(len(grps)) for p, c in sinks[gi] if c > _EPS]
    outs_ += [("run", k, 1.0) for k in free_running]
    cap = {k: 1.0 for k in nodes}

    def fill(cap):
        level = {o[1]: None for o in outs_}             # None: still rising

        def at(lam, extra=None, d=0.0):
            target, run = {}, {}
            for kind, key, c in outs_:
                v = level[key] if level[key] is not None else lam
                if key == extra:
                    v = min(1.0, v + d)
                (target if kind == "sink" else run)[key] = v * c if kind == "sink" else v
            return backward(target, run, cap)

        while any(v is None for v in level.values()):
            if not at(1.0)[3]:
                lam = 1.0
            else:
                lo, hi = 0.0, 1.0
                for _ in range(60):
                    mid = (lo + hi) / 2
                    if at(mid)[3]:
                        hi = mid
                    else:
                        lo = mid
                lam = lo
            stuck = [key for key, v in level.items() if v is None and
                     (lam >= 1.0 or at(lam, key, max(1e-7, lam * 1e-7))[3])]
            if not stuck:                   # none alone is held: they are held together
                stuck = [key for key, v in level.items() if v is None]
            for key in stuck:
                level[key] = lam
        return at(0.0) + (level,)

    settled = True
    for _again in range(len(nodes) + 1):
        want, took, gave, short, level = fill(cap)
        # a node held below its speed by a group that is drawn to the full (a rated supply or
        # machines at full speed) gives no more: its share of what it gives goes to the others
        # beside it (in proportion to what each can give)
        full = set()
        for gi, g in enumerate(grps):
            d = sum(v for (gj, _k), v in took.items() if gj == gi) + \
                sum(v for (gj, _p), v in gave.items() if gj == gi)
            bounded = sum(cap[k] * make[k][g.item] for k in g.src
                          if k in make and g.item in make[k]) + \
                sum(c for _p, c in caps[gi] if c >= 0)
            if not any(c < 0 for _p, c in caps[gi]) and bounded > _EPS and \
                    d >= bounded * (1 - 1e-9):
                full.add(gi)
        held = {k for gi in full for k in grps[gi].dst
                if k in nodes and want[k] < cap[k] * (1 - 1e-9) and k not in relays}
        new = {k: want[k] for k in held if want[k] < cap[k] * (1 - 1e-9)}
        if not new:
            break
        moved = False
        for k, v in new.items():
            sibs = [s for gi in src_of.get(k, ()) for s in grps[gi].src if s != k]
            if sibs:                        # only where another can take its share
                cap[k] = v
                moved = True
        if not moved:
            break
    else:
        settled = False
    u = {k: want[k] for k in rates}
    recv = {}
    for gi, g in enumerate(grps):
        for k in g.dst:
            if k in need and g.item in need[k]:
                recv[(gi, k)] = recv.get((gi, k), 0.0) + want[k] * need[k][g.item]
    got = {}
    for gi in range(len(grps)):
        for p, c in sinks[gi]:
            got[(gi, p)] = level.get((gi, p), 0.0) * c if c > _EPS else 0.0
    outs = {k: set(make[k]) for k in rates if k in make}

    def limit_of(k):
        if u[k] >= 1.0 - 1e-9:
            return "full"
        if cap.get(k, 1.0) < 1.0 - 1e-9 and u[k] >= cap[k] * (1 - 1e-9):
            return "input (held by its supply)"
        return "output"

    machines = tuple(MachineRun(k, recipe_of.get(k, ""), u[k], limit_of(k)) for k in sorted(u)) \
        + tuple(MachineRun(k, recipe_of.get(k, ""), 0.0, "no rate") for k in sorted(no_rate))

    # -- rows -------------------------------------------------------------------------------
    gindex = {}
    for gi, g in enumerate(grps):
        for n in g.nets:
            gindex[(n, g.item)] = gi
    found, not_planned = [], [(p, f"{why}: the script cannot move items for it; a machine fed "
                               "through it is given the item freely, as in Lua mode (O2)")
                              for p, why in left]
    # the rows of each (group, machine): a machine's flow is shared over them by nominal figure
    per = {}
    for r in table.rows:
        kind, key, _why = info[r.port]
        if kind in ("machine", "chest") and key:
            for it in _items_of(r, design.ports.get(r.port)):
                gi = gindex.get((r.net, it))
                if gi is not None:
                    per.setdefault((gi, key, r.role), []).append(r)
    rows, seen_multi, multi = [], set(), set()
    gives = {k for g in grps for k in g.src}
    takes = {k for g in grps for k in g.dst}
    for r in table.rows:
        kind, key, _why = info[r.port]
        if kind not in ("machine", "chest", "end"):
            continue
        net = design.nets.get(r.net)
        conn = conn_of.get((r.net, r.port))
        pd = design.ports.get(r.port)
        items = _items_of(r, pd)
        notes = []
        if net is not None and net.sushi:
            notes.append("sushi: asked 0, joining only (N10)")
        if pd is not None and design.buffer_of(r.port):
            notes.append("a buffer's port (M34)")
        if conn is not None and conn.rate is not None:
            notes.append(f"rate={conn.rate:g} written")
        if r.intermittent:
            not_planned.append((r.port, "intermittent (A6): its rate is stated and drawn alone, "
                                "outside the steady state"))
            continue
        if kind == "machine" and key in no_rate:
            not_planned.append((r.port, no_rate[key]))
            continue
        if kind == "machine" and pd is not None and pd.kind == CELL and r.port not in seen_multi:
            seen_multi.add(r.port)
            v = design.resolved(r.port)
            if v is not None:
                v = v.in_(node)
                held = set()
                for c in v.cells(node):
                    e = layout.at(cat, c)
                    if e is not None and _nominal.is_machine(e.name, cat):
                        held.add(e.key)
                if len(held) > 1:
                    not_planned.append((r.port, f"its cells hold {len(held)} machines; Lua mode "
                                        f"and the planner read only {key}"))
                    continue
        if kind == "machine" or (kind == "chest" and key in relays and key in gives
                                 and key in takes):
            planned = nominal_ = 0.0
            for it in items:
                gi = gindex.get((r.net, it))
                if gi is None:
                    continue
                mates = per.get((gi, key, r.role), [r])
                share = 1.0 / max(1, len(mates))
                if key in rates:
                    full = sides[key][r.role != CONSUMER].get(it, 0.0)
                    nominal_ += full * share
                bucket = recv if r.role == CONSUMER else took
                planned += bucket.get((gi, key), 0.0) * share
            if key in rates:
                if conn is not None and conn.duty is not None:
                    notes.append(f"duty={conn.duty:g} written")
                if len(outs.get(key, ())) > 1:
                    notes.append("several products: planned at its largest demand")
                    if key not in multi:
                        multi.add(key)
                        not_planned.append((key, "several of its products leave by nets: it is "
                                            "planned at the largest demand of them; in the "
                                            "game it stands still when one backs up, so the "
                                            "others' figures are not planned"))
                rows.append(RateRow(r.net, r.port, r.role, items, "machine", key,
                                    recipe_of.get(key, ""), planned, nominal_,
                                    planned / nominal_ if nominal_ > _EPS else None,
                                    conn.duty if conn is not None else None, "; ".join(notes)))
            else:
                notes.append("a chest items pass through")
                rows.append(RateRow(r.net, r.port, r.role, items, "chest", key, "", planned,
                                    r.figure, None, None, "; ".join(notes)))
            continue
        # an end of the world, or a chest no net fills or empties
        planned = 0.0
        for it in items:
            gi = gindex.get((r.net, it))
            if gi is None:
                continue
            planned += (got if r.role == CONSUMER else gave).get((gi, r.port), 0.0)
        figure = float(outputs[r.port]) if (r.role == CONSUMER and r.port in outputs) \
            else r.figure
        if r.port in terminal_rates:
            figure = sum(terminal_rates[r.port][it] for it in items)
            notes.append("declared terminal demand, no physical delivery check")
        elif r.role == DRIVER:
            notes.append("external supply assumed, stock not modelled")
        if len(items) > 1:
            notes.append("combined rate, check item split and lane delivery")
        rows.append(RateRow(r.net, r.port, r.role, items, "end", key or "", "", planned,
                            figure, None, None, "; ".join(notes)))

    # -- short by design and the bottleneck ---------------------------------------------------
    short = []
    for gi, g in enumerate(grps):
        for p, c in sinks[gi]:
            if c > _EPS:
                made = got.get((gi, p), 0.0)
                if made < c * (1 - _ROUNDING):
                    short.append((p, c, made))
    merged = {}
    for p, c, m in short:
        a, b = merged.get(p, (0.0, 0.0))
        merged[p] = (a + c, b + m)
    short = [(p, a, b) for p, (a, b) in sorted(merged.items())]
    bottleneck = []
    if short:
        todo = [gi for gi, g in enumerate(grps) if any(p in merged for p in g.sink)]
        done = set()
        while todo:
            gi = todo.pop()
            if gi in done:
                continue
            done.add(gi)
            g = grps[gi]
            for p, c in caps[gi]:
                if c >= 0 and gave.get((gi, p), 0.0) >= c * (1 - 1e-6) and p not in bottleneck:
                    bottleneck.append(p)
            for k in g.src:
                if k in u and u[k] >= 1 - 1e-9 and k not in bottleneck:
                    bottleneck.append(k)
                for gj, h in enumerate(grps):
                    if k in h.dst and gj not in done:
                        todo.append(gj)
        for p, a, b in short:
            found.append(Finding("short-by-design", p, f"{p} asks {a:.4g}/s; the design makes "
                                 f"{b:.4g}/s at most ({100 * b / a:.1f}%, short by {a - b:.4g}/s)",
                                 step="rate_plan", warning=True))
    if not settled:
        found.append(Finding("not-settled", design.name, f"the planner's passes did not settle in "
                             f"{_PASSES}: the figures are the last pass's", step="rate_plan",
                             warning=True))

    # -- recipes ------------------------------------------------------------------------------
    by_recipe = {}
    for k, uk in u.items():
        rec = recipe_of.get(k, "") or layout.entities[k].name
        d = by_recipe.setdefault(rec, [0, {}])
        d[0] += 1
        for it, v in rates[k].items():
            if v > _EPS:
                d[1][it] = d[1].get(it, 0.0) + uk * v
    recipes = tuple((rec, n, tuple(sorted(prods.items())))
                    for rec, (n, prods) in sorted(by_recipe.items()))

    # -- the duty= words ------------------------------------------------------------------------
    words = {}
    for row in rows:
        if row.kind != "machine" or row.duty is None:
            continue
        conn = conn_of.get((row.net, row.port))
        net = design.nets.get(row.net)
        scope = (net.scope + "/") if net is not None and net.scope else ""
        local_net = row.net[len(scope):] if row.net.startswith(scope) else row.net
        local_port = row.port[len(scope):] if row.port.startswith(scope) else row.port
        k = (conn.line if conn is not None else 0, _generic(local_net), _generic(local_port))
        words.setdefault(k, []).append(row.duty)
    duty_words = []
    for (line, n, p), ds in sorted(words.items()):
        lo, hi = min(ds), max(ds)
        if lo >= 1 - 1e-6:
            continue
        where = f"line {line}: net {n}: {p}"
        if hi - lo <= 1e-3:
            duty_words.append(f"{where} duty={_round(lo)}" + (f" ({len(ds)} instances)"
                                                              if len(ds) > 1 else ""))
        else:
            duty_words.append(f"{where}: the {len(ds)} instances differ, duty from {_round(lo)} "
                              f"to {_round(hi)} (a parameter of the module, or the least)")

    lines = [f"rate plan of {design.name or 'the design'}: "
             + ("settled" if settled else "not settled")]
    for p, a, b in short:
        lines.append(f"short by design: {p} asks {a:.4g}/s, makes {b:.4g}/s at most "
                     f"({100 * b / a:.1f}%); bottleneck: {', '.join(bottleneck) or '-'}")
    lines.append(f"{'net':24} {'role':8} {'port':36} {'planned':>9} {'nominal':>9} {'duty':>6}")
    for row in rows:
        lines.append(f"{row.net:24} {row.role:8} {row.port:36} {row.planned:9.4f} "
                     f"{row.nominal:9.4f} "
                     + (f"{row.duty:6.3f}" if row.duty is not None else f"{'-':>6}")
                     + (f"  {row.note}" if row.note else ""))
    for rec, n, prods in recipes:
        lines.append(f"  {rec}: {n} machines make "
                     + ", ".join(f"{it} {v:.3f}/s" for it, v in prods))
    for p, why in not_planned:
        lines.append(f"  not planned: {p}: {why}")
    if duty_words:
        lines.append("duty= to write:")
        lines += [f"  {w}" for w in duty_words]
    supplies = tuple((p, g.item, gave.get((i, p), 0.0), c if c >= 0 else None)
                     for i, g in enumerate(grps) for p, c in caps[i])
    demands = tuple((p, g.item, c, got.get((i, p), 0.0))
                    for i, g in enumerate(grps) for p, c in sinks[i])
    unconnected = tuple((k, item, -value * u[k]) for k in sorted(rates)
                        for item, value in sorted(rates[k].items())
                        if value < -_EPS and item not in need[k] and u[k] > _EPS)
    for k, item, amount in unconnected:
        lines.append(f"  assumed input: {k} needs {amount:.4g}/s {item} outside the model")
    for p, item, draw, bound in supplies:
        if (p, item) in refill:
            lines.append(f"  {p} {item}: draw {draw:.4g}/s, capped at {bound:.4g}/s with refill")
    return RatePlan(design=design.name, unconnected=unconnected, supplies=supplies, demands=demands,
                    rows=tuple(sorted(rows, key=lambda x: (x.net, x.port))),
                    machines=machines, recipes=recipes, short=tuple(short),
                    bottleneck=tuple(bottleneck), not_planned=tuple(not_planned),
                    duty_words=tuple(duty_words), settled=settled, findings=tuple(found),
                    lines=tuple(lines))


def _generic(path: str) -> str:
    """A path with its Stack indexes as written once: ``s1/0/a`` -> ``s1/*/a``."""
    return "/".join("*" if part.isdigit() else part for part in path.split("/"))


def _round(d: float) -> str:
    return f"{d:.4f}".rstrip("0").rstrip(".") if d > 0 else "0"


# TEST: K24 every machine connection has a planned figure, a nominal and a duty, or is listed
#       as not planned with its reason
