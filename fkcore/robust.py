"""fkcore.robust: how well a power network stands the loss of a pole (PLAN-POWER P7, Rory
2026-11-12: "some level of robustness option").

Poles are connected when they stand within wire reach of each other (Rory 11-12: "Wires dont
matter, use the distance to consider poles connected"), the reach graph ``cover`` judges on, one
power domain apart from another. One root never goes: the world grid's poles (``power.Root``,
one network by the game's id) and every pole whose supply area holds a grid source (a generator,
solar panel, accumulator) hang off it.

The measures (``cover power --robust`` / ``--area`` / ``--seed``):

- **a loss**: a pole goes and takes the poles round it with it (Rory 11-12: "change our definition
  of 'remove a pole' to include removing any other pole within reach of it too"): every pole in
  wire reach of it, or with ``--area N`` every pole in the box N tiles wide centred on it (Rory:
  "we might just end up with a truss if we do that so the area we block out might have to be
  quite large, like 30 to 50 tiles"). A pole beside the lost one goes with it, so a bypass has
  to go round the whole area: the first P7, one pole at a time, only doubled the poles up.
- **stranded draw** of a loss: the draw that goes dark, less the loads only the lost poles cover
  (those go whatever the other poles do). A load is dark when none of its poles is joined to the
  root any more. A network with no root at all is taken as fed through its heaviest part (by
  draw): Rory's "the smaller part".
- **tier 1**: no loss strands anything. (Tier 2, two losses at once, is withdrawn: n^2 checks,
  and with the poles round it gone one loss already takes several poles.)
- **budget x%**: no loss strands more than x% of the draw the network powers.
- **seed X,Y**: a cell; for every r, the poles within the box of radius r round the seed cell's
  centre (box distance: the square of the supply areas and of the robots' build areas) are one
  network, so a design
  built, or grown, outward from the seed is powered at every step. It says nothing about loss: a
  chain grown outward from the seed passes it and fails tier 1.

The poles are any objects with ``x2``, ``y2`` (twice the pole's centre, in integers: SPEC G6,
``cells.centre2``), ``supply``, ``reach`` and optionally ``dom`` (a power domain: poles of two
domains never join) and ``grid`` (a world network id). Every distance worked out here is doubled
as the centres are; ``supply``, ``reach`` and an area's width stay in tiles. A load or a source
is a box, its first and last cells. Pure, stdlib only, deterministic: the same poles in the same
order give the same answer.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import cells
from .spots import overlap as _overlap

__all__ = ["Spec", "parse", "Net", "Fault", "SeedSplit", "MAX_TIER", "seed2"]

_EPS = 1e-9
#: tiers offered: tier 2 (two losses at once) is n^2 checks (P7, 11-12)
MAX_TIER = 1


@dataclass(frozen=True)
class Spec:
    """What the build script asked for: ``tier`` (0 none, 1), ``budget`` (a fraction of the
    draw one loss may strand, None for none), ``seed`` (a cell (x, y) in the factory frame,
    "grid" for the ``power grid`` pole, None for none), ``area`` (the width in tiles of the box a loss
    blanks, None for the poles in wire reach of the lost one)."""
    tier: int = 0
    budget: float | None = None
    seed: object = None
    area: float | None = None

    def __bool__(self):
        return bool(self.tier) or self.budget is not None or self.seed is not None

    @property
    def loss(self):
        """True when a loss measure (tier or budget) is asked for."""
        return bool(self.tier) or self.budget is not None

    def text(self):
        parts = []
        if self.tier:
            parts.append(f"tier {self.tier}")
        if self.budget is not None:
            parts.append(f"budget {_pct(self.budget)}")
        if self.area is not None and self.loss:
            parts.append(f"area {_num(self.area)}")
        if self.seed is not None:
            parts.append("seed " + ("grid" if self.seed == "grid"
                                    else f"{self.seed[0]},{self.seed[1]}"))
        return ", ".join(parts)


def parse(robust=None, seed=None, area=None):
    """``--robust``, ``--seed`` and ``--area`` as a :class:`Spec`. ``robust``: None, True (the
    flag alone: tier 1), "1" or "x%"; ``seed``: None, True (the flag alone: the ``power grid``
    pole) or "X,Y", a cell (a fraction is an error); ``area``: None or a width in tiles (alone, it asks for tier 1). ValueError
    says what is wrong."""
    tier, budget = 0, None
    width = None
    if area is not None:
        try:
            width = float(area)
        except (TypeError, ValueError):
            raise ValueError(f"--area {area}: the width in tiles of the box a loss blanks, "
                             "like 40") from None
        if not width > 0:
            raise ValueError(f"--area {area}: a width over 0 tiles")
        if robust is None:
            robust = True
    if robust is True:
        tier = 1
    elif robust is not None:
        w = str(robust).strip()
        if w.endswith("%"):
            try:
                x = float(w[:-1])
            except ValueError:
                raise ValueError(f"--robust {w}: a budget is a percentage, like 5%") from None
            if not 0.0 <= x < 100.0:
                raise ValueError(f"--robust {w}: a budget is at least 0% and under 100%")
            budget = x / 100.0
        else:
            try:
                tier = int(w)
            except ValueError:
                raise ValueError(f"--robust {w}: tier 1 or a budget like 5%") from None
            if not 1 <= tier <= MAX_TIER:
                raise ValueError(f"--robust {w}: tier 1 is offered (a loss takes the poles round "
                                 "the lost one, --area N widens it; two losses at once are n^2 "
                                 "checks); or a budget like 5%")
    at = None
    if seed is True or (isinstance(seed, str) and seed.strip().lower() == "grid"):
        at = "grid"
    elif seed is not None:
        bits = str(seed).replace(" ", "").split(",")
        try:
            if len(bits) != 2:
                raise ValueError
            at = tuple(int(b) for b in bits)
        except ValueError:
            raise ValueError(f"--seed {seed}: X,Y, a cell in the factory's frame (whole numbers), "
                             "or grid") from None
    return Spec(tier, budget, at, width)


def _pct(f):
    v = round(f * 100.0, 1)                  # scan: a percentage
    return f"{int(v) if float(v).is_integer() else v}%"


def _num(v):
    v = round(float(v), 2)                   # scan: a printed number
    return str(int(v)) if v.is_integer() else f"{v:g}"


def _watts(w):
    if w >= 1e6:
        return f"{w / 1e6:.3g} MW"
    return f"{w / 1e3:.3g} kW"


def _wired(a, b):
    limit = min(a.reach, b.reach)
    dx, dy = a.x2 - b.x2, a.y2 - b.y2
    return dx * dx + dy * dy <= (2 * (limit + _EPS)) ** 2


def seed2(seed):
    """Twice the centre of the seed cell."""
    return cells.centre2(tuple(seed))


def box_distance(p, s2):
    """The box (Chebyshev) distance of a pole from the doubled point ``s2``, doubled."""
    return max(abs(p.x2 - s2[0]), abs(p.y2 - s2[1]))


@dataclass
class Fault:
    """A loss that strands draw beyond the lost poles' own: ``pole`` (an index of the net's poles,
    the one lost), ``gone`` (every pole the loss takes, ``pole`` among them), ``loads`` (indices
    of the net's loads gone dark), ``watts``, ``cut`` (the poles cut off from the fed side),
    ``fed`` (the poles still fed)."""
    pole: int
    gone: list
    loads: list
    watts: float
    cut: list
    fed: list = field(default_factory=list)

    @property
    def key(self):
        return (self.pole,)


@dataclass
class SeedSplit:
    """The first box round the seed whose poles are not one network: ``r2`` its radius, doubled
    (half tiles), ``main`` the poles of the seed's network inside it, ``apart`` those of another
    network inside it."""
    r2: float
    main: list
    apart: list


class Net:
    """The reach graph of ``poles`` with a root, and the loads they power.

    ``loads``: [(box, watts)] the built loads (box = (x0, y0, x1, y1), first and last cells);
    ``sources``: [box] the grid sources (their poles join the root); ``absent``: indices of
    poles that do not stand (DNP poles: laid out, not built)."""

    def __init__(self, poles, loads, sources=(), absent=()):
        self.poles = list(poles)
        self.loads = list(loads)
        absent = set(absent)
        n = len(self.poles)
        self.R = n
        self.adj = [[] for _ in range(n + 1)]
        self.here = [i not in absent for i in range(n)]
        cell = max([p.reach for p in self.poles] + [1.0]) + _EPS
        cell2 = 2 * cell                         # a grid cell, in the doubled centres' units
        grid = {}
        for i, p in enumerate(self.poles):
            if self.here[i]:
                grid.setdefault((math.floor(p.x2 / cell2), math.floor(p.y2 / cell2)),  # scan: reach buckets
                                []).append(i)
        for (cx, cy), cell_poles in sorted(grid.items()):
            near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    for j in grid.get((cx + dx, cy + dy), ())]
            for i in cell_poles:
                for j in near:
                    if j > i and getattr(self.poles[i], "dom", None) == \
                            getattr(self.poles[j], "dom", None) \
                            and _wired(self.poles[i], self.poles[j]):
                        self.adj[i].append(j)
                        self.adj[j].append(i)
        self._bucket, self._buckets = cell, grid
        self._reach = cell - _EPS
        rooted = set()
        for i, p in enumerate(self.poles):
            if not self.here[i]:
                continue
            if getattr(p, "grid", None) is not None:
                rooted.add(i)
            elif any(_overlap(r, p.x2, p.y2, p.supply) for r in sources):
                rooted.add(i)
        for i in sorted(rooted):
            self.adj[i].append(n)
            self.adj[n].append(i)
        for a in self.adj:
            a.sort()
        self.rooted = rooted
        # which standing poles power each load, and each pole's loads
        self.cov = []
        self.of = [[] for _ in range(n)]
        # buckets 16 tiles wide (32 doubled units) of the poles' centres, and a load's scan
        # over the buckets its box, grown by the longest supply, reaches
        sgrid = {}
        S2 = 32
        for i, p in enumerate(self.poles):
            if self.here[i]:
                sgrid.setdefault((math.floor(p.x2 / S2), math.floor(p.y2 / S2)),  # scan: reach buckets
                                 []).append(i)
        reach2 = 2 * max([p.supply for p in self.poles] + [0.0])
        for li, (rect, _w) in enumerate(self.loads):
            x0, y0, x1, y1 = rect
            got = []
            for bx in range(math.floor((2 * x0 - reach2) / S2),  # scan: reach buckets
                            math.floor((2 * x1 + 2 + reach2) / S2) + 1):  # scan: reach buckets
                for by in range(math.floor((2 * y0 - reach2) / S2),  # scan: reach buckets
                                math.floor((2 * y1 + 2 + reach2) / S2) + 1):  # scan: reach buckets
                    for i in sgrid.get((bx, by), ()):
                        p = self.poles[i]
                        if _overlap(rect, p.x2, p.y2, p.supply):
                            got.append(i)
            got.sort()
            self.cov.append(got)
            for i in got:
                self.of[i].append(li)
        # the networks no root reaches with every pole standing: each is taken as fed through
        # its heaviest part when one of its poles goes
        self._rootless = []
        rooted_net = self._from_root(frozenset())
        self._rootless = self._parts(frozenset(), {i for i in range(n) if self.here[i]
                                                   and i not in rooted_net})
        self._live0 = self.live(frozenset())
        self.powered = [li for li, c in enumerate(self.cov) if any(i in self._live0 for i in c)]
        self.total = sum(self.loads[li][1] for li in self.powered)

    # -- what is fed ------------------------------------------------------------------------------
    def _parts(self, gone, start_set):
        """Components of the standing poles minus ``gone`` among ``start_set`` (no root)."""
        seen, parts = set(), []
        for s in sorted(start_set):
            if s in seen:
                continue
            seen.add(s)
            part, stack = [s], [s]
            while stack:
                a = stack.pop()
                for b in self.adj[a]:
                    if b == self.R or b in gone or b in seen or b not in start_set:
                        continue
                    seen.add(b)
                    part.append(b)
                    stack.append(b)
            parts.append(sorted(part))
        return parts

    def _weight(self, part):
        ls = {li for i in part for li in self.of[i]}
        return (sum(self.loads[li][1] for li in ls), len(ls))

    def _from_root(self, gone):
        out, stack = set(), [self.R]
        seen = {self.R}
        while stack:
            a = stack.pop()
            for b in self.adj[a]:
                if b in seen or b in gone:
                    continue
                seen.add(b)
                out.add(b)
                stack.append(b)
        return out

    def live(self, gone):
        """Indices of the standing poles that are fed without ``gone``: joined to the root, and of
        each network no root reaches (with every pole standing), its heaviest part without
        ``gone`` (by draw, then load count, then the smallest index)."""
        out = self._from_root(gone)
        for comp in self._rootless:
            cset = {i for i in comp if i not in gone}
            if not cset:
                continue
            parts = self._parts(gone, cset)
            best = max(parts, key=lambda p: (self._weight(p), -p[0]))
            out |= set(best)
        return out

    def lost(self, gone):
        """(the loads fed with every pole standing that no fed pole powers without ``gone``,
        other than those all of whose poles are in ``gone``; the fed poles without ``gone``)."""
        live = self.live(gone)
        dead = [i for i in self._live0 if i not in live]
        cand = sorted({li for i in dead for li in self.of[i]})
        out = []
        for li in cand:
            c = self.cov[li]
            if all(i in gone for i in c):
                continue
            if not any(i in live for i in c):
                out.append(li)
        return out, live

    # -- articulation -----------------------------------------------------------------------------
    def cut_poles(self, gone=frozenset()):
        """The standing poles (never the root) whose loss splits the graph without ``gone``:
        Tarjan's articulation points, iterative, in index order."""
        n = len(self.poles) + 1
        disc, low = [-1] * n, [0] * n
        out, t = set(), 0
        for s in [self.R] + list(range(len(self.poles))):
            if disc[s] != -1 or s in gone or (s != self.R and not self.here[s]):
                continue
            disc[s] = low[s] = t
            t += 1
            kids = 0
            stack = [(s, -1, iter(self.adj[s]))]
            while stack:
                a, par, it = stack[-1]
                pushed = False
                for b in it:
                    if b in gone or (b != self.R and not self.here[b]):
                        continue
                    if disc[b] == -1:
                        disc[b] = low[b] = t
                        t += 1
                        if a == s:
                            kids += 1
                        stack.append((b, a, iter(self.adj[b])))
                        pushed = True
                        break
                    if b != par:
                        low[a] = min(low[a], disc[b])
                if pushed:
                    continue
                stack.pop()
                if par != -1:
                    low[par] = min(low[par], low[a])
                    if par != s and low[a] >= disc[par]:
                        out.add(par)
            if kids > 1:
                out.add(s)
        out.discard(self.R)
        return sorted(out)

    def area(self, v, width=None):
        """The poles a loss of ``v`` takes (Rory 11-12): ``v`` and every standing pole in wire
        reach of it, or with ``width`` every standing pole in the box ``width`` tiles wide centred
        on it. The world grid's poles never go."""
        if width is None:
            near = [u for u in self.adj[v] if u != self.R]
        else:
            h2 = width                               # half the width, doubled
            p = self.poles[v]
            c2 = 2 * self._bucket
            lim = 2 * (width / 2.0 + _EPS)  # scan: half the width, doubled (a reach)
            near = [u for cx in range(math.floor((p.x2 - h2) / c2),  # scan: reach buckets
                                      math.floor((p.x2 + h2) / c2) + 1)  # scan: reach buckets
                    for cy in range(math.floor((p.y2 - h2) / c2),  # scan: reach buckets
                                    math.floor((p.y2 + h2) / c2) + 1)  # scan: reach buckets
                    for u in self._buckets.get((cx, cy), ())
                    if abs(self.poles[u].x2 - p.x2) <= lim
                    and abs(self.poles[u].y2 - p.y2) <= lim]
        return frozenset([v] + [u for u in near if self.here[u]
                                and getattr(self.poles[u], "grid", None) is None])

    def _splits(self, gone, v, width):
        """False when the standing poles next to ``gone`` stay joined to each other without it
        through poles near ``v`` (a join near is a join anywhere); True when they may not, and
        the whole network has to be looked at."""
        edge = set()
        for g in gone:
            for w in self.adj[g]:
                if w not in gone:
                    edge.add(w)
        if len(edge) <= 1:
            return False
        p = self.poles[v]
        win2 = 2 * ((width / 2.0 if width is not None else self._reach) + 3 * self._reach)  # scan: a reach
        start = next(iter(edge))
        seen, stack = {start}, [start]
        left = len(edge) - 1
        while stack and left:
            a = stack.pop()
            for b in self.adj[a]:
                if b in seen or b in gone:
                    continue
                if b != self.R:
                    q = self.poles[b]
                    if abs(q.x2 - p.x2) > win2 or abs(q.y2 - p.y2) > win2:
                        continue
                seen.add(b)
                if b in edge:
                    left -= 1
                stack.append(b)
        return left > 0

    def faults(self, spec):
        """The losses (each fed pole with the poles round it, :meth:`area`) that break ``spec``'s
        tier or budget, worst first (the most draw, the most loads, then index order)."""
        if not spec.loss:
            return []
        one = []
        for v in sorted(self._live0):
            if not self.can_go(v):
                continue
            gone = self.area(v, spec.area)
            if not self._splits(gone, v, spec.area):
                continue
            ls, live = self.lost(gone)
            if ls:
                one.append(self._fault(v, ls, live, gone))
        out = []
        if spec.tier:
            out = list(one)
        if spec.budget is not None:
            out += [f for f in one if self.over_budget(f, spec) and f not in out]
        out.sort(key=lambda f: (-f.watts, -len(f.loads), f.pole))
        return out

    def can_go(self, i):
        """A fed pole of the design: the world grid's poles are the root's, never lost here
        (nothing the design lays can stand in for them)."""
        return i in self._live0 and getattr(self.poles[i], "grid", None) is None

    def _fault(self, v, ls, live, gone):
        cut = sorted(i for i in self._live0 if i not in live and i not in gone)
        return Fault(v, sorted(gone), ls, sum(self.loads[li][1] for li in ls), cut, sorted(live))

    def over_budget(self, f, spec):
        if spec.budget is None:
            return False
        if self.total > 0:
            return f.watts > spec.budget * self.total + _EPS
        return len(f.loads) > spec.budget * max(1, len(self.powered)) + _EPS

    def worst(self, width=None):
        """The loss that strands the most draw beyond the lost poles' own (a :class:`Fault`),
        None when none strands anything."""
        got = self.faults(Spec(tier=1, area=width))
        return got[0] if got else None

    # -- the seed ---------------------------------------------------------------------------------
    def seed_split(self, seed):
        """The first box round the centre of the ``seed`` cell (radius r, growing) whose standing
        poles are not one network, as a :class:`SeedSplit`; None when every box is one. The world
        grid's poles of one id count as joined (the world joins them outside the box)."""
        s2 = seed2(seed)
        order = sorted((box_distance(self.poles[i], s2), i) for i in range(len(self.poles))
                       if self.here[i])
        parent = {}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        comps, first_of_grid, k = 0, {}, 0
        while k < len(order):
            r = order[k][0]
            while k < len(order) and order[k][0] <= r + 2 * _EPS:
                i = order[k][1]
                parent[i] = i
                comps += 1
                for j in self.adj[i]:
                    if j != self.R and j in parent:
                        a, b = find(i), find(j)
                        if a != b:
                            parent[max(a, b)] = min(a, b)
                            comps -= 1
                g = getattr(self.poles[i], "grid", None)
                if g is not None:
                    if g in first_of_grid:
                        a, b = find(i), find(first_of_grid[g])
                        if a != b:
                            parent[max(a, b)] = min(a, b)
                            comps -= 1
                    else:
                        first_of_grid[g] = i
                k += 1
            if comps > 1:
                inside = [i for _d, i in order[:k]]
                home = find(order[0][1])
                main = [i for i in inside if find(i) == home]
                # the other network nearest the seed is the one to join next
                other = min((i for i in inside if find(i) != home),
                            key=lambda i: (box_distance(self.poles[i], s2), i))
                apart = [i for i in inside if find(i) == find(other)]
                return SeedSplit(r, sorted(main), sorted(apart))
        return None

    # -- words ------------------------------------------------------------------------------------
    def share(self, f):
        if self.total > 0:
            return f"{_watts(f.watts)}, {_pct(f.watts / self.total)} of {_watts(self.total)}"
        return f"{len(f.loads)} of {len(self.powered)} loads"
