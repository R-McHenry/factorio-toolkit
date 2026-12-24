"""fk.rail.lay: the step that lays the track the train nets ask for and stands its signals (RL9-RL12, RL15)."""
from __future__ import annotations

# TEST: RL9 RL10 tests/test_rails.py Laying: what is laid, what it keeps off, what it cannot lay
# TEST: RL10 RL15 tests/test_rails.py Junctions, InnerSignals: a module of three ports or more, and what stands in it
# TEST: RL11 RL12 tests/test_rails.py Laying: which signal stands where, and what stops one

import functools
import math
import re
from dataclasses import dataclass

from ..layout.record import net_owner, owner_kind
from ..report import Finding, Result
from . import ports as P
from . import track as T
from .drive import SIGNALS, Ways, keeper, line_ends, pairs
from .junction import Way, design as design_junction
from .route import NoRoute, block_signals, route
from .signals import Yard, axis, inner

CARRIED, LAID, FAILED = "carried", "laid", "failed"
TRAIN = 24          # tiles: three cars
TURN = 13           # tiles: what the shortest quarter turn takes, each way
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
    text: str = ""                  # the line as it was written, with whole paths


@dataclass(frozen=True)
class JunctionRec:
    """A module whose ways meet, and what its signals make of it (RL15)."""
    module: str                     # the instance
    ways: int
    pairs: int                      # pairs of ways that can be driven at once
    most: int                       # the pairs that share no rail and nowhere overlap: no signals could give more
    signals: int                    # the chain signals the step stood inside
    laid: bool = False              # the step designed its track (RL10)


@dataclass(frozen=True)
class Tracked(Result):
    """The layout with its tracks and their signals."""
    layout: object = None
    lines_laid: tuple = ()          # (TrackRec, ...)
    junctions: tuple = ()           # (JunctionRec, ...)


