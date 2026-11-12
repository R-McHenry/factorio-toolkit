"""fkcore.robust: how well a power network stands the loss of a pole (PLAN-POWER P7, Rory
2026-11-12: "some level of robustness option").

Poles are connected when they stand within wire reach of each other (Rory 11-12: "Wires dont
matter, use the distance to consider poles connected"), the reach graph ``cover`` judges on, one
power domain apart from another. One root never goes: the world grid's poles (``power.Root``,
one network by the game's id) and every pole whose supply area holds a grid source (a generator,
solar panel, accumulator) hang off it.

The measures (``cover power --robust`` / ``--seed``):

- **stranded draw** of a pole: the draw that goes dark when it goes, less the loads only its own
  supply area covers (those go whatever the other poles do). A load is dark when none of its
  poles is joined to the root any more. A network with no root at all is taken as fed through
  its heaviest part (by draw): Rory's "the smaller part".
- **tier 1**: no pole strands anything. **tier 2**: tier 1 holds with any one pole gone too, so
  any two poles can go and only what they alone cover goes dark.
- **budget x%**: no pole strands more than x% of the draw the network powers.
- **seed X,Y**: for every r, the poles within the box of radius r round the seed (box distance:
  the square of the supply areas and of the robots' build areas) are one network, so a design
  built, or grown, outward from the seed is powered at every step. It says nothing about loss: a
  chain grown outward from the seed passes it and fails tier 1.

The poles are any objects with ``x``, ``y``, ``supply``, ``reach`` and optionally ``dom`` (a power
domain: poles of two domains never join) and ``grid`` (a world network id). Pure, stdlib only,
deterministic: the same poles in the same order give the same answer.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = ["Spec", "parse", "Net", "Fault", "SeedSplit", "MAX_TIER"]

_EPS = 1e-9
#: tiers offered: tier 3 is n^2 passes and about one more layer of poles (PLAN-POWER P7)
MAX_TIER = 2


@dataclass(frozen=True)
class Spec:
    """What the build script asked for: ``tier`` (0 none, 1, 2), ``budget`` (a fraction of the
    draw one pole may strand, None for none), ``seed`` ((x, y) in the factory frame, "grid" for
    the ``power grid`` pole, None for none)."""
    tier: int = 0
    budget: float | None = None
    seed: object = None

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
        if self.seed is not None:
            parts.append("seed " + ("grid" if self.seed == "grid"
                                    else f"{_num(self.seed[0])},{_num(self.seed[1])}"))
        return ", ".join(parts)


def parse(robust=None, seed=None):
    """``--robust`` and ``--seed`` as a :class:`Spec`. ``robust``: None, True (the flag alone:
    tier 1), "1", "2" or "x%"; ``seed``: None, True (the flag alone: the ``power grid`` pole) or
    "X,Y". ValueError says what is wrong."""
    tier, budget = 0, None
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
                raise ValueError(f"--robust {w}: a tier (1 or 2) or a budget like 5%") from None
            if not 1 <= tier <= MAX_TIER:
                raise ValueError(f"--robust {w}: tiers 1 and 2 are offered (tier 3 is n^2 "
                                 "passes and about one more layer of poles); or a budget like 5%")
    at = None
    if seed is True or (isinstance(seed, str) and seed.strip().lower() == "grid"):
        at = "grid"
    elif seed is not None:
        bits = str(seed).replace(" ", "").split(",")
        try:
            if len(bits) != 2:
                raise ValueError
            at = (float(bits[0]), float(bits[1]))
        except ValueError:
            raise ValueError(f"--seed {seed}: X,Y in the factory's frame, or grid") from None
    return Spec(tier, budget, at)


def _pct(f):
    v = round(f * 100.0, 1)
    return f"{int(v) if float(v).is_integer() else v}%"


def _num(v):
    v = round(float(v), 2)
    return str(int(v)) if v.is_integer() else f"{v:g}"


def _watts(w):
    if w >= 1e6:
        return f"{w / 1e6:.3g} MW"
    return f"{w / 1e3:.3g} kW"


def _overlap(rect, px, py, s):
    x0, x1, y0, y1 = rect
    return x0 < px + s and x1 > px - s and y0 < py + s and y1 > py - s


def _wired(a, b):
    limit = min(a.reach, b.reach)
    dx, dy = a.x - b.x, a.y - b.y
    return dx * dx + dy * dy <= (limit + _EPS) ** 2


def box_distance(p, seed):
    """The box (Chebyshev) distance of a pole from the seed."""
    return max(abs(p.x - seed[0]), abs(p.y - seed[1]))


@dataclass
class Fault:
    """A pole whose loss strands draw beyond its own: ``pole`` (an index of the net's poles),
    ``also`` (tier 2: the pole gone with it, else None), ``loads`` (indices of the net's loads
    gone dark), ``watts``, ``cut`` (the poles cut off from the fed side), ``fed`` (the poles still
    fed)."""
    pole: int
    also: int | None
    loads: list
    watts: float
    cut: list
    fed: list = field(default_factory=list)

    @property
    def key(self):
        return (self.pole, self.also)


@dataclass
class SeedSplit:
    """The first box round the seed whose poles are not one network: ``r`` its radius, ``main``
    the poles of the seed's network inside it, ``apart`` those of another network inside it."""
    r: float
    main: list
    apart: list


class Net:
    """The reach graph of ``poles`` with a root, and the loads they power.

    ``loads``: [(rect, watts)] the built loads (rect = (x0, x1, y0, y1) half-open tiles);
    ``sources``: [rect] the grid sources (their poles join the root); ``absent``: indices of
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
        grid = {}
        for i, p in enumerate(self.poles):
            if self.here[i]:
                grid.setdefault((math.floor(p.x / cell), math.floor(p.y / cell)), []).append(i)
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
        rooted = set()
        for i, p in enumerate(self.poles):
            if not self.here[i]:
                continue
            if getattr(p, "grid", None) is not None:
                rooted.add(i)
            elif any(_overlap(r, p.x, p.y, p.supply) for r in sources):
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
        sgrid = {}
        S = 16
        for i, p in enumerate(self.poles):
            if self.here[i]:
                sgrid.setdefault((math.floor(p.x / S), math.floor(p.y / S)), []).append(i)
        reach = max([p.supply for p in self.poles] + [0.0])
        for li, (rect, _w) in enumerate(self.loads):
            x0, x1, y0, y1 = rect
            got = []
            for bx in range(math.floor((x0 - reach) / S), math.floor((x1 + reach) / S) + 1):
                for by in range(math.floor((y0 - reach) / S), math.floor((y1 + reach) / S) + 1):
                    for i in sgrid.get((bx, by), ()):
                        p = self.poles[i]
                        if _overlap(rect, p.x, p.y, p.supply):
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

    def faults(self, spec):
        """The poles whose loss breaks ``spec``'s tier or budget, worst first (the most draw,
        the most loads, then index order). Tier 2's are looked for only when tier 1 holds."""
        if not spec.loss:
            return []
        one = []
        for v in self.cut_poles():
            if not self.can_go(v):
                continue
            ls, live = self.lost(frozenset({v}))
            if ls:
                one.append(self._fault(v, None, ls, live, frozenset({v})))
        out = []
        if spec.tier:
            out = list(one)
        if spec.budget is not None:
            out += [f for f in one if self.over_budget(f, spec) and f not in out]
        if spec.tier >= 2 and not one:
            for u in sorted(i for i in self._live0 if self.can_go(i)):
                g = frozenset({u})
                for v in self.cut_poles(g):
                    if not self.can_go(v):
                        continue
                    ls, live = self.lost(g | {v})
                    if ls:
                        out.append(self._fault(v, u, ls, live, g | {v}))
        out.sort(key=lambda f: (-f.watts, -len(f.loads), f.pole, -1 if f.also is None else f.also))
        return out

    def can_go(self, i):
        """A fed pole of the design: the world grid's poles are the root's, never lost here
        (nothing the design lays can stand in for them)."""
        return i in self._live0 and getattr(self.poles[i], "grid", None) is None

    def _fault(self, v, u, ls, live, gone):
        cut = sorted(i for i in self._live0 if i not in live and i not in gone)
        return Fault(v, u, ls, sum(self.loads[li][1] for li in ls), cut, sorted(live))

    def over_budget(self, f, spec):
        if spec.budget is None:
            return False
        if self.total > 0:
            return f.watts > spec.budget * self.total + _EPS
        return len(f.loads) > spec.budget * max(1, len(self.powered)) + _EPS

    def worst(self):
        """The pole whose loss strands the most draw beyond its own (a :class:`Fault`), None when
        none strands anything."""
        got = self.faults(Spec(tier=1))
        return got[0] if got else None

    # -- the seed ---------------------------------------------------------------------------------
    def seed_split(self, seed):
        """The first box round ``seed`` (radius r, growing) whose standing poles are not one
        network, as a :class:`SeedSplit`; None when every box is one. The world grid's poles of
        one id count as joined (the world joins them outside the box)."""
        order = sorted((box_distance(self.poles[i], seed), i) for i in range(len(self.poles))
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
            while k < len(order) and order[k][0] <= r + _EPS:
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
                            key=lambda i: (box_distance(self.poles[i], seed), i))
                apart = [i for i in inside if find(i) == find(other)]
                return SeedSplit(r, sorted(main), sorted(apart))
        return None

    # -- words ------------------------------------------------------------------------------------
    def share(self, f):
        if self.total > 0:
            return f"{_watts(f.watts)}, {_pct(f.watts / self.total)} of {_watts(self.total)}"
        return f"{len(f.loads)} of {len(self.powered)} loads"
