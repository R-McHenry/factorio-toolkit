"""fkcore.layout: routability-driven layout (PLAN-4.0 part P): ``fk layout FILE``.

The router as a potential, not a router. A module's instances move under the gradient of a
routability Lagrangian until the belts between them are short and uncrowded; then the real router
runs as today. For a placement P (each movable instance's origin and rotation) and a price field
lambda over the tiles::

    L(P, lambda) = sum_n w_n * c_n(P, lambda) + sum_t lambda_t * (u_t(P) - 1)+

``c_n`` is the **relaxed** cost of net n: the walk (belt distances with tunnels up to ``reach``,
instances as obstacles, every tile entered priced by lambda) from the net's drivers to its
consumers, the nearest driver per consumer, plus the MST over the drivers when it has several;
``w_n`` is the net's weight in belts from the rate model; ``u_t`` how many relaxed routes (in
belts) pass tile t, traced back along the walk fields. No entity is placed.

The attach rules, the same in Python and in the kernel: (1) a machine's attach group is the ring
two tiles out, a tile usable when it and its inward neighbour (the inserter's tile) are free; (2) a
one-tile attach (a belt end, a port) takes no other instance's one-tile attach tile, and the tile
beyond it, away from the footprint, is free and inside the box; (3) a ``lanes A | B`` pair is one
net; (4) the sweeps cap is 150; (5) a pair's consumer belt end has a straight run of ``SpecNet.stem``
free tiles beyond it, none a belt end: the room the pair's trunk root needs. The number comes
from ``fkcore.lanephys.STEM`` through the spec (``build_spec``); the loop reads only the spec.

A **sweep** offers every movable instance its neighbours' positions (+-s and +-2s tiles along each
axis, the four rotations; overlaps, the plot's edge and a covered attach tile are hard) and takes
the move that lowers L most. After a sweep lambda steps up where routes crowd (``alpha`` per belt
of overuse) and decays elsewhere; the step ``s`` shrinks when a sweep moves nothing; it stops when
no move helps at the smallest step or at the cap. Deterministic: fixed instance order, ties to the
smaller move, then the lower rotation. Every quantity is an integer (milli-tiles), so the Rust
kernel (``fkroute.place``, native/fkroute/src/place.rs) and :func:`_place_py` agree exactly;
FK_NATIVE=0 forces Python, FK_NATIVE=check runs both and raises on a difference.

**Cells.** The spec's box is its first and last cells (SPEC G3), and an instance's ``at`` is its
placement as an ``fkp.Inst`` records one: ``(x, y, rot)``, the cell its own cell (0, 0) stands
on and its quarter turns about that cell (G8, G9); its ``shapes`` are its cells relative to that
origin, turned. The kernel (``fkroute.place``, and :func:`_place_py`'s loop, its reference)
steps an instance by the first cell of its turned frame, so a turn keeps that cell where it is,
and takes its box with the last column and row left out: :func:`kernel_spec` and
:func:`_from_kernel` are the one crossing, at the call. An instance's hint, as the elaborator
holds it, becomes its placement in :func:`hint_placement`, and a placement becomes the hint the
source reads in :func:`spec_hint`.

The command prints one source line per instance it placed, in the file's own syntax, and a
routability report; ``--write`` puts the hints into the file. Nothing else in the build changes:
``place`` still reads the hints. Stdlib only; the kernel is a speed-up.

``--from OUT`` (PLAN-ORGANIC R2, the loop's reading side) reads the last build's output and runs
the round from it: each net's real carriers (the design database's net files) stand for its
relaxed estimate in the report (real -> estimated), the negotiation's history (``pressure.json``,
written when the route step negotiated) seeds the price field so an instance on a fought-over
corridor is pushed first, and the placed instances move (as ``--all``). The tool never runs the
build: ``fk layout --from out --write``, then ``fk build``, is the loop (R3), by hand.
"""
from __future__ import annotations

import heapq
import math
import os
import re
import sys
import time
from dataclasses import dataclass, field

from . import cells
from .transform import Transform

try:
    import fkroute as _native
except ImportError:          # stdlib only: the native kernel is a speed-up, never a dependency
    _native = None

__all__ = ["Spec", "SpecInst", "SpecNet", "Params", "Result", "place", "build_spec",
           "layout_file", "hint_line", "main"]

_DX = (0, 1, 0, -1)
_DY = (-1, 0, 1, 0)
_H = {0: 0, 4: 1, 8: 2, 12: 3}
MILLI = 1000                 # one tile of belt, in the kernel's units

#: the hint on an instance's line: ``@(x, y)`` or ``@(x, y, rot r)``
_HINT = re.compile(r"\s*@\(\s*-?[\d.]+\s*,\s*-?[\d.]+\s*(?:,\s*rot\s+-?\d+\s*)?\)")


# -- the spec --------------------------------------------------------------------------------------
@dataclass
class SpecInst:
    """One instance: ``shapes[rot]`` = (footprint cells, attach groups) relative to its origin
    cell, the instance turned ``rot`` quarter turns about it, for each rotation it may take (a
    group is the cells a belt end may use: one cell for a row's belt end, the ring round a single
    machine where its inserter stands); ``at`` its placement (x, y, rot), the origin cell and the
    turn, or None (unplaced: the kernel starts it); ``movable`` whether a sweep may move it;
    ``frame`` its own frame (first and last cells, unturned), whose turned first cell the kernel
    steps it by, or None: the kernel steps it by its origin."""
    name: str
    shapes: list
    at: tuple | None
    movable: bool
    frame: tuple | None = None


@dataclass
class SpecNet:
    """One net: ``weight`` in belts, ``terms`` [(instance index, group index, driver)]; ``stem``
    the free tiles each consumer belt end (a one-tile group) demands straight beyond it (0: none;
    a ``lanes A | B`` pair: ``lanephys.STEM``, filled by ``build_spec``)."""
    name: str
    weight: int
    terms: list
    stem: int = 0


@dataclass
class Params:
    sweeps: int = 150       # the cap; a module stops on its own when no move helps
    alpha: int = 500        # milli-tiles of price added per belt of overuse, per sweep
    decay: int = 800        # per mille of a tile's price kept where no route crowds it
    reach: int = 5          # an underground's reach, as the router's walk takes it
    steps: tuple = (2, 1)   # the step sizes, coarse first
    #: 52-compact: the compaction pull, milli-tiles per tile of distance per 100 tiles of
    #: footprint, from a movable instance's centre to the box's centre (0: none, the routability
    #: Lagrangian alone); ``fkcore.compact`` raises it while every net still routes
    pull: int = 0
    #: 52-compact: free tiles every footprint keeps from another's (Chebyshev; 0: footprints may
    #: touch): the channel a pole or a belt needs between two rigid bodies
    gap: int = 0


@dataclass
class Spec:
    box: tuple              # (x0, y0, x1, y1): the frame the instances stay inside, its first
                            # and last cells
    blocked: list           # tiles nothing may cover or cross
    insts: list             # [SpecInst]
    nets: list              # [SpecNet]
    params: Params = field(default_factory=Params)
    #: [((x, y), milli-tiles)]: where the price field lambda starts above zero (the last build's
    #: fought-over tiles, ``--from``); the loop raises and decays it from there as from zero
    price: list = field(default_factory=list)


@dataclass
class Result:
    at: list                # per instance: (x, y, rot), its placement, or None: it fits nowhere
    before: list            # per net: the relaxed cost in milli-tiles at the start (-1: unreached)
    after: list             # the same at the end, both unpriced
    hot: list               # [((x, y), belts)] tiles more than one belt crosses at the end
    sweeps: int
    unreached: list         # [(net index, term index)] consumer terminals no driver reaches


