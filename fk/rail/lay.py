"""fk.rail.lay: the step that lays the track the train nets ask for and stands its signals (RL9-RL12)."""
from __future__ import annotations

# TEST: RL9 RL10 tests/test_rails.py Laying: what is laid, what it keeps off, what it cannot lay
# TEST: RL11 RL12 tests/test_rails.py Laying: which signal stands where, and what stops one

import math
from dataclasses import dataclass

from ..layout.record import net_owner, owner_kind
from ..report import Finding, Result
from . import ports as P
from . import track as T
from .drive import SIGNALS, Ways, keeper, line_ends, pairs
from .route import NoRoute, block_signals, route

CARRIED, LAID, FAILED = "carried", "laid", "failed"
TRAIN = 24          # tiles: three cars
MARGIN = 64         # how far past everything that stands a track may go where no box is stated


@dataclass(frozen=True)
class TrackRec:
    """What the step did for one line of a train net."""
    net: str
    ports: tuple
    state: str                      # carried (rails join its ports already) | laid | failed
    joined: str = ""                # its network, whose pieces are ``~joined/...``
    length: float = 0.0             # of the track laid, in tiles
    wait: bool = False              # a train may wait in it (RL11)
    reason: str = ""


@dataclass(frozen=True)
class Tracked(Result):
    """The layout with its tracks and their signals."""
    layout: object = None
    lines_laid: tuple = ()          # (TrackRec, ...)