class _Lay:
    def __init__(self, design, layout, train, off, cat):
        self.d, self.train, self.cat = design, train, cat
        self.node = node = layout.node
        names = {t.joined for t in design.tracks}
        self.lay = layout.with_entities(remove=[k for k, e in layout.entities.items() if owner_kind(e.owner) == "net"
                                                and e.owner[1:] in names])
        self.ways = Ways(self.lay, cat)
        self.off = frozenset(off)
        self.found, self.count, self.add, self.new = [], {}, [], {}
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
        self.kept = {_cell(T.signal(j, f)) for t in design.tracks for p in t.ports if not design.rail_ports[p].stop
                     for j in self._joints(p) for f in (False, True) if not f or j.back in self._joints(p)}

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
        self.new[key] = e
        return key

    def keep(self, scope):
        """``keeper`` with what the step has laid itself."""
        stood = keeper(self.d, self.lay, self.cat, scope)
        area = self.d.instances[scope].area if scope else None
        inside = P.within(area, self.node) if area is not None else lambda c: True
        return lambda k: stood(k) if k not in self.new else all(inside(c) for c in self.lay.cells(self.cat, self.new[k]))

    # -- the track ----------------------------------------------------------------------------------
    @functools.cached_property
    def boxes(self):
        """{instance: (the cells of its stated box, their bounds)}, each looked up once."""
        out = {}
        for i in self.d.instances.values():
            if i.area is not None:
                cells = P.cells_of(i.area, self.node)
                xs, ys = [c[0] for c in cells], [c[1] for c in cells]
                out[i.path] = cells, (min(xs), min(ys), max(xs), max(ys))
        return out

    def blocked(self, scope):
        """What a track of a line in ``scope`` keeps clear of (RL9). In a stated box that is looked up on the box and 3 cells
        round it, which are shut: no track gets further."""
        own = scope
        while own and own not in self.boxes:
            own = own.rsplit("/", 1)[0] if "/" in own else ""
        others = [v for path, v in self.boxes.items() if scope != path and not scope.startswith(path + "/")]
        held = self.boxes[own][0] if own else P.cells_of(self.lay.area, self.node) if self.lay.area is not None else None
        if held is None:
            out = set(self.taken) | self.rails | self.off | self.kept
            for cells, _bounds in others:
                out |= cells
            xs, ys = [c[0] for c in out], [c[1] for c in out]
            x0, x1, y0, y1 = min(xs) - MARGIN, max(xs) + MARGIN, min(ys) - MARGIN, max(ys) + MARGIN
            return frozenset(out | {(x, y) for x in range(x0 - 3, x1 + 4) for y in range(y0 - 3, y1 + 4)
                                    if not (x0 <= x <= x1 and y0 <= y <= y1)})
        ring = {(x + i, y + k) for x, y in held if not {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= held
                for i in range(-3, 4) for k in range(-3, 4)}
        near = held | ring
        out = {c for c in near if c in self.taken or c in self.rails or c in self.off or c in self.kept} | (ring - held)
        xs, ys = [c[0] for c in near], [c[1] for c in near]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for cells, (a0, b0, a1, b1) in others:
            if a0 <= x1 and a1 >= x0 and b0 <= y1 and b1 >= y0:
                out |= cells & near
        return frozenset(out)

    def line(self, t):
        """RL9, RL10: one line."""
        rec = lambda state, **kw: TrackRec(t.net, t.ports, state, t.joined, text=str(t), **kw)                       # noqa: E731
        keep = self.keep(t.scope)
        got = [self.ways.drive(a, b, lambda k: k in self.new or keep(k))[0] for _p, _q, a, b in pairs(self.d, t, self.node)]
        if all(g is not None for g in got):
            if t.wait and got and min(got) < self.train:
                self.say("track-short", t.net, f"a train may wait on {t}, and it is {min(got):.0f} tiles long, "
                         f"shorter than the longest train, {self.train:g} (RL11)", t, warning=True)
            return rec(CARRIED, length=min(got, default=0.0), wait=t.wait)
        at = [line_ends(self.d.rail_ports[p], t.scope, self.node) for p in t.ports]
        if t.wait and self.meets(t):
            return rec(FAILED, reason=self.junction(t))
        if any(j in self.ways.on for on, leave in at for j in (on, leave.back)):
            return rec(FAILED, reason="rails begin at its ports and do not join them")          # the judge says where
        if any(T.off_joint(j) != (0, 0) for ends in at for j in ends):
            return rec(FAILED, reason="a port of it is off the two-tile grid")              # the design's finding says where
        if self.meets(t):
            why = self.junctions.get((t.scope, t.net)) or self.junction(t)
            self.junctions[t.scope, t.net] = why
            if isinstance(why, str):
                return rec(FAILED, reason=why)
            return rec(LAID, length=min(self.ways.drive(a, b, keep)[0] for _p, _q, a, b in pairs(self.d, t, self.node)))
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
        ends = any(self.d.rail_ports[p].stop for p in t.ports)
        wait = (two or ends) and long >= self.train
        if t.wait and not wait:
            self.say("track-short", t.net, f"no train can wait on {t}: " + (
                f"it is {long:.0f} tiles long, and the longest train {self.train:g}" if two or ends else
                "one track used both ways is never waited on, unless it ends at a stop") + " (RL11)", t, warning=True)
        deep = (t.scope.count("/") + 1 if t.scope else 0) + 0.5
        self._side(b, a, deep, wait, str(t))
        self._side(a_in, b_in, deep, wait, str(t))
        if two:
            self.long.append((t.joined, r))
        return rec(LAID, length=long, wait=wait)

    # -- a junction ---------------------------------------------------------------------------------
    def own(self, t):
        """Whether a line is between its module's own ports."""
        return all(self.d.rail_ports[p].instance == t.scope for p in t.ports)

    def meets(self, t):
        """Whether more is asked of the line's net here than a road from one port to another (RL10)."""
        if len(t.ports) > 2 or t.to or len({len(self.d.rail_ports[p].tracks) for p in t.ports}) > 1:
            return True
        return not t.wait and self.own(t) and len(self.group(t)) > 1

    def group(self, t):
        """The lines laid together with ``t``: those of its net on its module's own ports, but for the roads trains wait on."""
        return [o for o in self.d.tracks if o.net == t.net and o.scope == t.scope and not o.wait and o.ways and self.own(o)]

    def junction(self, t):
        """RL10: lay the track of a module whose ways meet. What was laid, or why not."""
        name, area = str(t), self.d.instances[t.scope].area if t.scope else self.lay.area

        def no(why, advice, f=t):
            self.say("no-track", t.net, f"{name}: {why} (RL10)", f, advice=advice)
            return why
        if not self.own(t) or area is None:
            what = (f"{len(t.ports)} ports" if len(t.ports) > 2 else "one of its ports has one track and the other two"
                    if not t.to else "a way in one direction alone")
            return no(f"{what}: ways that meet are laid inside a module, with a box to lay them in and a rail port for each",
                      "write a module with a box, these ports on its edge and this line in it, and stand it between them")
        if t.wait:
            return no("no train may wait where ways meet", "take `wait` off the line")
        group, ways = self.group(t), {}
        for o in group:
            for p, q, a, b in pairs(self.d, o, self.node):
                ways[a, b] = Way(f"{p.rsplit('.', 1)[-1]}>{q.rsplit('.', 1)[-1]}", a, b)
        begun = [o for o in group for p in o.ports for j in self._joints(p) if j in self.ways.on and j.back in self.ways.on]
        if begun:
            return "rails begin at some of its ports"
        cells = P.cells_of(area, self.node)
        free = self.room_for_inner(area)
        try:
            got = _in_frame(_turned_by(self.node, t.scope), ways.values(), self.blocked(t.scope), self.held(group),
                            frozenset(filter(free, cells)))
        except NoRoute as err:
            w = next((w for w in ways.values() if w.name == getattr(err, "way", None)), None)
            advice = "make the box larger, move its ports, or leave out ways no train needs"
            if w is not None and (w.b.h - w.a.h) % 16 == 8:
                advice = ("a way back out on the side it came in by needs room for a whole turn: where no train needs it, "
                          f"write the ways you want: track {t.net.split('/')[-1]}: {w.name.split('>')[0]} -> ...")
            elif w is not None and (w.b.h - w.a.h) % 8 == 4 and min(abs(w.b.x - w.a.x), abs(w.b.y - w.a.y)) < TURN:
                advice = (f"a quarter turn takes {TURN} tiles along and {TURN} across, and here it has "
                          f"{abs(w.b.x - w.a.x)} by {abs(w.b.y - w.a.y)}: move the port, or make the box larger")
            return no(f"no track in the module's box {err}", advice)
        for p in got.pieces:
            self.ways.lay(self.stand(t.joined, p.name, p.x, p.y, p.d, "r"), p)
            self.rails |= T.cells(p)
        return got

    def held(self, lines):
        """{joint: places}: where the signals of the lines' ports may stand (RL12)."""
        out = {}
        for t in lines:
            for p in t.ports:
                js = self._joints(p)
                for j in js:
                    out[j] = [] if self.d.rail_ports[p].stop else \
                        [T.signal(j)] + ([T.signal(j, facing=True)] if j.back in js else [])
        return out

    def room_for_inner(self, area):
        """The test of a cell for a signal inside a module."""
        inside = P.within(area, self.node) if area is not None else self.inside
        return lambda c: c not in self.taken and c not in self.off and c not in self.kept and inside(c)

    def inner(self, scope):
        """RL15: the chain signals inside a module where no train may wait."""
        lines = [t for t in self.d.tracks if t.scope == scope and t.ways and self.own(t)]
        through = [t for t in lines if not t.wait]
        if not through:
            return
        deeper = {p.instance for p in self.d.rail_ports.values() if p.instance != scope and
                  (not scope or p.instance.startswith(scope + "/"))}
        keep = self.keep(scope)
        mine = {k: p for k, p in self.ways.pieces.items() if keep(k) and not any(k.startswith(d + "/") for d in deeper)}
        yard = Yard(mine, {}, {})
        ways, wait = {}, set()
        for t in lines:
            for p, q, a, b in pairs(self.d, t, self.node):
                js = yard.shortest(a, b)
                if js and t.wait:
                    wait.update(map(axis, js))
                elif js:
                    ways[p, q] = js
        if len(ways) < 2:
            return
        laid = next((g for t in through if not isinstance(g := self.junctions.get((scope, t.net), ""), str)), None)
        area = self.d.instances[scope].area if scope else self.lay.area
        yard = Yard(mine, ways, self.held(lines), self.room_for_inner(area))
        apart = len(yard.apart())
        own = [k for at, k in self.ways.signals.items() if keep(k)]
        if own:                                                 # the player's: they are left as they are
            cuts = [axis(j) for js in ways.values() for j in js if self.ways.signal(j) or self.ways.signal(j.back)]
            places, pairs_ = {}, yard.together(cuts)
        elif laid is not None:
            places, pairs_ = laid.signals, laid.pairs
        elif len(yard.together(())) == apart:
            places, pairs_ = {}, yard.together(())
        else:
            for j in wait:
                yard.places.pop(j, None)
            places, pairs_ = inner(yard)
        net = through[0].joined
        for at in sorted(places.values()):
            self.signal(net, at, False)
        if len(ways) > 2:
            self.met.append(JunctionRec(scope, len(ways), len(pairs_), apart, len(places), laid is not None))

    # -- its signals --------------------------------------------------------------------------------
    def room(self, at):
        """Why no signal may stand at ``at``, or None (RL3)."""
        x, y, d = at
        c = _cell(at)
        if c in self.taken:
            return self.taken[c]
        if c in self.off or not self.inside(c):
            return "no ground of the design"
        return next((k for k, p in self.ways.pieces.items() if abs(p.x - x) < 6 and abs(p.y - y) < 6 and T.hits(p, x, y, d)), None)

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
        self.long, self.met, self.junctions = [], [], {}
        lines = sorted(self.d.tracks, key=lambda t: -(t.scope.count("/") + 1 if t.scope else 0))
        recs = [self.line(t) for t in lines if t.ways]
        for scope in sorted({t.scope for t in self.d.tracks}):
            self.inner(scope)
        self.signals()
        lay = self.lay.with_entities(add=self.add)
        lay = lay._replace(nets=tuple(sorted(set(lay.nets) | {e.owner[1:] for e in self.add})))
        laid = [r for r in recs if r.state == LAID]
        said = [f"{len(self.add)} pieces: {len(laid)} of {len(recs)} lines laid, "
                f"{sum(r.state == CARRIED for r in recs)} joined already, {sum(e.name in SIGNALS for e in self.add)} signals"]
        said += [f"  {r.text}: {r.state}"
                 + (f", {r.length:.0f} tiles" if r.length else "") + (", a train may wait on it" if r.wait else "")
                 + (f" ({r.reason})" if r.reason else "") for r in recs]
        said += [f"  junction {m.module or 'here'}: {m.ways} ways, {m.pairs} pairs of them can be driven at once"
                 + (f" of the {m.most} its track allows" if m.pairs < m.most else "")
                 + (f", {m.signals} chain signals inside" if m.signals else "") for m in self.met]
        return Tracked(layout=lay, lines_laid=tuple(recs), junctions=tuple(self.met), findings=tuple(self.found),
                       lines=tuple(said + [f.text() for f in self.found]))


def _turned_by(node, scope):
    """How many quarter turns a module stands turned by."""
    return node.find(f"{node.name}/{scope}").to_node(node).rot if scope else 0


_KEPT = {}


def _in_frame(k, ways, blocked, held, free):
    """The junction of a module that stands turned by ``k``, designed as if it were not (G26), and once for all of its
    copies: a design is kept like the result of a step (U1)."""
    ways = sorted(ways)
    js = [T.turned(j, -k) for w in ways for j in (w.a, w.b)]
    dx, dy = min(j.x for j in js) // 2 * 2, min(j.y for j in js) // 2 * 2
    xs, ys = [c[0] for c in free], [c[1] for c in free]
    if free:                                                # the ring round the box is shut for all: what lies past it is no part of it
        x0, x1, y0, y1 = min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3
        blocked = {(x, y) for x, y in blocked if x0 <= x <= x1 and y0 <= y <= y1}
    inward = lambda j: T.Joint(*(v - o for v, o in zip(T.turned(j, -k), (dx, dy, 0))))                  # noqa: E731
    cells = lambda cs: frozenset((x - dx, y - dy) for x, y in T.turned_cells(cs, -k))                   # noqa: E731

    def place(at):
        x, y = T.turn(at[0], at[1], -k)
        return x - dx, y - dy, (at[2] - 4 * k) % 16
    data = (tuple(Way(w.name, inward(w.a), inward(w.b)) for w in ways), cells(blocked),
            {inward(j): [place(at) for at in ats] for j, ats in held.items()}, cells(free))
    from ..compile import content, context
    key = content.key("junction", content.code_key(), *data)
    run = context.current()
    got = run.store.get("junction", key) if run is not None else _KEPT.get(key)
    if got is None:
        try:
            got = design_junction(data[0], data[1], data[2], data[3].__contains__)
        except NoRoute as err:                              # its places are the frame's: said as they are written
            def there(m):
                x, y = T.turn(int(m[1]) + dx, int(m[2]) + dy, k)
                return f"{x},{y}"
            no = NoRoute(re.sub(r"(-?\d+),(-?\d+)", there, str(err)))
            no.way = getattr(err, "way", None)
            raise no from None
        if run is not None:
            run.store.put("junction", key, got)
        else:
            _KEPT[key] = got
    out = lambda j: T.turned(T.Joint(j.x + dx, j.y + dy, j.h), k)                                       # noqa: E731
    return got._replace(
        pieces=tuple(T.turned(T.Piece(p.name, p.x + dx, p.y + dy, p.d), k) for p in got.pieces),
        ways={n: tuple(map(out, js)) for n, js in got.ways.items()},
        signals={out(j): (*T.turn(x + dx, y + dy, k), (d + 4 * k) % 16) for j, (x, y, d) in got.signals.items()})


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