# -- the Python reference ------------------------------------------------------------------------
class _State:
    """The dense board of a kernel spec (:func:`kernel_spec`): ``owner`` per cell (-1 free, -2
    blocked, i an instance's footprint), ``price`` (lambda, milli-tiles), the instances'
    positions (each its turned frame's first cell and its turn)."""

    def __init__(self, spec):
        self.spec = spec
        x0, y0, x1, y1 = spec.box
        self.x0, self.y0, self.w, self.h = x0, y0, max(0, x1 - x0 + 1), max(0, y1 - y0 + 1)
        n = self.w * self.h
        self.owner = [-1] * n
        self.price = [0] * n
        self.at = [None] * len(spec.insts)
        for t in spec.blocked:
            i = self.idx(t)
            if i is not None:
                self.owner[i] = -2
        for t, p in getattr(spec, "price", None) or ():
            i = self.idx(t)
            if i is not None and int(p) > self.price[i]:
                self.price[i] = int(p)
        self.pinned = {}           # tile -> instance whose one-tile attach (a belt end, a port) it is:
                                   # no footprint there, and no other one-tile attach on it
        # (instance, group) -> the straight run of free tiles its belt end demands beyond itself:
        # the longest stem of the nets it consumes (rule 5)
        self.stem_of = {}
        for net in spec.nets:
            stem = int(getattr(net, "stem", 0) or 0)
            if stem <= 0:
                continue
            for i, g, drv in net.terms:
                if not drv:
                    self.stem_of[(i, g)] = max(self.stem_of.get((i, g), 0), stem)

    def halo(self, i, rot):
        """52-compact: the offsets within ``Params.gap`` (Chebyshev) of instance ``i``'s
        footprint in rotation ``rot`` that are not its footprint, sorted; [] without a gap."""
        g = int(self.spec.params.gap or 0)
        if g <= 0:
            return []
        cache = self.__dict__.setdefault("_halo", {})
        key = (i, rot)
        if key not in cache:
            own = set(self.spec.insts[i].shapes[rot][0])
            ring = {(x + dx, y + dy) for x, y in own for dy in range(-g, g + 1)
                    for dx in range(-g, g + 1)} - own
            cache[key] = sorted(ring, key=lambda t: (t[1], t[0]))
        return cache[key]

    def pull_of(self, i, at):
        """52-compact: the pull term of instance ``i`` at ``at``: ``Params.pull`` x its footprint
        tiles / 100 x the Manhattan distance (half-tiles / 2) from its footprint box's centre to
        the box's centre; 0 for a fixed instance, an empty footprint or no pull."""
        p = int(self.spec.params.pull or 0)
        if p <= 0 or at is None or not self.spec.insts[i].movable:
            return 0
        tiles = self.spec.insts[i].shapes[at[2]][0]
        if not tiles:
            return 0
        fx = min(dx for dx, _dy in tiles) + max(dx for dx, _dy in tiles) + 1
        fy = min(dy for _dx, dy in tiles) + max(dy for _dx, dy in tiles) + 1
        cx, cy = self.x0 * 2 + self.w, self.y0 * 2 + self.h
        d = abs(2 * at[0] + fx - cx) + abs(2 * at[1] + fy - cy)
        return p * len(tiles) * d // 200

    def idx(self, t):
        x, y = t[0] - self.x0, t[1] - self.y0
        if 0 <= x < self.w and 0 <= y < self.h:
            return y * self.w + x
        return None

    def cells_at(self, i, at):
        x, y, rot = at
        return [(x + dx, y + dy) for dx, dy in self.spec.insts[i].shapes[rot][0]]

    def groups(self, i, at):
        x, y, rot = at
        return [[(x + dx, y + dy) for dx, dy in g] for g in self.spec.insts[i].shapes[rot][1]]

    def inward(self, i, at, t, step=1):
        """The tile ``step`` nearer instance ``i``'s footprint box than ring tile ``t`` (the
        belt's tile): where its inserter stands. ``step`` -1: the tile beyond ``t``, away from the
        box, where a belt end's belt comes from or goes on to. None when ``t`` is not beside the
        box."""
        tiles = self.spec.insts[i].shapes[at[2]][0]
        if not tiles:
            return None
        x0, x1 = at[0] + min(dx for dx, _dy in tiles), at[0] + max(dx for dx, _dy in tiles) + 1
        y0, y1 = at[1] + min(dy for _dx, dy in tiles), at[1] + max(dy for _dx, dy in tiles) + 1
        tx, ty = t
        if tx < x0:
            return (tx + step, ty)
        if tx >= x1:
            return (tx - step, ty)
        if ty < y0:
            return (tx, ty + step)
        if ty >= y1:
            return (tx, ty - step)
        return None

    def usable(self, i, at, gi, t, moving=False):
        """Ring tile ``t`` of group ``gi`` (its index) of instance ``i`` at ``at`` can take an
        attach: free, and (a ring, not a one-tile belt end) its inward neighbour free too, so an
        inserter can stand between the belt and the machine. ``moving``: the instance's own tiles
        count as free (it is leaving them)."""
        ok = (-1, i) if moving else (-1,)
        k = self.idx(t)
        if k is None or self.owner[k] not in ok:
            return False
        if len(self.spec.insts[i].shapes[at[2]][1][gi]) == 1:
            # a belt end on another instance's belt end or a port's tile is a zero-length belt the
            # router cannot lay (a pair needs a trunk): leave a tile between; and the tile beyond
            # it, where its belt arrives or goes on, is free and inside the box
            if self.pinned.get(t, i) != i:
                return False
            o = self.inward(i, at, t, -1)
            # rule 5: a pair's consumer belt end has ``stem`` free tiles straight beyond it, none
            # another's belt end: the trunk's root, its back and the belt ahead of it
            for step in range(1, self.stem_of.get((i, gi), 0) + 1):
                s = self.inward(i, at, t, -step)
                if s is None:
                    break
                ks = self.idx(s)
                if ks is None or self.owner[ks] not in ok or self.pinned.get(s, i) != i:
                    return False
        else:
            o = self.inward(i, at, t)
        if o is not None:
            ko = self.idx(o)
            if ko is None or self.owner[ko] not in ok:
                return False
        return True

    def fits(self, i, at):
        """Inside the box, over free tiles only (its own footprint counts as free), covering no
        other instance's one-tile attach, and every attach group with a usable tile."""
        for t in self.cells_at(i, at):
            k = self.idx(t)
            if k is None or self.owner[k] not in (-1, i) or self.pinned.get(t, i) != i:
                return False
        for dx, dy in self.halo(i, at[2]):
            k = self.idx((at[0] + dx, at[1] + dy))
            if k is not None and self.owner[k] >= 0 and self.owner[k] != i:
                return False
        own = set(self.cells_at(i, at))
        for gi, g in enumerate(self.groups(i, at)):
            if not any(t not in own and self.usable(i, at, gi, t, True) for t in g):
                return False
        return True

    def put(self, i, at):
        """Move instance ``i`` to ``at`` (None: off the board). A tile outside the box (a fixed
        instance placed past the frame) is simply not on the board."""
        if self.at[i] is not None:
            for t in self.cells_at(i, self.at[i]):
                k = self.idx(t)
                if k is not None:
                    self.owner[k] = -1
            for g in self.groups(i, self.at[i]):
                if len(g) == 1 and self.pinned.get(g[0]) == i:
                    del self.pinned[g[0]]
        self.at[i] = at
        if at is not None:
            for t in self.cells_at(i, at):
                k = self.idx(t)
                if k is not None:
                    self.owner[k] = i
            for g in self.groups(i, at):
                if len(g) == 1:
                    self.pinned[g[0]] = i

    def free_tiles(self, i, g):
        """The free tiles of group ``g`` of instance ``i`` as placed, sorted."""
        if self.at[i] is None:
            return []
        at = self.at[i]
        group = self.groups(i, at)[g]
        out = [t for t in group if self.usable(i, at, g, t)]
        out.sort()
        return out

    def field(self, seeds, priced=True):
        """The priced walk from ``seeds``: (dist, pred) dense over the box, -1 where unreached. A
        step enters the first free tile within ``reach`` along a heading (a tunnel under what
        blocks) at ``MILLI`` per tile of belt plus the price of the tile entered."""
        w, h, owner = self.w, self.h, self.owner
        price = self.price if priced else None
        reach = self.spec.params.reach
        dist = [-1] * (w * h)
        pred = [-1] * (w * h)
        todo = []
        for t in sorted(set(seeds)):
            k = self.idx(t)
            if k is not None and dist[k] != 0:
                dist[k] = 0
                todo.append((0, t[0], t[1]))
        heapq.heapify(todo)
        while todo:
            d, x, y = heapq.heappop(todo)
            k = (y - self.y0) * w + (x - self.x0)
            if d > dist[k]:
                continue
            for hd in range(4):
                for j in range(1, reach + 1):
                    ux, uy = x + _DX[hd] * j, y + _DY[hd] * j
                    lx, ly = ux - self.x0, uy - self.y0
                    if not (0 <= lx < w and 0 <= ly < h):
                        break
                    u = ly * w + lx
                    if owner[u] == -1:
                        nd = d + j * MILLI + (price[u] if price is not None else 0)
                        if dist[u] < 0 or nd < dist[u]:
                            dist[u] = nd
                            pred[u] = k
                            heapq.heappush(todo, (nd, ux, uy))
                        break
        return dist, pred

    def trace(self, pred, k):
        """The tiles from tile index ``k`` back to its seed, ``k`` first."""
        out = []
        while k >= 0:
            out.append(k)
            k = pred[k]
        return out

    def eval_net(self, n, priced=True):
        """-> (cost in milli-tiles, [route tile indexes], [unreached term indexes]) of net ``n``:
        the nearest driver per consumer and the MST over the drivers, traced back."""
        net = self.spec.nets[n]
        drivers = [(ti, self.free_tiles(i, g)) for ti, (i, g, drv) in enumerate(net.terms) if drv
                   and self.at[i] is not None]
        consumers = [(ti, self.free_tiles(i, g)) for ti, (i, g, drv) in enumerate(net.terms)
                     if not drv and self.at[i] is not None]
        drivers = [(ti, ts) for ti, ts in drivers if ts]
        consumers = [(ti, ts) for ti, ts in consumers if ts]
        if not drivers or not consumers:
            return 0, [], []
        cost, routes, unreached = 0, [], []
        dist, pred = self.field([t for _ti, ts in drivers for t in ts], priced)
        for ti, ts in consumers:
            best = None
            for t in ts:
                k = self.idx(t)
                if dist[k] >= 0 and (best is None or dist[k] < best[0]):
                    best = (dist[k], k)
            if best is None:
                unreached.append(ti)
                continue
            cost += best[0]
            routes.append(self.trace(pred, best[1]))
        if len(drivers) > 1:
            fields = [self.field(ts, priced) for _ti, ts in drivers]
            in_tree, edges = {0}, []
            while len(in_tree) < len(drivers):
                best = None
                for a in sorted(in_tree):
                    da, pa = fields[a]
                    for b in range(len(drivers)):
                        if b in in_tree:
                            continue
                        for t in drivers[b][1]:
                            k = self.idx(t)
                            if da[k] >= 0 and (best is None or (da[k], a, b, k) < best):
                                best = (da[k], a, b, k)
                if best is None:
                    for b in range(len(drivers)):
                        if b not in in_tree:
                            unreached.append(drivers[b][0])
                    break
                d, a, b, k = best
                in_tree.add(b)
                cost += d
                routes.append(self.trace(fields[a][1], k))
        return cost, routes, unreached

    def manhattan_start(self, i):
        """Where an unplaced instance starts: the fitting (x, y, rot) nearest (in Manhattan tiles,
        weighted) to its nets' placed partners, or nearest the box's centre when it has none; ties
        to the smaller (y, x, rot)."""
        spec = self.spec
        partners = []        # (weight, [tiles]) per net term of i with a placed partner
        for net in spec.nets:
            mine = [g for (ii, g, _d) in net.terms if ii == i]
            if not mine:
                continue
            tiles = []
            for ii, g, _d in net.terms:
                if ii != i and self.at[ii] is not None:
                    tiles.extend(self.groups(ii, self.at[ii])[g])
            if tiles:
                partners.append((net.weight, mine, tiles))
        cx, cy = self.x0 * 2 + self.w, self.y0 * 2 + self.h      # the centre, doubled
        best = None
        for rot in range(len(spec.insts[i].shapes)):
            tiles, groups = spec.insts[i].shapes[rot]
            if not tiles:
                continue
            fw = max(dx for dx, _dy in tiles) + 1
            fh = max(dy for _dx, dy in tiles) + 1
            for y in range(self.y0, self.y0 + self.h - fh + 1):
                for x in range(self.x0, self.x0 + self.w - fw + 1):
                    at = (x, y, rot)
                    if partners:
                        score = 0
                        for wgt, mine, far in partners:
                            near = min(abs(x + dx - fx) + abs(y + dy - fy)
                                       for g in mine for dx, dy in groups[g] for fx, fy in far)
                            score += wgt * near
                    else:
                        score = abs(2 * x + fw - cx) + abs(2 * y + fh - cy)
                    key = (score, y, x, rot)
                    if best is not None and key >= best[0]:
                        continue
                    if self.fits(i, at):
                        best = (key, at)
        return None if best is None else best[1]


