"""fkcore.m2m: flow above one belt, measured and widened (the finish, W14).

Rory, 2026-10-31: no trunk rule and no pinch point. The constraints are lane reach (every
producer reaches every consumer), capacity and the ground; the objective is belt cost. Until the
finish this module was a router of its own (``route --m2m``: a hub without side-loads by the
tree search, then augmenting runs by steiner's A*). Its search is gone. A net is laid by the lane
search like any other, and where the unit judge finds it short at a lane, a belt or a splitter
half, a library function since 12-08 (the router's width rung, which called it, went with the
climb; a script may call it)
widens it here:

1. **Measure** (``Measure``): the max-flow over the net's carriers on the lane graph
   (``fkcore.maxflow``, ``lanes=True``: no side-load is assumed, a splitter keeps the lanes)
   against the demand, with the two sides of the cut where it binds; and the net as the game
   runs it (``fkcore.throughput``: a splitter splits evenly until an output backs up, a lane
   serves its first inserters first), with the drivers held back and the consumers short.
2. **Augment** (``augment``) while it falls short: one more run by the lane search
   (``lanesearch._augment``: one leg from every start at once to the nearest end) from the
   source side of the cut to its sink side, on the left lane and on the right, the cheaper
   laid. A start is a split of a straight belt upstream of the cut or a new drop from a driver
   with supply left; an end is a merge splitter into a straight belt downstream, a side-load
   onto a lane nothing feeds, or a new tap. The splitter a run leaves by gets the output
   priority on the run's side. A run is kept only when the measure rises (the max-flow first;
   once that is met, what the consumers get by the game's rules); one that raises nothing is
   taken up and its start banned. Adding runs never removes a path, so reach still holds.

Whether the widened net is kept is its caller's to say (the net's rate
rises and no other net falls below its ask). ``report`` is the ``MAXFLOW`` line of a net that
was widened. Out: an exact balance (a real network can deliver a few percent less than its
max-flow; the line says both). Pure, stdlib only, deterministic.
"""
from __future__ import annotations

import math

from fk import config

from . import centres as fkpmod
from . import lanes as lanesmod
from . import maxflow as mfmod
from . import throughput as tp

__all__ = ["spec_of", "Net", "Measure", "augment", "report"]

_RUNS = 24         # runs added at most, or _RUNS_A_LANE a lane of the demand where that is more
_RUNS_A_LANE = 5   # (2.1.23: a 64/s net took 33 runs; each adds a driver's worth or a lane)
_BANS = 12         # runs passed over (they raised no flow) at most
_BELT_NAMES = ("transport-belt", "underground-belt", "splitter")
_ITEM = "item"     # the one item of the net, for the game's rules (its lanes don't tell items apart)
_LETTER = {"transport-belt": "b", "underground-belt": "u", "splitter": "s"}


# -- the spec: what a net carries, per end -------------------------------------------------------
def spec_of(flat, cat, fn, job, lane):
    """{"supply", "take", "demand"} of a net with drivers and consumers: per driver end what it
    puts on (a machine's key, or ("start", tile) for a belt end), per consumer end what it
    takes (a machine's key, or ("goal", tile): one lane), and the demand."""
    from . import route as rt
    from .lanes import inserter_rate
    supply, take = {}, {}
    for entry, path in job.drv:
        key = entry[0] if isinstance(entry[0], str) else ("start", tuple(entry[0]))
        supply[key] = supply.get(key, 0.0) + rt._driver_rate(flat, fn, entry, path)
    for key, _rect in job.taps:
        m = flat.machines.get(key)
        r = inserter_rate("fast-inserter")
        if m is not None:
            mine = [m.needs[i] for i in fn.items if i in m.needs]
            if mine:
                r = sum(mine)
            elif m.drain is not None:
                r = m.drain
            elif m.extra.get("port"):
                r = lane
        take[key] = take.get(key, 0.0) + r
    for tile, _h in job.goals:
        take[("goal", tuple(tile))] = lane
    demand = min(sum(supply.values()), sum(take.values()), rt._flow(flat, fn))
    return {"supply": supply, "take": take, "demand": demand}