class _Lay:
    def __init__(self, design, layout, train, off, cat):
        self.d, self.train, self.cat = design, train, cat
        self.node = node = layout.node
        names = {t.joined for t in design.tracks}
        self.lay = layout.with_entities(remove=[k for k, e in layout.entities.items() if owner_kind(e.owner) == "net"
                                                and e.owner[1:] in names])
        self.ways = Ways(self.lay, cat)
        self.off = frozenset(off)
        self.found, self.count, self.add = [], {}, []
        self.taken = {}                                         # cell -> key, but for rails
        self.rails = set()                                      # the cells of rails
        for key, e in self.lay.entities.items():
            for c in self.lay.cells(cat, e):
                if cat.is_rail(e.name):
                    self.rails.add(c)
                else:
                    self.taken[c] = key
        top = self.lay.area
        self.inside = P.within(top, node) if top is not None else lambda c: True
        # who a train leaves, and who it comes into, at each joint of a port: the innermost
        self.out, self.into = {}, {}
        for p in design.rail_ports.values():
            deep = p.instance.count("/") + 1 if p.instance else 0
            inner = [t for t in design.tracks if t.scope == p.instance and p.path in t.ports]
            self._side(P.leaves(p, node), P.enters(p, node), deep, any(t.wait for t in inner), p.path)
        self.kept = {_cell(T.signal(j, f)) for t in design.tracks for p in t.ports for j in self._joints(p) for f in (False, True)
                     if not f or j.back in self._joints(p)}

    def _joints(self, path):
        p = self.d.rail_ports[path]
        return P.leaves(p, self.node), P.enters(p, self.node)

    def _side(self, leaves, enters, deep, wait, who):
        for at, j in ((self.out, leaves), (self.into, enters)):
            if j not in at or at[j][0] < deep:
                at[j] = deep, wait, who

    def say(self, code, where, msg, t=None, **kw):
        self.found.append(Finding(code, where, msg, t.line if t else None, t.file if t else "", step="lay_tracks", **kw))

    def stand(self, net, name, x, y, d, mark):
        n = self.count[net, mark] = self.count.get((net, mark), -1) + 1
        key = f"{net_owner(net)}/{mark}{n}"
        e = self.lay.entity(key, name, *self.cat.origin_of(name, x, y, d), d)
        self.add.append(e)
        return key

    # -- the track ----------------------------------------------------------------------------------
    def blocked(self, scope):
        """What a track of a line in ``scope`` keeps clear of (RL9)."""
        d, node = self.d, self.node
        out = set(self.taken) | self.rails | self.off | self.kept
        boxes = {i.path: i.area for i in d.instances.values() if i.area is not None}
        for path, area in boxes.items():
            if scope != path and not scope.startswith(path + "/"):
                out |= P.cells_of(area, node)
        own = scope
        while own and own not in boxes:
            own = own.rsplit("/", 1)[0] if "/" in own else ""
        area = boxes[own] if own else self.lay.area
        if area is not None:
            held = P.cells_of(area, node)
        else:
            xs, ys = [c[0] for c in out], [c[1] for c in out]
            x0, x1, y0, y1 = min(xs) - MARGIN, max(xs) + MARGIN, min(ys) - MARGIN, max(ys) + MARGIN
            return frozenset(out | {(x, y) for x in range(x0 - 3, x1 + 4) for y in range(y0 - 3, y1 + 4)
                                    if not (x0 <= x <= x1 and y0 <= y <= y1)})
        ring = {(x + i, y + k) for x, y in held if not {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= held
                for i in range(-3, 4) for k in range(-3, 4)}
        return frozenset(out | (ring - held))

    def line(self, t):
        """RL9, RL10: one line."""
        rec = lambda state, **kw: TrackRec(t.net, t.ports, state, t.joined, **kw)                       # noqa: E731
        keep = keeper(self.d, self.lay, self.cat, t.scope)
        laid = {k for k in self.ways.pieces if k not in self.lay.entities}
        got = [self.ways.drive(a, b, lambda k: k in laid or keep(k))[0] for _p, _q, a, b in pairs(self.d, t, self.node)]
        if all(g is not None for g in got):
            if t.wait and got and min(got) < self.train:
                self.say("track-short", t.net, f"a train may wait on {self.name(t)}, and it is {min(got):.0f} tiles long, "
                         f"shorter than the longest train, {self.train:g} (RL11)", t, warning=True)
            return rec(CARRIED, length=min(got, default=0.0), wait=t.wait)
        at = [line_ends(self.d.rail_ports[p], t.scope, self.node) for p in t.ports]
        if any(j in self.ways.on for on, leave in at for j in (on, leave.back)):
            return rec(FAILED, reason="rails begin at its ports and do not join them")          # the judge says where
        if len(t.ports) > 2:
            why = (f"{len(t.ports)} ports, and no rails join them: a junction is a module, with a rail port for each, "
                   "and the toolkit does not design one (RL10)")
            self.say("no-track", t.net, f"{self.name(t)} has {why}", t,
                     advice="write lines of two ports, or stand a module with the junction between them")
            return rec(FAILED, reason=why)
        if len({len(self.d.rail_ports[p].tracks) for p in t.ports}) > 1:
            why = "one of its ports has one track and the other two"
            self.say("no-track", t.net, f"{self.name(t)}: {why} (RL10)", t,
                     advice="stand a module between them that goes from two tracks to one")
            return rec(FAILED, reason=why)
        (a, a_in), (b_in, b) = at[0], at[1]
        two = len(self.d.rail_ports[t.ports[0]].tracks) == 2
        try:
            r = route((a, a_in.back) if two else a, (b, b_in.back) if two else b, self.blocked(t.scope))
        except NoRoute as err:
            self.say("no-track", t.net, f"no track joins {' and '.join(p.lstrip('.') for p in t.ports)}: {err} (RL10)", t)
            return rec(FAILED, reason=str(err))
        for ps in r.pieces:
            for p in ps:
                self.ways.lay(self.stand(t.joined, p.name, p.x, p.y, p.d, "r"), p)
                self.rails |= T.cells(p)
        long = min(sum(p.length for p in ps) for ps in r.pieces)
        wait = two and long >= self.train
        if t.wait and not wait:
            self.say("track-short", t.net, f"no train can wait on {self.name(t)}: " + (
                f"it is {long:.0f} tiles long, and the longest train {self.train:g}" if two else
                "one track used both ways is never waited on") + " (RL11)", t, warning=True)
        deep = (t.scope.count("/") + 1 if t.scope else 0) + 0.5
        self._side(b, a, deep, wait, self.name(t))
        self._side(a_in, b_in, deep, wait, self.name(t))
        if two:
            self.long.append((t.joined, r))
        return rec(LAID, length=long, wait=wait)

    @staticmethod
    def name(t):
        return f"track {t.net}: " + ", ".join(p.lstrip(".") for p in t.ports)

    # -- its signals --------------------------------------------------------------------------------
    def room(self, at):
        """Why no signal may stand at ``at``, or None (RL3)."""
        x, y, _d = at
        c = _cell(at)
        if c in self.taken:
            return self.taken[c]
        if c in self.off or not self.inside(c):
            return "no ground of the design"
        return next((k for k, p in self.ways.pieces.items() if abs(p.x - x) < 6 and abs(p.y - y) < 6 and T.hits(p, x, y)), None)

    def signal(self, net, at, wait):
        self.taken[_cell(at)] = key = self.stand(net, SIGNALS[not wait], *at, "s")
        self.ways.signals[at] = key

    def signals(self):
        """RL12: at every joint where a train leaves one thing for another."""
        net = {p: t.joined for t in self.d.tracks for p in t.ports}
        nets = {}
        for p, n in net.items():
            for j in self._joints(p):
                nets.setdefault((j.x, j.y, j.h % 8), n)
        need = sorted((j for j in self.out if j in self.into),              # by name: the same however it is turned
                      key=lambda j: (self.out[j][2], self.into[j][2], j))
        done = set()
        for j in need:
            n = nets.get((j.x, j.y, j.h % 8))
            if j in done or n is None:
                continue
            here = [k for k in (self.ways.signal(j), self.ways.signal(j.back)) if k]
            who = f"{self.out[j][2]} and {self.into[j][2]}".replace(" .", " ").lstrip(".")
            if here:
                self.say("track-signal", n, f"{here[0]} stands where {who} meet: the toolkit stands the signals at a rail "
                         "port, by what may be waited in (RL12)", advice="take it out of the module")
                done |= {j, j.back}
                continue
            if j.back in self.out and j.back in self.into:      # used both ways: a pair, on the one side or the other
                tries = [((T.signal(a), a), (T.signal(a.back, facing=True), a.back)) for a in (j, j.back)]
            else:
                tries = [((T.signal(j), j),)]
            done |= {j, j.back} if len(tries) > 1 else {j}
            why = None
            for pair in tries:
                bad = next((self.room(at) for at, _ in pair if self.room(at)), None)
                if bad is None:
                    for at, a in pair:
                        self.signal(n, at, self.into[a][1])
                    break
                why = why or (pair, bad)
            else:
                cells = " and ".join("{},{}".format(*_cell(at)) for at, _ in why[0])
                self.say("track-signal", n, f"no room for the signal where {who} meet, at {cells}: {why[1]} is there (RL12)",
                         advice="leave the cells beside the track free at a rail port")
        for n, r in self.long:
            for i, (js, ps) in enumerate(zip(r.tracks, r.pieces)):
                if i:                                           # the second track is driven the other way
                    js, ps = [j.back for j in reversed(js)], tuple(reversed(ps))
                for j in block_signals(js, ps, lambda c: c not in self.taken and c not in self.off and self.inside(c),
                                       self.ways.pieces.values(), every=float(self.train)):
                    self.signal(n, T.signal(j), True)

    def run(self):
        self.long = []
        lines = sorted(self.d.tracks, key=lambda t: -(t.scope.count("/") + 1 if t.scope else 0))
        recs = [self.line(t) for t in lines if len(t.ports) > 1]
        self.signals()
        lay = self.lay.with_entities(add=self.add)
        lay = lay._replace(nets=tuple(sorted(set(lay.nets) | {e.owner[1:] for e in self.add})))
        laid = [r for r in recs if r.state == LAID]
        said = [f"{len(self.add)} pieces: {len(laid)} of {len(recs)} lines laid, "
                f"{sum(r.state == CARRIED for r in recs)} joined already, {sum(e.name in SIGNALS for e in self.add)} signals"]
        said += [f"  track {r.net}: {', '.join(p.lstrip('.') for p in r.ports)}: {r.state}"
                 + (f", {r.length:.0f} tiles" if r.length else "") + (", a train may wait on it" if r.wait else "")
                 + (f" ({r.reason})" if r.reason else "") for r in recs]
        return Tracked(layout=lay, lines_laid=tuple(recs), findings=tuple(self.found),
                       lines=tuple(said + [f.text() for f in self.found]))


def _cell(at):
    return math.floor(at[0]), math.floor(at[1])


def lay_tracks(design, layout, *, train: float = TRAIN, keep_off=(), catalog=None) -> Tracked:
    """Lay the track that joins the rail ports of each line of a train net where no rails join them yet, and stand
    the signals where rail ports are crossed (RL9-RL12).

    ``train`` is the length of the longest train in tiles: two tracks laid side by side may be waited on when they are
    as long, and get a signal every so many tiles. ``keep_off`` is a set of cells to keep clear of (Z5). A track laid
    before is laid again: it is a function of the design and what stands, and quick. Run it before the belts are routed, so
    that they go round the rails and under them. A design with no train net comes back as it is."""
    if not design.tracks:
        return Tracked(layout=layout)
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    return _Lay(design, layout, train, keep_off, catalog).run()