def _place_py(spec):
    """The reference loop over ``spec``; :func:`place` runs it, or the kernel's port of it."""
    return _from_kernel(spec, _loop(kernel_spec(spec)))


def _loop(spec):
    """The reference loop over a kernel spec (:func:`kernel_spec`)."""
    st = _State(spec)
    p = spec.params
    for i, inst in enumerate(spec.insts):
        if inst.at is not None:
            st.put(i, tuple(inst.at))
    for i, inst in enumerate(spec.insts):
        if inst.at is None:
            at = st.manhattan_start(i)
            if at is not None:
                st.put(i, at)
    nn = len(spec.nets)
    n_tiles = st.w * st.h

    def full(priced=True):
        """Every net evaluated: (costs, routes, u, L, unreached)."""
        costs, routes, unreached = [], [], []
        u = [0] * n_tiles
        for n in range(nn):
            c, rs, un = st.eval_net(n, priced)
            costs.append(c)
            routes.append(rs)
            unreached.extend((n, ti) for ti in un)
            for r in rs:
                for k in r:
                    u[k] += spec.nets[n].weight
        lagr = sum(spec.nets[n].weight * costs[n] for n in range(nn))
        lagr += sum(st.price[k] * (u[k] - 1) for k in range(n_tiles) if u[k] > 1)
        lagr += sum(st.pull_of(i, st.at[i]) for i in range(len(spec.insts)))
        return costs, routes, u, lagr, unreached

    costs0, _r, _u, _l, un0 = full(False)
    before = [-1 if any(k == n for k, _t in un0) else costs0[n] for n in range(nn)]
    movable = [i for i, inst in enumerate(spec.insts) if inst.movable and st.at[i] is not None]
    incident = {i: sorted({n for n, net in enumerate(spec.nets)
                           for (ii, _g, _d) in net.terms if ii == i}) for i in movable}
    costs, routes, u, lagr, _un = full()
    sweeps, step_i = 0, 0
    steps = list(p.steps) or [1]
    while sweeps < p.sweeps:
        s = steps[step_i]
        deltas = [(0, 0)] + [(sx * k, 0) for k in (s, 2 * s) for sx in (-1, 1)]             + [(0, sy * k) for k in (s, 2 * s) for sy in (-1, 1)]
        moved = False
        for i in movable:
            cur = st.at[i]
            mine = incident[i]
            # the other nets' use and penalty, held fixed while this instance tries its moves
            u_base = list(u)
            for n in mine:
                for r in routes[n]:
                    for k in r:
                        u_base[k] -= spec.nets[n].weight
            base = sum(spec.nets[n].weight * costs[n] for n in range(nn) if n not in mine)
            base += sum(st.price[k] * (u_base[k] - 1) for k in range(n_tiles) if u_base[k] > 1)
            base += sum(st.pull_of(j, st.at[j]) for j in range(len(spec.insts)) if j != i)
            best = None
            for rot in range(len(spec.insts[i].shapes)):
                for dx, dy in deltas:
                    at = (cur[0] + dx, cur[1] + dy, rot)
                    if at == cur or not st.fits(i, at):
                        continue
                    st.put(i, at)
                    lagr_c, touched = base + st.pull_of(i, at), []
                    for n in mine:
                        wgt = spec.nets[n].weight
                        c, rs, _un = st.eval_net(n)
                        lagr_c += wgt * c
                        for r in rs:
                            for k in r:
                                old = u_base[k]
                                u_base[k] = old + wgt
                                touched.append((k, wgt))
                                lagr_c += st.price[k] * (max(0, old + wgt - 1) - max(0, old - 1))
                    for k, wgt in touched:
                        u_base[k] -= wgt
                    st.put(i, cur)
                    key = (lagr_c, abs(dx) + abs(dy), rot, dy, dx)
                    if best is None or key < best[0]:
                        best = (key, at)
            if best is not None and best[0][0] < lagr:
                st.put(i, best[1])
                costs, routes, u, lagr, _un = full()
                moved = True
        sweeps += 1
        for k in range(n_tiles):
            if u[k] > 1:
                st.price[k] += p.alpha * (u[k] - 1)
            else:
                st.price[k] = st.price[k] * p.decay // MILLI
        costs, routes, u, lagr, _un = full()
        if not moved:
            if step_i + 1 < len(steps):
                step_i += 1
            else:
                break
    costs1, _routes1, u1, _l, un1 = full(False)
    after = [-1 if any(k == n for k, _t in un1) else costs1[n] for n in range(nn)]
    hot = [((k % st.w + st.x0, k // st.w + st.y0), u1[k]) for k in range(n_tiles) if u1[k] > 1]
    hot.sort(key=lambda e: (-e[1], e[0][1], e[0][0]))
    return Result([st.at[i] for i in range(len(spec.insts))], before, after, hot, sweeps,
                  sorted(un1))


# -- the kernel ------------------------------------------------------------------------------------
def _low(si, rot):
    """Where the first cell of instance ``si``'s frame turned ``rot`` stands from its origin:
    the step from its placement to the kernel's (0, 0 for an instance without a frame)."""
    if si.frame is None:
        return 0, 0
    return Transform(0, 0, rot).box(si.frame)[:2]


def kernel_spec(spec):
    """``spec`` as the kernel takes it: each instance stepped by its turned frame's first cell
    (its ``at`` and its shapes moved by ``_low``), no frame. The box stays its first and last
    cells here; the native call leaves its last column and row out (``_flatten``)."""
    insts = []
    for si in spec.insts:
        shapes = []
        for rot, (tiles, groups) in enumerate(si.shapes):
            lx, ly = _low(si, rot)
            if lx or ly:
                tiles = [(x - lx, y - ly) for x, y in tiles]
                groups = [[(x - lx, y - ly) for x, y in g] for g in groups]
            shapes.append((tiles, groups))
        at = si.at
        if at is not None:
            lx, ly = _low(si, int(at[2]))
            at = (int(at[0]) + lx, int(at[1]) + ly, int(at[2]))
        insts.append(SpecInst(si.name, shapes, at, si.movable))
    return Spec(spec.box, spec.blocked, insts, spec.nets, spec.params,
                getattr(spec, "price", None) or [])


def _from_kernel(spec, res):
    """The kernel's result on ``kernel_spec(spec)`` with each instance's placement read back."""
    at = []
    for si, a in zip(spec.insts, res.at):
        if a is not None:
            lx, ly = _low(si, int(a[2]))
            a = (int(a[0]) - lx, int(a[1]) - ly, int(a[2]))
        at.append(a)
    return Result(at, res.before, res.after, res.hot, res.sweeps, res.unreached)


def native_on():
    """True when ``place`` runs in fkroute (a kernel with ``place``, and FK_NATIVE is not 0)."""
    return _native is not None and hasattr(_native, "place") \
        and os.environ.get("FK_NATIVE", "1") != "0"


def _flatten(spec):
    insts = [(i.name, [(list(t), [list(g) for g in gs]) for t, gs in i.shapes],
              None if i.at is None else tuple(int(v) for v in i.at), bool(i.movable))
             for i in spec.insts]
    nets = [(n.name, int(n.weight), [(int(a), int(b), bool(c)) for a, b, c in n.terms])
            for n in spec.nets]
    p = spec.params
    x0, y0, x1, y1 = (int(v) for v in spec.box)
    # the native kernel's box leaves its last column and row out
    return ((x0, y0, x1 + 1, y1 + 1), [tuple(t) for t in spec.blocked], insts, nets,
            (int(p.sweeps), int(p.alpha), int(p.decay), int(p.reach), [int(s) for s in p.steps]))


def _stems(spec):
    """The per-net stem demands for the kernel, or None when no net has one (the kernel's
    argument shape before rule 5)."""
    stems = [int(getattr(n, "stem", 0) or 0) for n in spec.nets]
    return stems if any(stems) else None


def _place_native(spec):
    """``fkroute.place`` over ``spec``."""
    return _from_kernel(spec, _native_k(kernel_spec(spec)))


def _native_k(spec):
    args = _flatten(spec)
    kw = {}                      # the optional arguments only when they say something: the old
    stems = _stems(spec)         # kernel's shape still works without them
    if stems:
        kw["stems"] = stems
    price = [((int(t[0]), int(t[1])), int(p)) for t, p in (getattr(spec, "price", None) or ())
             if int(p) > 0]
    if price:
        kw["price"] = price
    if int(spec.params.pull or 0) > 0:      # 52-compact: only when they say something, so an
        kw["pull"] = int(spec.params.pull)   # older kernel's call shape still works without them
    if int(spec.params.gap or 0) > 0:
        kw["gap"] = int(spec.params.gap)
    at, before, after, hot, sweeps, unreached = _native.place(*args, **kw)
    return Result([None if a is None else tuple(a) for a in at], list(before), list(after),
                  [(tuple(t), u) for t, u in hot], sweeps, [tuple(e) for e in unreached])


def _kernel_takes(spec):
    """52-compact: False when ``spec`` asks for what an older kernel (before 0.5) cannot do (a
    pull, a gap, an instance that does not turn: fewer than four shapes); it then runs in Python."""
    if not (int(spec.params.pull or 0) > 0 or int(spec.params.gap or 0) > 0
            or any(len(i.shapes) != 4 for i in spec.insts)):
        return True
    try:
        v = tuple(int(x) for x in str(getattr(_native, "__version__", "0")).split(".")[:2])
    except ValueError:
        return False
    return v >= (0, 5)


def place(spec) -> Result:
    """The Lagrangian loop over ``spec``: in fkroute when it can (``native_on``), else in Python.
    FK_NATIVE=check runs both and raises if they differ."""
    mode = os.environ.get("FK_NATIVE", "1")
    ks = kernel_spec(spec)
    if native_on() and _kernel_takes(ks):
        got = _native_k(ks)
        if mode == "check":
            py = _loop(ks)
            if got != py:
                raise AssertionError(f"fkroute.place differs from _place_py:\n  {got}\n  {py}")
        return _from_kernel(spec, got)
    return _from_kernel(spec, _loop(ks))


def which():
    """'fkroute' or 'python': where ``place`` runs now."""
    return "fkroute" if native_on() else "python"


# -- the spec from a design ----------------------------------------------------------------------
def _ring(box):
    """The cells two steps out from the box ``box`` (first and last cells), where a belt stands
    behind the inserter that feeds or empties the machine (the inserter's cell, one step in, must
    be free too: ``_State.usable``). The relaxed route runs belt cell to belt cell over the same
    free ground the router's hub needs."""
    x0, y0, x1, y1 = box
    return [(x, y0 - 2) for x in range(x0, x1 + 1)] + [(x, y1 + 2) for x in range(x0, x1 + 1)] \
        + [(x0 - 2, y) for y in range(y0, y1 + 1)] + [(x1 + 2, y) for y in range(y0, y1 + 1)]


def _box_cells(box):
    """The cells of a box, row by row."""
    x0, y0, x1, y1 = box
    return [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]


def _shapes(frag, frame=None):
    """``shapes`` of a fragment: per rotation its cells turned about its origin and its attach
    groups, with the (role name, attach index, side) of each group (the same for every
    rotation). 41-hull: ``frame`` (a sealed instance's ``expand.own_frame``, a polygon) gives the
    footprint per rotation as the frame turned; None, or a box, is the fragment's box."""
    shapes, meta = [], []
    own = (0, 0, frag.size[0] - 1, frag.size[1] - 1)
    for rot in range(4):
        t = Transform(0, 0, rot)
        box = t.box(own)
        if frame is not None and not frame.is_box:
            tiles = sorted(frame.turned(rot), key=lambda c: (c[1], c[0]))
        else:
            tiles = _box_cells(box)
        groups, m = [], []
        for name in sorted(frag.roles):
            role = frag.roles[name]
            for ai, (ax, ay, ad) in enumerate(role.attach):
                if ad is None:
                    groups.append(_ring(box))
                else:
                    x, y = t.cell(ax, ay)
                    k = _H[t.dir(ad)]
                    sign = 1 if role.side == "out" else -1
                    groups.append([(x + sign * _DX[k], y + sign * _DY[k])])
                m.append((name, ai, role.side))
        shapes.append((tiles, groups))
        meta = m
    return shapes, meta


def _child_attaches(flat, path, cat, scope):
    """[(x, y, d, side, net)]: the directed attach points (cells) of module instance ``path``'s
    placed descendants in its own unturned cells (a Stack's cells' belt ends, each where its
    hint places it inside the stack), on the nets of ``scope`` only (a cell-to-cell net stays
    inside the body). A turned module inside is left out (its frame turns with it; rare in a
    stack)."""
    from .expand import fragment_of
    from .fragments import FragmentError
    out = []
    for child in flat.scopes.get(path, {}).values():
        hint = child.hints.get("at")
        if hint is None:
            continue
        if child.module is not None and child.size is None:
            if int(hint[2]) % 4:
                continue
            cx, cy = int(hint[0]), int(hint[1])         # unturned: the hint is the origin
            out.extend((x + cx, y + cy, d, side, net)
                       for x, y, d, side, net in _child_attaches(flat, child.path, cat, scope))
            continue
        try:
            frag, binding = fragment_of(flat, child.path, cat)
        except FragmentError:
            continue
        t = Transform(*hint_placement(hint, (0, 0, frag.size[0] - 1, frag.size[1] - 1)))
        for name in sorted(frag.roles):
            role = frag.roles[name]
            net = binding.get(name)
            if net is None or not any(getattr(flat.nets.get(p), "scope", None) == scope
                                      for p in net.split("|")):
                continue
            for ax, ay, ad in role.attach:
                if ad is None:
                    continue
                x, y = t.cell(ax, ay)
                out.append((x, y, t.dir(ad), role.side, net))
    return out


def _rigid_shapes(flat, path, cat, scope):
    """``shapes``, meta and frame of a module instance without a declared size (a Stack): its
    frame as one footprint, its children's belt ends as one-cell groups, turned about its origin
    (5.1: a Stack growing north or west has a frame reaching behind its origin). None when its
    frame is unknown or empty."""
    from .expand import _own_frame
    frame = _own_frame(flat, path, cat, {})
    if frame is None or frame[2] < frame[0] or frame[3] < frame[1]:
        return None, None
    frame = tuple(int(v) for v in frame)
    size = cells.box_size(frame)
    attaches = _child_attaches(flat, path, cat, scope)
    shapes, meta = [], []
    for rot in range(4):
        t = Transform(0, 0, rot)
        tiles = _box_cells(t.box(frame))
        groups, m = [], []
        for ax, ay, ad, side, net in attaches:
            x, y = t.cell(ax, ay)
            k = _H[t.dir(ad)]
            sign = 1 if side == "out" else -1
            groups.append([(x + sign * _DX[k], y + sign * _DY[k])])
            m.append((net, 0, side))
        shapes.append((tiles, groups))
        meta = m
    return shapes, (meta, size, frame)


def _weights(flat, cat):
    """{net: weight in belts} from the rate model (1 where it has nothing to say)."""
    from . import rates
    out = {}
    try:
        model = rates.solve(flat)
    except Exception:            # the layout is advice; a rates failure is that command's report
        return out
    per = max(1e-9, cat.belt_throughput("transport-belt"))
    for (net, _item), ni in model.nets.items():
        out[net] = out.get(net, 0.0) + max(ni.supply, ni.delivered, ni.to_sinks)
    return {n: max(1, int(math.ceil(r / per - 1e-9))) for n, r in out.items()}  # scan: a count


def _placed_map(flat, cat, path, frames):
    """Module instance ``path``'s own cells -> the factory's, as the build places it (each
    module placed by its hint in its parent, innermost first: ``expand._origin``): a
    ``Transform``, or None when the instance or a module round it has no ``@`` hint."""
    from .expand import _module_frame
    parts = path.split("/")
    t = None
    for i in range(len(parts), 0, -1):
        mod = "/".join(parts[:i])
        hint = flat.insts[mod].hints.get("at")
        if hint is None:
            return None
        up = Transform(*hint_placement(hint, _module_frame(flat, mod, cat, frames)))
        t = up if t is None else t.then(up)
    return t


@dataclass
class InstanceGround:
    """65-cliff: the world ground under a module's placed instances, in its own frame.
    ``blocked`` the union of every placed instance's blocked tiles; ``kinds`` {kind: tiles} of
    them (cliff, water, other, entities); ``placed`` the instance paths read, ``unplaced`` those
    with no ``@`` (the ground under them unknown), ``unknown`` tiles of the frame outside the
    terrain's area, ``terrain`` its name."""
    blocked: frozenset
    kinds: dict
    placed: list
    unplaced: list
    unknown: int
    terrain: str

    def line(self, module, size):
        """The report line: where the ground was read and what it blocks."""
        w, h = size
        if not self.placed:
            return (f"ground {self.terrain}: no instance of {module} is placed (no @ hint on it or "
                    f"a module round it): the layout does not see the ground")
        kinds = ", ".join(f"{k} {n}" for k, n in sorted(self.kinds.items()) if n)
        who = ", ".join(self.placed[:4]) + (" ..." if len(self.placed) > 4 else "")
        s = "" if len(self.placed) == 1 else "s"
        out = (f"ground {self.terrain} under {len(self.placed)} instance{s} of {module} ({who}): "
               f"{len(self.blocked)} of the frame's {w * h} tiles blocked"
               + (f" ({kinds})" if kinds else ""))
        if len(self.placed) > 1:
            out += ", the union of the instances' ground"
        if self.unplaced:
            out += f"; {len(self.unplaced)} unplaced instance{'s' if len(self.unplaced) != 1 else ''} not read"
        if self.unknown:
            out += f"; {self.unknown} tiles outside the terrain's area: unknown ground"
        return out


def instance_ground(flat, cat, module, terrain, place, name):
    """The ground under every placed instance of module type ``module`` (``terrain`` a
    ``terrain.Terrain``, ``place`` the surface plot the design ``flat`` stands on, ``name`` the
    terrain's name), mapped into the module's own frame (its declared size): -> InstanceGround.
    Several instances share one source, so the layout keeps off the union of their ground."""
    from . import terrain as terrainmod
    paths = sorted(p for p, i in flat.insts.items() if i.module == module)
    if not paths or flat.insts[paths[0]].size is None:
        return None
    w, h = (int(v) for v in flat.insts[paths[0]].size)
    fsize = terrainmod.frame_size(place)
    landfill = terrainmod._pack.landfill()
    kinds_of = (("cliff", terrain.cliff_tiles if terrain.cliffs_block else frozenset()),
                ("water", frozenset() if landfill else terrain.water),
                ("other", terrain.other), ("entities", terrain.entities))
    blocked, kinds, placed, unplaced, unknown = set(), {}, [], [], set()
    frames = {}
    for path in paths:
        m = _placed_map(flat, cat, path, frames)
        if m is None:
            unplaced.append(path)
            continue
        placed.append(path)
        for ly in range(h):
            for lx in range(w):
                wx, wy = terrainmod.from_frame(m.cell(lx, ly), place, fsize)
                if not cells.in_box(terrain.area, (wx, wy)):
                    unknown.add((lx, ly))
                    continue
                if (wx, wy) not in terrain.blocked:
                    continue
                blocked.add((lx, ly))
                for kind, tiles in kinds_of:
                    if (wx, wy) in tiles:
                        kinds.setdefault(kind, set()).add((lx, ly))
                        break
    return InstanceGround(frozenset(blocked), {k: len(v) for k, v in kinds.items()}, placed,
                          unplaced, len(unknown), name)


def footprint_ground(path, flat, cat, module=None, plot=None, avoid="", within=""):
    """PLAN-FOOTPRINT wave 2: ``fk layout --avoid EXPR`` / ``--within EXPR`` as tiles of the
    layout's frame (the top level's plot frame, or module mode's own frame under every placed
    instance of ``module``, as ``instance_ground`` maps it). ``avoid``: the tiles over the
    footprint; ``within``: the frame's tiles off it (the top level needs its plot). -> (frozenset
    of tiles nothing may cover, lines). The footprint is in surface tiles (``fk fp``); a design
    with no plot reads them as its own frame's."""
    from . import footprint as fpmod, terrain as terrainmod, territory
    if not (avoid or within):
        return frozenset(), []
    src = fpmod.Sources(os.path.dirname(os.path.abspath(path)), cat)
    place = territory.surface_terrain(path)[0]
    fsize = terrainmod.frame_size(place) if place is not None else None

    def world(t):
        return terrainmod.from_frame(t, place, fsize) if place is not None else t

    out, lines = set(), []
    for mode, expr in (("avoid", avoid), ("within", within)):
        if not expr:
            continue
        try:
            f = fpmod.evaluate(str(expr), src)
        except fpmod.FootprintError as exc:
            raise ValueError(f"--{mode} {expr}: {exc}") from None
        if not f and mode == "within":
            raise ValueError(f"--within {expr}: the footprint is empty")
        lines += [f"--{mode}: note: {n}" for n in dict.fromkeys(src.notes)]
        got = set()
        if module:
            paths = sorted(p for p, i in flat.insts.items() if i.module == module)
            if not paths or flat.insts[paths[0]].size is None:
                raise ValueError(f"--{mode}: {module} declares no size")
            w, h = (int(v) for v in flat.insts[paths[0]].size)
            frames, n = {}, 0
            for p in paths:
                m = _placed_map(flat, cat, p, frames)
                if m is None:
                    continue
                n += 1
                for ly in range(h):
                    for lx in range(w):
                        wt = world(m.cell(lx, ly))
                        if (wt in f) == (mode == "avoid"):
                            got.add((lx, ly))
            if not n:
                lines.append(f"--{mode} {expr}: no instance of {module} is placed: the "
                             "footprint read as the module's own frame")
                got = set(f) if mode == "avoid" else \
                    {(x, y) for y in range(h) for x in range(w) if (x, y) not in f}
        elif mode == "avoid":
            got = {terrainmod.to_frame(t, place, fsize) for t in f} if place is not None \
                else set(f)
        else:
            if plot is None:
                raise ValueError("--within at the top level needs the plot (the surface file's "
                                 "place line, or --plot WxH)")
            got = {(x, y) for y in range(int(plot[1])) for x in range(int(plot[0]))
                   if world((x, y)) not in f}
        lines.append(f"--{mode} {expr}: {f.area} tiles; {len(got)} tiles of the frame kept clear")
        out |= got
    return frozenset(out), lines


@dataclass
class Built:
    """A spec with what the command needs to print it back: ``paths`` the instance path per spec
    instance (None for a port), ``notes`` the check lines gathered while building it, ``scope``
    the module instance laid out ('' for the file's top level)."""
    spec: Spec
    paths: list
    notes: list
    scope: str
    box_from: str


def _over(shapes, at, tiles):
    """How many of ``tiles`` the footprint of ``shapes`` placed at ``at`` (x, y, rot) covers."""
    if at is None or not tiles:
        return 0
    x, y, rot = at
    return sum(1 for dx, dy in shapes[int(rot) % 4][0] if (x + dx, y + dy) in tiles)


def _covered(shapes, at):
    """The tiles the footprint of ``shapes`` placed at ``at`` (x, y, rot) covers."""
    x, y, rot = at
    return [(x + dx, y + dy) for dx, dy in shapes[int(rot) % 4][0]]


def build_spec(flat, cat, module=None, all_=False, plot=None, params=None, ground=None,
               keep_out=frozenset()) -> Built:
    """The spec of ``flat``'s top-level instances (or of the first instance of module type
    ``module``, inside its declared frame, its ports as fixed terminals). ``plot`` (w, h) is the
    top level's box when given; else a square with room for three times the instances' area.
    Each instance's ``at`` is its hint's placement (:func:`hint_placement`).

    65-cliff: ``ground`` (an :class:`InstanceGround`, module mode) is the world ground under the
    module's placed instances in its own frame: its tiles are blocked like the ground outside a
    polygon frame. A port on it, or a fixed child over it, is a note (a check line, the layout
    still runs); a movable child whose hint stands on it starts afresh (``manhattan_start``).

    PLAN-FOOTPRINT wave 2: ``keep_out`` (tiles of the frame, ``footprint_ground``) is blocked
    as the ground is, but a port's own tile."""
    from .expand import fragment_of, _port_tile, _port_choice, ports_of, own_frame
    from .fragments import FragmentError
    notes, insts, paths = [], [], []
    scope = ""
    blocked = []
    if module:
        scope = next((p for p, i in flat.insts.items() if i.module == module), None)
        if scope is None:
            raise ValueError(f"no instance of module {module} in {flat.name}")
        if flat.insts[scope].size is None:
            raise ValueError(f"{module} declares no size: a module is laid out inside its frame")
        w, h = flat.insts[scope].size
        box, box_from = (0, 0, int(w) - 1, int(h) - 1), f"the frame of {module}"
        own = own_frame(flat.insts[scope])
        if own is not None and not own.is_box:
            # 41-hull: inside a polygon frame, what the box holds outside the shape is the
            # parent's ground: blocked for the layout
            inner = own.clip((0, 0, int(w) - 1, int(h) - 1)).tiles()  # scan: a Frame's cells
            blocked = sorted(set(inner) ^ {(x, y) for y in range(int(h)) for x in range(int(w))})
            box_from = f"the shape of {module} ({own.area} tiles in its {int(w)}x{int(h)} box)"
        if ground is not None:
            notes.append(ground.line(module, (int(w), int(h))))
            if ground.blocked:
                blocked = sorted(set(blocked) | set(ground.blocked))
    on_ground = frozenset(ground.blocked) if module and ground is not None else frozenset()
    if keep_out:
        on_ground |= frozenset(keep_out)
    port_tiles = set()
    # 5.5.3 (exp11): the module's port tiles before its children, so a child hinted over one is
    # said (and placed afresh with --all): a row on an in-port's tile left the net nowhere to
    # start from at the next build
    port_first = {}
    if module:
        for key in ports_of(flat, scope):
            try:
                x, y, _out = _port_tile(flat.ports[key], own_frame(flat.insts[scope]),
                                        _port_choice(flat, key))
            except FragmentError:
                continue
            port_first[(x, y)] = key
    children = flat.scopes.get(scope, {})
    terms = {}                                   # net -> [(inst index, group, driver)]
    lane_of = getattr(flat, "lane_of", {}) or {}
    area = 0
    for name, inst in children.items():
        path = inst.path
        if "patch" in inst.hints and "at" not in inst.hints:
            notes.append(f"skip {path}: an @patch row is placed on ore by the build")
            continue
        if inst.kind == "Literal":
            if inst.literal is None or "at" not in inst.hints:
                notes.append(f"skip {path}: a Literal is laid where its file puts it")
                continue
            size = tuple(inst.literal[1])
            frame = (0, 0, int(size[0]) - 1, int(size[1]) - 1)
            shapes = [(_box_cells(Transform(0, 0, r).box(frame)), []) for r in range(4)]
            at = hint_placement(inst.hints["at"], frame)
            over = _over(shapes, at, on_ground)
            if over:
                notes.append(f"on-ground {path}: a Literal stays where its file puts it, over "
                             f"{over} blocked tiles of the ground")
            insts.append(SpecInst(path, shapes, at, False, frame))
            paths.append(path)
            continue
        if inst.module is not None and inst.size is None:
            # a Stack, or a module whose frame is its children's: one rigid body, its children's
            # belt ends its attach points
            shapes, got = _rigid_shapes(flat, path, cat, scope)
            if shapes is None:
                notes.append(f"skip {path}: a module without a size whose frame is not known")
                continue
            meta, size, frame = got
            binding = {net: net for net, _g, _side in meta}
        else:
            try:
                frag, binding = fragment_of(flat, path, cat)
            except FragmentError as exc:
                notes.append(f"skip {path}: {exc}")
                continue
            # 41-hull: a sealed instance's footprint is its frame per rotation (a polygon's
            # tiles), not its box
            shapes, meta = _shapes(frag, own_frame(inst) if inst.module is not None else None)
            size = frag.size
            frame = (0, 0, int(size[0]) - 1, int(size[1]) - 1)
        at = inst.hints.get("at")
        at = None if at is None else hint_placement(at, frame)
        movable = at is None or all_
        if not any(binding.get(role) for role, _ai, _side in meta) and at is not None:
            movable = False                      # nothing pulls it: it stays where it is
        over = _over(shapes, at, on_ground)
        if over and movable:
            # 65-cliff: its hint stands on the ground under the instance (a cliff line the paper
            # layout never saw): it starts afresh, nearest its partners on free ground
            notes.append(f"on-ground {path}: its {hint_text(spec_hint(flat, cat, path, at))} "
                         f"covers {over} blocked tiles of the ground; placed afresh")
            at = None
        elif over:
            notes.append(f"on-ground {path}: its {hint_text(spec_hint(flat, cat, path, at))} "
                         f"covers {over} blocked tiles of the ground; fixed by its hint (--all "
                         "moves it)")
        on_port = sorted({port_first[t] for t in _covered(shapes, at) if t in port_first}) \
            if at is not None and port_first else []
        if on_port:
            how = "placed afresh" if movable else "fixed by its hint (--all moves it)"
            notes.append(f"on-port {path}: its {hint_text(spec_hint(flat, cat, path, at))} "
                         f"covers the tile of port {', '.join(on_port)}; {how}")
            if movable:
                at = None
        idx = len(insts)
        insts.append(SpecInst(path, shapes, at, movable, frame))
        paths.append(path)
        area += size[0] * size[1]
        for g, (role, _ai, side) in enumerate(meta):
            net = binding.get(role)
            if net is None:
                continue
            for part in net.split("|"):
                fn = flat.nets.get(part)
                if fn is not None and getattr(fn, "scope", scope) != scope:
                    continue                     # a net inside the body, not the scope's
                # a `lanes A | B` pair rides one belt: one net in the spec (its parts' ends
                # together, so their shared tiles are no crowding)
                terms.setdefault(lane_of.get(part, part), []).append((idx, g, side == "out"))
    if module:
        frame = own_frame(flat.insts[scope])
        for key in ports_of(flat, scope):
            port = flat.ports[key]
            try:
                x, y, _out = _port_tile(port, frame, _port_choice(flat, key))
            except FragmentError as exc:
                notes.append(f"skip port {key}: {exc}")
                continue
            if (x, y) in on_ground:
                # 65-cliff: the port's tile is on the ground's blocked tiles: no belt can meet it
                # there; the net's end is unreached until the port moves (or the frame does)
                notes.append(f"port-on-ground {key}: its tile {x},{y} in the frame is blocked "
                             f"ground; move the port (@side[pos]) or the frame")
            port_tiles.add((x, y))
            idx = len(insts)
            insts.append(SpecInst(key, [([], [[(x, y)]])] * 4, (0, 0, 0), False))
            paths.append(None)
            for net in flat.nets.values():
                name = lane_of.get(net.name, net.name)
                if any(k == key for k, _i in net.drivers):
                    terms.setdefault(name, []).append((idx, 0, True))
                elif any(k == key for k, _i in net.consumers):
                    terms.setdefault(name, []).append((idx, 0, False))
    if not module:
        if plot is not None:
            box, box_from = (0, 0, int(plot[0]) - 1, int(plot[1]) - 1), "--plot"
        else:
            side = int(math.ceil(math.sqrt(3 * area))) + 2  # scan: a length
            x1 = y1 = side - 1
            for si in insts:
                if si.at is not None:
                    tiles = si.shapes[si.at[2]][0]
                    x1 = max(x1, si.at[0] + max((t[0] for t in tiles), default=0))
                    y1 = max(y1, si.at[1] + max((t[1] for t in tiles), default=0))
            box, box_from = (0, 0, x1, y1), "room for the instances"
    weights = _weights(flat, cat)
    pairs = set(lane_of.values())
    for pair in pairs:
        weights[pair] = max(weights.get(p, 1) for p in pair.split("|"))
    # rule 5: a pair's consumer belt ends keep the trunk root's room straight beyond them; the
    # number is lane physics (``lanephys.STEM``), read here and nowhere in the loop
    from . import lanephys
    nets = [SpecNet(n, weights.get(n, 1), ts, lanephys.STEM if n in pairs else 0)
            for n, ts in sorted(terms.items())
            if any(d for _i, _g, d in ts) and any(not d for _i, _g, d in ts)]
    if keep_out:
        blocked = sorted(set(blocked) | (set(keep_out) - port_tiles))
    spec = Spec(box, blocked, insts, nets, params or Params())
    return Built(spec, paths, notes, scope, box_from)


# -- source lines ---------------------------------------------------------------------------------
def hint_text(at):
    x, y, rot = at
    return f"@({x}, {y})" if int(rot) % 4 == 0 else f"@({x}, {y}, rot {int(rot) % 4})"


def _kind_end(line):
    """The index just past ``name = Kind<...>`` (or ``name = Kind``) on a source line."""
    m = re.match(r"\s*[A-Za-z_][\w]*\s*=\s*[A-Za-z_][\w]*", line)
    if not m:
        return None
    i = m.end()
    if i < len(line) and line[i] == "<":
        depth, quote = 0, None
        while i < len(line):
            c = line[i]
            if quote:
                if c == quote:
                    quote = None
            elif c in "\"'":
                quote = c
            elif c == "<":
                depth += 1
            elif c == ">":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
    return i


def hint_line(line, at):
    """``line`` (one instance's source line) with its ``@(x, y[, rot r])`` set to ``at``: an
    existing hint replaced in place, else one added after ``Kind<...>``; a trailing comment and
    the line's spacing kept."""
    text = hint_text(at)
    m = _HINT.search(line)
    if m:
        return line[:m.start()] + " " + text + line[m.end():]
    i = _kind_end(line)
    if i is None:
        return line.rstrip("\r\n") + " " + text + ("\n" if line.endswith("\n") else "")
    j = i
    while j < len(line) and line[j] == " ":
        j += 1
    if j < len(line) and line[j] not in "#\r\n":      # another token follows: the hint before it
        return line[:i] + " " + text + line[i:]
    if j < len(line) and line[j] == "#":                # a comment: the hint takes the gap
        return line[:i] + " " + text + " " + line[j:]
    return line[:i] + " " + text + line[j:]


def hint_placement(hint, frame):
    """(x, y, rot): the placement, origin cell and turn, of an instance whose hint, as the
    elaborator holds it, is ``hint`` and whose own frame is ``frame`` (first and last cells,
    unturned). The elaborator holds a turned instance's ``@(x, y, rot r)`` as a corner hint
    (``expand.origin_hints``): the first cell of its turned frame less the frame's own first
    cell. This is where the layout tools turn that hint into a placement, the one way in
    (``expand.origin_hint`` and ``expand.hint_transform``); an unturned hint is its origin."""
    from . import expand
    hint = (int(hint[0]), int(hint[1]), int(hint[2]) % 4 if len(hint) > 2 else 0)
    if not hint[2]:
        return hint
    t = expand.hint_transform(expand.origin_hint(hint, frame))
    return t.x, t.y, t.rot


def spec_hint(flat, cat, path, at):
    """The ``@(x, y[, rot r])`` to write for instance ``path`` that the layout placed at ``at``
    (x, y, rot: its origin cell and turn): the hint as the elaborator holds it
    (``expand.transform_hint``), as the designer writes it (``expand.designer_hint``: a box
    module's shift), with a single machine's origin cell (``expand.cell_of_hint``)."""
    from . import expand
    hint = expand.transform_hint(Transform(int(at[0]), int(at[1]), int(at[2])))
    return expand.cell_of_hint(flat, cat, path, expand.designer_hint(flat, path, hint))


def _module_file(path, module):
    """The file module ``module`` is written in: ``path`` or the import that brings it."""
    from . import lang, snapshot
    seen, todo = set(), [os.path.abspath(path)]
    while todo:
        p = todo.pop()
        if p in seen or not os.path.exists(p):
            continue
        seen.add(p)
        f = lang.parse(snapshot.read(p), p)
        if module in f.modules:
            return p
        for _names, rel, _line in f.imports:
            todo.append(os.path.abspath(os.path.join(os.path.dirname(p), rel)))
    return None


# -- the last build's facts (PLAN-ORGANIC R2, the reading side) --------------------------------
_CARRIERS = ("transport-belt", "underground-belt", "splitter")
_ROUTED = ("routed", "kept", "patched")


def real_costs(built, out, factory):
    """{spec net index: carriers} the last build laid for the spec's nets, read from the design
    database's net files (``out/design/<factory>/nets``, ``fkcore.design``: the status and the
    carriers the route step wrote per net, under the names the spec uses, at the top level and in
    module mode alike). A net it routed counts its belts, underground ends and splitters (0 when
    its ends met and nothing was laid); one it did not route (unrouted, held, skipped) or never
    saw is left out and keeps its estimate. Nothing is run: the build's output is read as it
    stands. -> (real, {spec net index: why} of the nets left out, the folder read)."""
    from . import design
    recs = design.read_all(out, factory)
    real, left = {}, {}
    for k, net in enumerate(built.spec.nets):
        rec = recs.get(net.name)
        if rec is None:
            left[k] = "not in the last build"
        elif rec["status"] in _ROUTED:
            real[k] = sum(1 for e in rec["ents"] if e.name.endswith(_CARRIERS))
        else:
            left[k] = rec["status"]
    return real, left, f"{os.path.basename(os.path.normpath(out))}/design/{factory}/nets"


def pressure_seed(built, out, factory, alpha):
    """[((x, y), milli-tiles)]: where the price field starts for ``--from``: the negotiation's
    history of the unit the spec lays out (``design.read_pressure``; the record's tiles are in
    the unit's own frame, the spec's box), ``alpha`` (what a sweep adds per belt of overuse) per
    round a tile was fought over. -> (seeds, one line saying what was read)."""
    from . import compiled, design
    rec = design.read_pressure(out, factory).get(built.scope)
    if rec is None:
        return [], ("no negotiation record" + (f" of {built.scope}" if built.scope else "")
                    + " (the route step writes design/" + factory
                    + "/pressure.json for the units it negotiates): the price field starts at zero")
    x0, y0 = built.spec.box[0], built.spec.box[1]
    seeds = [((int(x) + x0, int(y) + y0), int(round(float(v) * alpha)))  # scan: a price
             for x, y, v in rec.get("tiles", ())]
    seeds = [(t, p) for t, p in seeds if p > 0]
    rounds = f"{rec.get('rounds')} negotiation round{'s' if rec.get('rounds') != 1 else ''}"
    if seeds:
        note = f"{len(seeds)} tiles fought over in {rounds} seed the price field"
    else:
        note = f"no tile fought over in its {rounds}: the price field starts at zero"
    if built.scope and rec.get("key") and rec.get("module"):
        cur = compiled.current(out, rec["module"])
        if cur is not None and cur != rec["key"]:
            note += " (the unit's inside changed since: the store's current key differs)"
    return seeds, note


# -- the command ----------------------------------------------------------------------------------
def _plot_of(path, flat):
    """(w, h) of this module's plot from the surface file beside the design, or None."""
    from . import surface as surfacemod
    folder = os.path.dirname(os.path.abspath(path))
    module = os.path.splitext(os.path.basename(path))[0]
    try:
        sf = surfacemod.load_game(folder)
    except (surfacemod.SurfaceError, OSError):
        return None
    for p in sf.places.values():
        if p.module == module and getattr(p, "lifecycle", None) != "retired":
            return int(p.w), int(p.h)
    return None


def layout_file(path, flat, cat, module=None, all_=False, write=False, sweeps=None, plot=None,
                from_out=None, avoid="", within=""):
    """-> (the report lines, exit code). The report: a head line, one source line per instance
    placed, the check lines, the routability report, the timing line. ``from_out`` (the last
    build's ``out`` folder): the round runs from that build: its real carriers per net stand for
    the relaxed ``before`` in the report (real -> estimated; a net it did not route keeps its
    estimate), its negotiation history seeds the price field, and the placed instances move
    (``all_``)."""
    if plot is None and not module:
        plot = _plot_of(path, flat)
    # PLAN-FOOTPRINT wave 2: --avoid / --within footprints, as tiles of the frame laid out
    try:
        keep_out, fp_lines = footprint_ground(path, flat, cat, module, plot, avoid, within)
    except ValueError as exc:
        return [f"layout {flat.name}: {exc}"], 2
    # PLAN-ORGANIC part T: a scope that holds sealed modules without a hint is the world placer's
    # (fkcore.territory: seeds with an area need, their territories a power diagram); the
    # instance placer below keeps everything else
    from . import territory
    scope = territory.world_scope(flat, module, all_)
    if scope is not None:
        got, code = territory.layout_world(path, flat, cat, scope, all_, write, sweeps, plot,
                                           keep_out)
        return got[:1] + [f"  {ln}" for ln in fp_lines] + got[1:], code
    params = Params() if sweeps is None else Params(sweeps=int(sweeps))
    if from_out is not None:
        all_ = True              # a round of the loop moves what the last round placed
    # 43-hull (H5): module mode lays the inside out in the declared or assigned frame, never in
    # the hull it achieved last (fkcore.hull: the scope being laid out skips its hull)
    from .hull import laying_out
    laying_out(flat, module)
    # 65-cliff: a module laid out in a design that stands on a surface with a terrain sees the
    # world ground under its placed instances (a paper module file has no plot: nothing read)
    ground = None
    if module:
        on_plot, tname, terrain, _tnotes = territory.surface_terrain(path)
        if terrain is not None:
            ground = instance_ground(flat, cat, module, terrain, on_plot, tname)
    else:
        # PLAN-FOOTPRINT wave 2 (the open question of wave 1, true): the top level's instance
        # placer never saw the terrain; its plot's blocked ground (water, cliffs, what stands)
        # is kept clear now, as module mode's is
        tg = territory.surface_ground(path, flat)
        if tg.loaded and tg.blocked:
            keep_out = frozenset(keep_out) | frozenset(tg.blocked)
            fp_lines = [f"ground: {len(tg.blocked)} blocked tiles of {tg.terrain} in the plot "
                        "kept clear"] + fp_lines
    try:
        built = build_spec(flat, cat, module, all_, plot, params, ground, keep_out)
    except ValueError as exc:
        return [f"layout {flat.name}: {exc}"], 2
    built.notes[:0] = fp_lines
    spec = built.spec
    pnote = ""
    if from_out is not None:
        spec.price, pnote = pressure_seed(built, from_out, flat.name, params.alpha)
    t0 = time.perf_counter()
    res = place(spec)
    took = time.perf_counter() - t0
    src = (_module_file(path, module) if module else None) or os.path.abspath(path)
    with open(src, encoding="utf-8") as fh:
        lines = fh.read().splitlines(keepends=True)
    placed, kept, fixed, nofit, changes = [], 0, 0, [], {}
    for k, si in enumerate(spec.insts):
        p = built.paths[k]
        if p is None:
            continue
        inst = flat.insts[p]
        if res.at[k] is None:
            nofit.append(p)
            continue
        if not si.movable:
            fixed += 1
            continue
        if si.at is not None and tuple(res.at[k]) == tuple(si.at):
            kept += 1
            continue
        line_no = inst.line
        old = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        new = hint_line(old, spec_hint(flat, cat, p, res.at[k]))
        placed.append((p, new.rstrip("\r\n").strip()))
        changes[line_no] = (old, new)
    fw, fh = cells.box_size(spec.box)
    n_inst = len([p for p in built.paths if p is not None])
    out = [f"layout {flat.name}{' ' + module if module else ''}: {n_inst} instances, "
           f"{len(placed)} placed now, {kept} kept, {fixed} fixed; {len(spec.nets)} nets; "
           f"frame {fw}x{fh} ({built.box_from})"]
    for _p, text in placed:
        out.append(f"  {text}")
    for p in nofit:
        out.append(f"  no-fit {p}: fits nowhere in the {fw}x{fh} frame with what stands")
    for note in built.notes:
        out.append(f"  {note}")
    before = sum(c for c in res.before if c >= 0)
    after = sum(c for c in res.after if c >= 0)
    unreached = sorted({spec.nets[n].name for n, _t in res.unreached})
    reach = "every net reaches its consumers" if not unreached else \
        f"{len(unreached)} nets with an unreached consumer: {', '.join(unreached)}"
    hot = ""
    if res.hot:
        hot = ": " + ", ".join(f"{x},{y} x{u}" for (x, y), u in res.hot[:8]) \
            + (" ..." if len(res.hot) > 8 else "")
    head = f"estimated belts {before // MILLI} -> {after // MILLI}"
    if from_out is not None:
        real, left, source = real_costs(built, from_out, flat.name)
        if real:
            start = sum(real.get(n, max(0, res.before[n]) // MILLI) for n in range(len(spec.nets)))
            head = f"real belts {start} -> estimated {after // MILLI}"
            why = ""
            if left:
                why = "; " + ", ".join(f"{spec.nets[n].name} ({w})" for n, w in sorted(left.items())) \
                    + (" keep their estimate" if len(left) > 1 else " keeps its estimate")
            out.append(f"  from {source}: {len(real)} of {len(spec.nets)} nets routed by the last "
                       f"build{why}; {pnote}")
            out.append("  per net, real -> estimated: "
                       + ", ".join(f"{spec.nets[n].name} {real[n]} -> {max(0, res.after[n]) // MILLI}"
                                   for n in sorted(real)))
        else:
            out.append(f"  from {from_out}: no net of {flat.name} was built there ({source}); "
                       f"{pnote}")
    out.append(f"  {head} over {len(spec.nets)} "
               f"nets; {reach}; {len(res.hot)} hot tiles{hot}; {res.sweeps} sweeps")
    out.append(f"  took {took:.1f} s ({which()})")
    if write and changes:
        for line_no, (_old, new) in changes.items():
            lines[line_no - 1] = new
        with open(src, "w", encoding="utf-8", newline="") as fh:
            fh.write("".join(lines))
        out.append(f"  wrote {len(changes)} hints into {src}")
    elif write:
        out.append("  nothing to write")
    return out, 0


def main(a, flat, cat):
    """``fk layout FILE [MODULE] [--all] [--write] [--sweeps N] [--plot WxH] [--from [OUT]]``;
    ``--from`` moves the placed instances too (a round of the loop)."""
    plot = None
    if getattr(a, "plot", None):
        try:
            w, h = a.plot.lower().split("x")
            plot = (int(w), int(h))
        except ValueError:
            raise SystemExit("error: --plot WxH")
    from_out = getattr(a, "from_out", None)
    if from_out is not None and not os.path.isabs(from_out):
        from_out = os.path.join(os.path.dirname(os.path.abspath(a.file)), from_out)
    lines, code = layout_file(a.file, flat, cat, a.module, a.all, a.write, a.sweeps, plot,
                              from_out, getattr(a, "avoid", "") or "",
                              getattr(a, "within", "") or "")
    print("\n".join(lines))
    return code