# -- the net as laid ------------------------------------------------------------------------------
class Net:
    """A net's carriers by key (``laid``: its .fkp entities), with the runs added to them: a
    new carrier gets the next free key of its letter (``~net/b12``), a belt a run turns into a
    splitter gives its key up."""

    def __init__(self, cat, net, laid):
        self.cat, self.net = cat, net
        self.items = {e.key: e for e in laid}
        #: which state of the net this is (``Measure`` keeps what it solved of each)
        self.version, self._versions = 0, 0
        self.count = {}
        for key in self.items:
            tail = key.rsplit("/", 1)[-1]
            if tail[:1].isalpha() and tail[1:].isdigit():
                self.count[tail[0]] = max(self.count.get(tail[0], 0), int(tail[1:]) + 1)

    def snap(self):
        return dict(self.items), dict(self.count), self.version

    def restore(self, was):
        self.items, self.count, self.version = dict(was[0]), dict(was[1]), was[2]

    def add(self, p):
        """Plan entity ``p`` (steiner's dict) as a carrier of the net -> its key."""
        letter = _LETTER.get(p["name"], "i")
        n = self.count.get(letter, 0)
        self.count[letter] = n + 1
        key = f"~{self.net}/{letter}{n}"
        attrs = {"net": self.net}
        if p.get("belt_to_ground_type"):
            attrs["ug"] = "in" if p["belt_to_ground_type"] == "input" else "out"
        if p.get("config"):
            attrs["config"] = p["config"]
        for k in ("pick", "drop"):
            if p.get(k):
                attrs[k] = p[k]
        self.items[key] = fkpmod.Entity(key, p["name"], _clean(p["x"]), _clean(p["y"]),
                                        int(p.get("direction") or 0), attrs)
        return key

    def lay(self, found):
        """A run ``lanesearch._augment`` found, laid: its entities added, the belts it splits
        or merges at swapped for its splitters."""
        adds, swaps = found[0], found[1]
        self._versions += 1
        self.version = self._versions
        for i, p in swaps:
            self.items.pop(i)
            self.add(p)
        for p in adds:
            self.add(p)

    def entities(self):
        return list(self.items.values())

    def belts(self):
        """[(key, tile, heading 0-3, kind)] for ``lanesearch._augment``: the yellow belts (a
        run splits and merges at what the router lays; a belt of a faster tier is no start and
        no end), the underground ends and the splitters (a row a half)."""
        out = []
        for key, e in self.items.items():
            if not self.cat.has_entity(e.name):
                continue
            kind = self.cat.kind(e.name)
            if kind == "underground-belt":
                kind = "ug_in" if e.attrs.get("ug") == "in" else "ug_out"
            elif kind == "transport-belt":
                kind = "belt" if e.name == "transport-belt" else "tier"
            elif kind != "splitter":
                continue
            for t in sorted(fkpmod.tiles_of(self.cat, e)):
                out.append((key, t, int(e.dir or 0) // 4 % 4, kind))
        return out

    def at(self):
        """{tile: key} of every tile the net takes."""
        out = {}
        for key, e in self.items.items():
            for t in fkpmod.tiles_of(self.cat, e):
                out[t] = key
        return out


def _clean(v):
    return int(v) if float(v).is_integer() else v



# -- the measure ----------------------------------------------------------------------------------
class Measure:
    """What a net carries as it is laid: ``spec`` (``spec_of``), ``machines`` the entities of
    its driver and consumer machines, ``drivers`` and ``consumers`` their keys."""

    def __init__(self, cat, spec, machines, drivers, consumers):
        self.cat, self.spec, self.machines = cat, spec, list(machines)
        self.drivers, self.consumers = list(drivers), list(consumers)
        self._memo = {}

    def _once(self, net, what, make):
        """``make()`` once a state of ``net`` (``Net.version``): a run tried and taken up
        again leaves the net as it was, and the loop asks the same of it several times."""
        key = (id(net), net.version, what)
        if key not in self._memo:
            if len(self._memo) > 64:
                self._memo.clear()
            self._memo[key] = make()
        return self._memo[key]

    def graph(self, net):
        return self._once(net, "lg", lambda: lanesmod.build(net.entities() + self.machines,
                                                            self.cat))

    def _keyed(self, net, table):
        at = net.at()
        out = {}
        for k, r in table.items():
            key = at[k[1]] if isinstance(k, tuple) and k[1] in at else k
            out[key] = out.get(key, 0.0) + r
        return out

    def flow(self, net, unbounded=False):
        """The max-flow of ``net`` (a ``Net``) on its lanes (``maxflow.Flow``)."""
        return self._once(net, ("flow", unbounded), lambda: mfmod.solve(
            net.entities() + self.machines, self.cat, self._keyed(net, self.spec["supply"]),
            self._keyed(net, self.spec["take"]), demand=self.spec["demand"],
            unbounded=unbounded, lanes=True))

    def played(self, net):
        """The net under the game's rules (``fkcore.throughput``: a splitter splits evenly,
        what an output can't take backs up): (items/s its consumers get, the ``_Played``
        sides)."""
        return self._once(net, "played", lambda: self._played(net))

    def _played(self, net):
        lg = self.graph(net)
        at = net.at()

        def nodes(k):
            if isinstance(k, tuple):
                if k[1] not in at:
                    return []
                return [(at[k[1]], "L"), (at[k[1]], "R")]
            return [(k, "")]

        supply, demand = {}, {}
        for table, out in ((self.spec["supply"], supply), (self.spec["take"], demand)):
            for k, r in table.items():
                ns = [v for v in nodes(k) if v in lg.nodes]
                for v in ns:
                    out[v] = {_ITEM: out.get(v, {}).get(_ITEM, 0.0) + r / len(ns)}
        res = tp.solve(lg, supply=supply, demand=demand)
        got = sum(res.delivered.get(v, {}).get(_ITEM, 0.0) for v in demand)
        return min(got, self.spec["demand"]), _Played(lg, res, supply, demand)

    def cut(self, net, f, lane):
        """``lanesearch.Cut`` on ``lane`` from the sides of ``f`` (a max-flow, or the
        ``_Played`` sides of a net short under the game's rules)."""
        from .lanesearch import Cut
        fed = self._once(net, "fed", lambda: _fed(self.graph(net)))
        return Cut(up={v for v, s in f.lane_S if s == 0 and v[1] == lane},
                   down={v for v, s in f.lane_T if s == 1 and v[1] == lane},
                   side={v for v, s in f.lane_T if s == 0}, fed=fed,
                   spare={k for k, s in f.S if s == 1 and k in self.drivers},
                   want={k for k, s in f.T if s == 0 and k in self.consumers})


def _fed(lg):
    """The lane graph's lane nodes some inserter drops reach (the lanes that carry anything)."""
    todo = [e.dst for e in lg.edges() if e.via == "drop"]
    seen = set(todo)
    while todo:
        for e in lg.out.get(todo.pop(), ()):
            if e.via != "pickup" and e.dst not in seen:
                seen.add(e.dst)
                todo.append(e.dst)
    return seen



class _Played:
    """The two sides of a net short under the game's rules, shaped as a max-flow's (``Flow``) for
    ``Measure.cut``: the source side is the drivers held back (what they offer backs up) and the
    lanes they put on; the sink side the consumers short of what they ask and the lanes with room
    that reach one."""

    def __init__(self, lg, res, supply, demand):
        blocked = [v for v, t in supply.items()
                   if res.supplied.get(v, {}).get(_ITEM, 0.0) < t[_ITEM] - 1e-6]
        starved = [v for v, t in demand.items()
                   if res.delivered.get(v, {}).get(_ITEM, 0.0) < t[_ITEM] - 1e-6]
        self.S = {(v[0], 1) for v in blocked}
        self.T = {(v[0], 0) for v in starved}
        # the sink side: what reaches a consumer short through nodes with room all the way
        down = _reach(lg, starved, back=True, room=lambda v: res.load(v) < 1 - 1e-6)
        # the source side: what the drivers held back put on, up to where it binds (at capacity
        # while more is asked of it)
        binds = [v for v in lg.nodes if res.binds(v)]
        up = (_reach(lg, blocked) & _reach(lg, binds, back=True)) - down
        lane = {v for v in lg.nodes if lg.nodes[v].kind == "lane"}
        self.lane_S = {(v, s) for v in up & lane for s in (0, 1)}
        self.lane_T = {(v, s) for v in down & lane for s in (0, 1)}


def _reach(lg, start, back=False, room=None):
    """The nodes reached from ``start`` along the lane graph (against it with ``back``), not
    through a machine, and only through nodes ``room`` passes."""
    seen, todo = set(start), list(start)
    while todo:
        v = todo.pop()
        for e in (lg.inn if back else lg.out).get(v, ()):
            w = e.src if back else e.dst
            if w not in seen and lg.nodes[w].kind != "machine" and (room is None or room(w)):
                seen.add(w)
                todo.append(w)
    return seen


# -- the augment loop -----------------------------------------------------------------------------
def augment(cat, name, laid, measure, grid_of, sources, taps, hands, costs=None, limit=60000,
            belts=None, clear=()):
    """Widen net ``name``: runs added to its carriers ``laid`` while
    its measure rises (the module's doc). ``measure``: its ``Measure``; ``grid_of(entities)``:
    the ground a run is searched on, the net's carriers as given on it; ``sources`` and
    ``taps`` {machine key: rect}; ``hands``: the inserters a run's drop (the first) and tap
    may use; ``costs``: the lane search's prices; ``belts``: the widest the net may get, in
    belts across its narrowest cut (a fixed ``width``), or None; ``clear``: the tiles other
    nets' belts stand on (a tapped run points into none).

    -> (entities, text, info): the net's carriers with the runs (``laid`` itself when no run
    was kept), what was done in words, and {"runs", "flow": (before, after, demand),
    "played": (before, after), "belts": across the narrowest cut, "why": what stopped it}."""
    from . import lanesearch as ls
    net = Net(cat, name, laid)
    demand = measure.spec["demand"]
    before = measure.flow(net)
    cap = max(_RUNS, _RUNS_A_LANE * math.ceil(demand / max(before.lane, 1e-9)))
    runs, why, winding = 0, None, False

    def wide():
        u = measure.flow(net, unbounded=True)
        return u.value / (2 * u.lane) if u.lane and u.value != float("inf") else 0.0

    def full():
        return belts is not None and wide() >= belts - 1e-6

    def search(f, banned):
        grid = grid_of(net.entities())
        rows = net.belts()
        best, said = None, None
        for ln in ("L", "R"):
            got, w = ls._augment(grid, rows, measure.cut(net, f, ln), ln, sources, taps, hands,
                                 costs, None, limit, banned, clear, winding)
            if got is not None and (best is None or got[2] < best[2] - 1e-9):
                best = got
            said = said or w
        return best, (None if best is not None else said)

    def grow(value, sides, cap_runs):
        """Runs added while ``value()`` rises; -> why it stopped, or None when it is met."""
        nonlocal runs
        banned, bans = set(), 0
        while runs < cap_runs:
            f = sides()
            if f is None:
                return None
            if full():
                return (f"the width allowed is reached ({belts} belt{'s' if belts != 1 else ''} "
                        "across)")
            found, w = search(f, banned)
            if found is None:
                return w
            was, v0 = net.snap(), value()
            net.lay(found)
            if value() <= v0 + 1e-6:
                net.restore(was)
                banned.add(found[3])              # its start: search again without it
                bans += 1
                if bans > _BANS:
                    return "a run that raises the flow was not found"
                continue
            banned.clear()
            runs += 1
        return "the run cap"

    def flow_sides():
        f = measure.flow(net)
        return None if f.met else f

    def played_sides():
        got, sides = measure.played(net)
        return None if config.met(demand, got) or not measure.flow(net).met else sides

    first = measure.played(net)[0]
    for winding in (False, True):
        # the ends on straight belts first; the ends where the net winds only once those
        # raise nothing more (``lanesearch._augment``)
        why = grow(lambda: measure.flow(net).value, flow_sides, cap)
        # under the game's rules: a splitter splits evenly until an output backs up, so the
        # max-flow can be met while the drivers back up behind a run that takes more than its
        # share; add runs from the drivers held back to the consumers short while that raises
        # what they get
        why2 = grow(lambda: measure.played(net)[0], played_sides, 2 * cap)
        if measure.flow(net).met and config.met(demand, measure.played(net)[0]):
            break
    after, played = measure.flow(net), measure.played(net)[0]
    why = why if not after.met else (why2 if not config.met(demand, played) else None)
    text = (f"{runs} run{'s' if runs != 1 else ''} added, max-flow {_num(before.value)} -> "
            f"{_num(after.value)} of {_num(after.demand)}/s, by the game's rules {_num(first)} "
            f"-> {_num(played)}" + (f"; stopped: {why}" if why else ""))
    info = {"runs": runs, "flow": (before.value, after.value, after.demand),
            "played": (first, played), "belts": wide(), "why": why}
    return (net.entities() if runs else list(laid)), text, info


def report(cat, job, spec, laid, ents):
    """The ``MAXFLOW`` line of a widened net as laid (``spec``: its ``spec_of``; ``laid``: its
    carriers; ``ents``: the layout) -> (line, why it falls short or None)."""
    keys = {k for k, _r in list(job.sources) + list(job.taps)}
    machines = [e for e in ents if e.key in keys]
    at = {}
    for e in laid:
        if e.name in _BELT_NAMES:
            for t in fkpmod.tiles_of(cat, e):
                at[t] = e.key

    def keyed(table):
        out = {}
        for k, r in table.items():
            key = at.get(k[1], k) if isinstance(k, tuple) else k
            out[key] = out.get(key, 0.0) + r
        return out

    supply, take = keyed(spec["supply"]), keyed(spec["take"])
    both = True
    f = mfmod.solve(list(laid) + machines, cat, supply, take, demand=spec["demand"], lanes=both)
    u = mfmod.solve(list(laid) + machines, cat, supply, take, unbounded=True, lanes=both)
    lanes = u.value / u.lane if u.lane and u.value != float("inf") else 0.0
    text = (f"MAXFLOW   {job.net}: {_num(f.value)} of {_num(f.demand)}/s, the narrowest cut "
            f"{lanes:g} lane{'s' if lanes != 1 else ''}")
    short = None
    if not f.met:
        short = (f"its laid carriers move {_num(f.value)} of the {_num(f.demand)}/s its drivers "
                 f"and consumers ask, short {_num(f.short)}/s; the cut binds at "
                 + ", ".join(f.cut[:6]) + (" ..." if len(f.cut) > 6 else ""))
        text += f"; short {_num(f.short)}/s at " + ", ".join(f.cut[:4]) + \
            (" ..." if len(f.cut) > 4 else "")
    return text, short


def _num(v):
    return f"{v:.1f}" if v != float("inf") else "inf"
