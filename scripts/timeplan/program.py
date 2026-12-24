"""The factory over time as a linear program. Needs a solver: ``pip install highspy numpy scipy``
(``scripts.timeplan`` imports this module only when it plans).

Time is cut into steps. In each step the program chooses, as real numbers, how many machines of each
kind stand, which ways run and for how long, what the player crafts and digs, what is put down and how
far each technology gets, all out of one stock. When each technology opens is given: ``T`` is {technology:
the first step it is known in}; a technology not in ``T`` is never learned.

Machines times the length of a step is a product of two unknowns. So there are two programs: with the
lengths held (``solve(T, dt)``) it is an ordinary linear program and what it says holds; with the lengths
free (``near=``, ``reach=``) the products are straight lines near a point, for finding better lengths.
``price`` adds the ways with modules and beacons that the last solution's own prices say would pay.
"""
from __future__ import annotations

import time

import highspy
import numpy as np
from scipy import sparse as sp

from . import robots as R
from .attacks import MINES, TURRET, attackers, bill, evolution, party, reaching
from .world import FLOWS, TEND, WOOD_PER_S, real

INF = highspy.kHighsInf
#: minutes a thousand units of pollution cost whose biters are shot before there is a turret: dear, not forbidden, or a first plan with
#: long steps could make nothing in them and lead nowhere; then so dear that none is left (``find``)
UNARMED = 20.0, 5000.0
#: the solver counts in thousandths of a minute: a plate is worth a millionth of one, and must not
#: drown in what it rounds
FINELY = 1000.0
#: tiles a second a player walks, with a stack of 50 in hand: items times tiles of way a second
WALK = 8.9 * 50


def way_across(tiles) -> float:
    """Tiles an item goes in a factory of so many: the mean way from the middle of a square that size, half
    of it counted where the item leaves a machine and half where it goes into the next."""
    return 0.5 * 2 / 3 * float(np.sqrt(max(1.0, tiles) / 2))


class GaveUp(RuntimeError):
    """The solver found no answer in its time."""


class Plan:
    """A solved program: the numbers of one plan."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    @property
    def minutes(self) -> float:
        return float(self.dt.sum()) / 60

    @property
    def owed(self) -> float:
        """How many whole technologies are not paid for in their step."""
        return float(sum(self.late.values()))

    @property
    def merit(self) -> float:
        """Minutes, and what is missing priced in minutes (``Program.fine``)."""
        late, missing, naked = self.fine
        return self.minutes + late * self.owed + missing * (1 - self.done) + naked * self.unarmed

    @property
    def holds(self) -> bool:
        """The goal is met, every technology is paid for in its step, and nobody shoots without a turret."""
        return self.done > 0.9999 and self.owed < 1e-4 and self.unarmed < 1e-4


class Program:
    def __init__(self, world, steps, *, place=0.5, carry=False, trip=None, threads=1, limit=60.0):
        self.w, self.n, self.place, self.threads, self.limit = world, steps, place, threads, limit
        self.carry, self.fixed = carry, trip
        w = world
        self.kinds = tuple(w.kinds)
        names = (*w.items, *FLOWS, *(("N", k) for k in self.kinds), "player", "craft")
        self.row = {x: i for i, x in enumerate(names)}
        self.m, self.ni, self.nk = len(names), len(w.items), len(self.kinds)
        self.kr = np.array([self.row["N", k] for k in self.kinds])
        self.ways, self.columns, self.learns, self.index = [], [], [], {}
        self.extra = [set() for _ in range(steps)]          # ways with modules, a set for each step
        self.far = np.zeros(steps)                          # tiles an item travels, where carrying counts
        self.trip = np.full(steps, R.trip(0, trip))         # tiles a robot flies to where a thing goes
        self.evo = np.zeros(steps)                          # the enemy's evolution at a step's end
        self.share = np.zeros(steps)                        # the share of its pollution that nests take up
        self.group = np.full(steps, 10.0)                   # how many attackers come together
        #: minutes a whole technology not paid for, and a whole goal not met, cost. A little above
        #: what they would really take: much more, and no plan with a small debt would be a step on
        self.fine = 60.0, 300.0, UNARMED[0]
        self.toil = 0.0                         # minutes a deed of the player costs: ``solve(neat=True)``
        self.solves = 0
        self._tables = {}
        self._actions()

    # -- columns --

    def _actions(self):
        """What a step can do beside running machines: craft by hand, dig, burn, put down."""
        w, self.acts, cols = self.w, [], []

        def add(name, d):
            self.acts.append(name)
            cols.append([(self.row[x], v) for x, v in d.items() if v])
        for n, r in w.recipes.items():
            if r.hand:
                d = {"craft": -1.0}
                for part, sign in ((r.takes, -1), (r.gives, 1), (r.plain, 1)):
                    for x, v in part.items():
                        d[x] = d.get(x, 0.0) + sign * v / r.seconds
                add(("craft", n), d)
        for n, r in w.recipes.items():
            if n.startswith("dig ") and not r.takes:
                x = n[4:]
                if x in self.row:
                    add(("dig", x), {x: 1.0 / r.seconds, "player": -1.0})
        add(("dig", "wood"), {"wood": 1.0, "player": -1.0})
        for x, mj in w.fuels.items():
            if x in self.row:
                add(("burn", x), {x: -1.0, "heat": mj})
        for k, kind in w.kinds.items():
            d = {i: -float(v) for i, v in kind.beside}
            d[kind.item] = d.get(kind.item, 0.0) - 1.0
            d["laid"] = -self.things(k)
            add(("put", k), d)
        for x, plain in w.instead.items():
            if x in self.row and plain in self.row:
                add(("use", x), {x: -1.0, plain: 1.0})
        for x in w.guards:                              # what a thousand units of pollution sends, stopped: ``guard``
            add(("guard", x), {"smoke": 1000.0, x: -1.0, "laid": -1.0, **({} if x == MINES else {TURRET: -1.0})})
        add(("lay", "by hand"), {"laid": 1.0, "player": -self.place})
        self.P = self._matrix(cols)
        self.act = {x: i for i, x in enumerate(self.acts)}
        self.puts = np.array([self.act["put", k] for k in self.kinds])
        self.digs = np.array([a[0] == "dig" for a in self.acts])

    def things(self, k) -> float:
        """How many things are put down with one of a kind."""
        return R.STOWED if k == R.FLYER else 1 + sum(v for _, v in self.w.kinds[k].beside)

    def flights(self, t, known) -> dict:
        """What a second of one robot's flying comes to in step ``t``: {row: how much of it}."""
        each, mj = R.flight(self.trip[t], self.w.flying(known))
        return {self.row["laid"]: 1 / each, self.row["wood"]: 1 / each, self.row["charge"]: mj / each,
                self.row[R.PORT]: self.trip[t] / R.PORT_WAY / each}

    def enemy(self, p) -> tuple:
        """What the plan ``p`` brings on itself, by step: the enemy's evolution, the share of its pollution that nests take
        up, both at the step's end, and how many attackers come together."""
        smoke = self.row["smoke"]
        each = np.array([sum(-v for i, v in c if i == smoke) for c in self.columns])
        made = np.array([each[p.ids[t]] @ p.x[p.start[t]:p.start[t + 1]] for t in range(self.n)])
        ends, total = (b + np.cumsum(x) for b, x in zip(self.w.begun, (p.dt, made)))
        evo = np.array([evolution(s, m) for s, m in zip(ends, total)])
        share = np.array([reaching(s, m, self.w.nests) for s, m in zip(ends, total)])
        come = made * share * np.array([attackers(e) for e in evo]) / np.maximum(1.0, p.dt) * 60
        return evo, share, np.array([party(x) for x in come])

    def _matrix(self, cols):
        size = [len(c) for c in cols]
        return sp.csc_matrix((np.array([v for c in cols for _, v in c]),
                              np.array([i for c in cols for i, _ in c], int),
                              np.concatenate([[0], np.cumsum(size)]).astype(int)),
                             shape=(self.m, len(cols)))

    def rates(self, recipe, kind, bonus=0.0, fast=True) -> dict:
        """For every fill of a machine on a recipe, as arrays a second of work: crafts, the factor on
        what productivity multiplies, MW drawn, MW burnt, hands asked beyond its own, items moved."""
        key = recipe, kind, round(bonus, 6), fast
        if key in self._tables:
            return self._tables[key]
        w, r, k = self.w, self.w.recipes[recipe], self.w.kinds[kind]
        fills = w.fills(recipe, kind)
        row = w.f.f["entities"].get(real(kind)) or {}
        lab = "lab" in k.cats
        speed = np.array([f.speed for f in fills]) + (bonus if lab else 0.0)
        prod = np.array([f.productivity for f in fills]) + (0.0 if lab else bonus) \
            + float((row.get("base_effect") or {}).get("productivity") or 0.0)
        cap = (w.f.f["recipes"].get(recipe) or {}).get("max_productivity")
        prod = np.maximum(0.0, prod if cap is None else np.minimum(prod, cap))
        crafts = k.speed * np.maximum(0.2, 1 + speed) / r.seconds * w.yield_of(recipe)
        more = 1 + prod
        items = r.solid + r.goods * more
        most = w.most_moved(kind, fast)
        part = np.minimum(1.0, most / np.maximum(1e-12, crafts * items)) if items.max() > 0 else 1.0
        crafts = crafts * part
        moved = crafts * items
        use, drain, burn = w.power(kind)
        eased = np.maximum(0.2, 1 + np.array([f.consumption for f in fills])) * part
        smoke = w.smoke(kind) * eased * np.maximum(0.2, 1 + np.array([f.pollution for f in fills]))
        beacons = np.array([f.share * w.beacon_power(f.beacon) for f in fills])
        hands = np.maximum(0.0, moved - w.own_hands(kind)) if w.counts_hands(kind) else 0.0 * moved
        way = moved if not k.moves and not k.cats & {"steam power", "sun", "fly", "charge"} else 0 * moved
        got = self._tables[key] = dict(fills=fills, crafts=crafts, more=more, mw=use * eased + (
            drain if use else 0.0) + beacons, burn=burn * eased, hands=hands, moved=way, smoke=smoke)
        return got

    def way(self, recipe, kind, fill=0, bonus=0.0, fast=True) -> int:
        """The column of one way (made the first time it is asked for)."""
        fast = fast or not self.w.counts_hands(kind)
        key = recipe, kind, fill, round(bonus, 6), fast
        if key in self.index:
            return self.index[key]
        t, r, k = self.rates(recipe, kind, bonus, fast), self.w.recipes[recipe], self.w.kinds[kind]
        a, c, learns = float(t["crafts"][fill]), {}, None

        def put(x, v):
            c[x] = c.get(x, 0.0) + v
        for x, v in r.takes.items():
            put(x, -v * a)
        for x, v in r.gives.items():
            if x.startswith("T:"):
                learns = x[2:], v * a * float(t["more"][fill])
            else:
                put(x, v * a * float(t["more"][fill]))
        for x, v in r.plain.items():
            put(x, v * a)
        put("elec", -float(t["mw"][fill]))
        put("heat", -float(t["burn"][fill]))
        put("hand", -float(t["hands"][fill]))
        put("carry", -float(t["moved"][fill]))
        put("smoke", -float(t["smoke"][fill]))
        put(("N", kind), -1.0)
        for m, v in t["fills"][fill].holds.items():
            put(("N", m), -float(v))
        if k.fed:
            put("player", -TEND)
        self.index[key] = len(self.columns)
        self.columns.append([(self.row[x], v) for x, v in c.items() if v])
        self.ways.append(key)
        self.learns.append(learns)
        return self.index[key]

    # -- when things are open --

    def windows(self, T):
        """(first step, step past the last) each recipe may run in, and what is known in each step."""
        w, n = self.w, self.n
        at = lambda t: 0 if t in w.known else T.get(t, n)
        out = {}
        for x, r in w.recipes.items():
            if x.startswith("T:"):
                k = x[2:]
                out[x] = (max([at(p) for p in w.before[k]] or [0]), T.get(k, 0))
            else:
                out[x] = (min([at(t) for t in r.techs]) if r.techs else 0, n)
        known = [frozenset(w.known | {k for k in w.techs if T.get(k, n) <= t}) for t in range(n)]
        return out, known

    def from_when(self, thing, window) -> int:
        """The first step a thing may be made in; 0 where there is one at the start."""
        have = self.w.state
        if have.machines.get(thing) or have.stock.get(thing):
            return 0
        return min([window[r.name][0] for r in self.w.recipes.values() if thing in r.gives] or [self.n])

    # -- the program --

    def build(self, T, dt, near=None, reach=0.0):
        w, n, m, ni, nk = self.w, self.n, self.m, self.ni, self.nk
        window, known = self.windows(T)
        dt, held = np.asarray(dt, float), near is None
        ids = []
        quick = self.quick = self.from_when(w.small["fast"], window)
        for t in range(n):
            fast = quick <= t
            a = [self.way(r, k, 0, w.bonus(k, known[t]), fast) for r, k in w.pairs
                 if window[r][0] <= t < window[r][1]]
            a += [self.way(r, k, f, w.bonus(k, known[t]), fast) for r, k, f in self.extra[t]
                  if window[r][0] <= t < window[r][1]]
            ids.append(np.unique(np.array(a, int)))
        M, np_ = self._matrix(self.columns), len(self.acts)
        start = np.concatenate([[0], np.cumsum([len(a) for a in ids])])
        tk = [k for k in w.techs if T.get(k, n + 1) <= n]
        o = dict(x=0, P=start[-1])                      # where each block of columns begins
        o["S"] = o["P"] + n * np_
        o["N"] = o["S"] + ni * (n + 1)
        o["D"] = o["N"] + nk * n
        o["L"] = o["D"] + n
        o["done"] = o["L"] + len(tk)
        cols = o["done"] + 1
        I, J, V = [], [], []

        def add(i, j, v):
            I.append(np.asarray(i))
            J.append(np.asarray(j))
            V.append(np.asarray(v, float))
        carry, player, craft = self.row["carry"], self.row["player"], self.row["craft"]
        belts = np.array([dict(k.beside).get(w.small["belt"], 0) for k in w.kinds.values()]) \
            * w.f.cat.belt_throughput(w.small["belt"])
        i_, k_ = np.arange(ni), np.arange(nk)
        smoke = self.row["smoke"]
        guards = [(self.act["guard", x], x) for x in w.guards]
        flies = [a for a, way in enumerate(self.ways) if way[0] in ("fly", "fell")]
        hands = float(w.state.hands)                    # a run may have no player's hands at all
        for t in range(n):
            r0 = t * m
            A = M[:, ids[t]].tocoo()
            v = A.data.copy()
            way = (A.row == carry) & (v < 0)
            v[way] *= self.far[t]
            v[A.row == smoke] *= self.share[t]
            if (mine := np.isin(ids[t][A.col], flies)).any():
                for row, share in self.flights(t, known[t]).items():
                    v[mine & (A.row == row)] *= share
            add(A.row + r0, A.col + start[t], v)
            A = self.P.tocoo()
            v = A.data.copy()
            up = self.digs[A.col] & (v > 0)
            wood = A.row == self.row["wood"]
            v[up & ~wood] *= w.digging(known[t])
            v[up & wood] *= WOOD_PER_S * w.digging(known[t]) / w.digging(())
            for a, x in guards:
                for y, much in bill(x, self.evo[t], known[t], self.group[t]).items():
                    v[(A.col == a) & (A.row == self.row[y])] *= 1000 * much
            add(A.row + r0, A.col + o["P"] + t * np_, v)
            add(i_ + r0, o["S"] + t * ni + i_, np.ones(ni))
            add(i_ + r0, o["S"] + (t + 1) * ni + i_, -np.ones(ni))
            add(self.kr + r0, o["N"] + t * nk + k_, np.full(nk, dt[t]))
            add([r0 + player, r0 + craft, r0 + self.row["elec"]], [o["D"] + t] * 3,
                [hands, hands, w.state.power])
            if self.far[t]:
                add([r0 + carry], [o["D"] + t], [WALK * hands])
                add(np.full(nk, r0 + carry), o["N"] + t * nk + k_, belts * dt[t])
            if not held:
                add(self.kr + r0, np.full(nk, o["D"] + t), near[t])
                if self.far[t]:
                    add([r0 + carry], [o["D"] + t], [float(belts @ near[t])])
        e = n * m                                       # from step to step, what stands
        for t in range(n - 1):
            i = e + t * nk + k_
            add(i, o["N"] + (t + 1) * nk + k_, np.ones(nk))
            add(i, o["N"] + t * nk + k_, -np.ones(nk))
            add(i, o["P"] + t * np_ + self.puts, -np.ones(nk))
        e2 = e + (n - 1) * nk                           # technologies
        tr = {k: i for i, k in enumerate(tk)}
        for t in range(n):
            for j, a in enumerate(ids[t]):
                if self.learns[a]:
                    k, v = self.learns[a]
                    add([e2 + tr[k]], [start[t] + j], [v / w.units[k]])
        lo_t = np.ones(len(tk))
        gross = {}
        for k in tk:
            add([e2 + tr[k]], [o["L"] + tr[k]], [1.0])
            if k in w.trigger:                          # opened by making something
                x, many = w.trigger[k]
                if x not in gross:
                    made_, Q = M.tocsr()[self.row[x]].toarray().ravel(), self.P.tocsr()[self.row[x]].toarray().ravel()
                    gross[x] = made_, np.array([j for j in np.nonzero(Q > 0)[0] if self.acts[j][0] == "craft"], int), Q
                made_, hand, Q = gross[x]
                for t in range(min(T[k], n)):
                    v = made_[ids[t]]
                    j = np.nonzero(v > 0)[0]
                    add(np.full(len(j), e2 + tr[k]), start[t] + j, v[j] / many)
                    add(np.full(len(hand), e2 + tr[k]), o["P"] + t * np_ + hand, Q[hand] / many)
        g = e2 + len(tk)                                # the goal
        for z, (x, many) in enumerate(w.goal.items()):
            add([g + z] * 2, [o["S"] + n * ni + self.row[x], o["done"]], [1.0 / many, -1.0])
        rows = g + len(w.goal)
        pools = self.pools()                            # drills that stand on an ore not named
        for z, (js, many) in enumerate(pools):
            add(np.full(len(js), rows + z), o["N"] + js, np.ones(len(js)))
        rows += len(pools)
        A = sp.csc_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(rows, cols))
        A.sum_duplicates()
        lo, hi = np.zeros(rows), np.full(rows, INF)
        for t in range(n):
            hi[t * m:t * m + ni] = 0
            if not self.far[t]:
                lo[t * m + carry] = -INF
            if not held:
                lo[t * m + self.kr] = near[t] * dt[t]
                if self.far[t]:
                    lo[t * m + carry] = float(belts @ near[t]) * dt[t]
        hi[e:e2] = 0
        lo[e2:g] = lo_t
        for z, (_js, many) in enumerate(pools):
            lo[rows - len(pools) + z] = hi[rows - len(pools) + z] = many
        cl, cu, c = np.zeros(cols), np.full(cols, INF), np.zeros(cols)
        self.armed = self.from_when(TURRET, window) if w.guards else 0      # rounds stop nobody without a turret
        for t in range(n):
            shut = [j for j, a in enumerate(self.acts) if a[0] == "craft" and window[a[1]][0] > t]
            cu[o["P"] + t * np_ + np.array(shut, int)] = 0
        have = dict(w.state.stock)
        cl[o["S"]:o["S"] + ni] = cu[o["S"]:o["S"] + ni] = [have.get(x, 0) for x in w.items]
        stand, spare = self.standing()
        cl[o["N"]:o["N"] + nk] = stand
        cu[o["N"]:o["N"] + nk] = stand + spare
        cl[o["D"]:o["L"]] = dt if held else np.maximum(1.0, dt * (1 - reach))
        cu[o["D"]:o["L"]] = dt if held else np.maximum(1.0, dt * (1 + reach))
        c[o["P"]:o["S"]] = self.toil * np.tile([a[0] not in ("burn", "use") for a in self.acts], n)
        c[:o["P"]] = 1e-3 * self.toil
        c[o["D"]:o["L"]] = 1 / 60
        c[o["L"]:o["done"]] = self.fine[0]
        self.bare = [t * np_ + self.act["guard", x] for t in range(min(n, self.armed)) for x in w.guards if x != MINES]
        c[o["P"] + np.array(self.bare, int)] = self.fine[2]
        cu[o["L"]:o["done"]] = 1.0
        c[o["done"]], cu[o["done"]] = -self.fine[1], 1.0
        self.o, self.ids, self.start, self.tk, self.e2, self.T = o, ids, start, tk, e2, dict(T)
        self.window, self.known = window, known
        return A, lo, hi, cl, cu, c

    def standing(self) -> tuple:
        """What stands at the start, by kind, and how many more may be of that kind: a state that says
        only how many drills there are leaves the plan to say on which ore."""
        have = self.w.state.machines
        sure = np.array([float(have.get(k, 0)) for k in self.kinds])
        spare = np.zeros(self.nk)
        for js, many in self.pools():
            spare[js] = many - sure[js].sum()
        return sure, spare

    def pools(self) -> list:
        """[(the kinds one count covers, how many in all), ...]."""
        have, out = self.w.state.machines, []
        for name, many in have.items():
            js = [j for j, k in enumerate(self.kinds) if k != name and k.partition(" on ")[0] == name]
            if js and name not in self.kinds and many:
                out.append((np.array(js), float(many) + sum(have.get(self.kinds[j], 0) for j in js)))
        return out

    def spread(self, p, more=False) -> bool:
        """How far an item goes in each step (with ``carry``) and how far a robot flies, from what stands in the plan
        ``p`` (``more``: and no less than before, so that solving again comes to an end). True where that is
        further than ``p`` was solved with: it must be solved again to hold."""
        near = not self.far_enough(p)
        if not near and not more:
            return False                                # left as it is: every change costs a plan its balance
        ground = p.N @ np.array([k.tiles for k in self.w.kinds.values()]) * (1.0 if more else 1.08)     # and room to grow
        trip = np.array([R.trip(a, self.fixed) for a in ground])
        self.trip = np.maximum(trip, self.trip) if more else trip
        if self.carry:
            far = np.array([way_across(a) for a in ground])
            self.far = np.maximum(far, self.far) if more else far
        if self.w.attacks:
            evo, share, group = self.enemy(p)
            if more:
                self.evo, self.share = np.maximum(evo, self.evo), np.maximum(share, self.share)
                self.group = np.minimum(group, self.group)
            else:                                       # with room to grow, and half the way there: a plan that fears more
                half = 1.0 if not self.share.any() else 0.5     # attacks makes less, is attacked less, and would swing for ever
                self.evo = self.evo + half * (np.minimum(1.0, 1.05 * evo) - self.evo)
                self.share = self.share + half * (1.08 * share - self.share)
                self.group = self.group + half * (group - self.group)
        return near

    def far_enough(self, p) -> bool:
        """The ways the plan was solved with are no shorter than its factory asks."""
        ground = p.N @ np.array([k.tiles for k in self.w.kinds.values()])
        return (not self.carry or all(way_across(a) <= f * 1.02 for a, f in zip(ground, p.far))) and (
            R.FLYER not in self.w.kinds or all(R.trip(a, self.fixed) <= f * 1.02 for a, f in zip(ground, p.trip))) and (
            not self.w.attacks or self.foreseen(p))

    def foreseen(self, p) -> bool:
        """The attacks the plan was solved with are no weaker than those it brings."""
        evo, share, group = self.enemy(p)
        return bool(np.all(evo <= p.evo + 0.01) and np.all(share <= p.share * 1.03 + 0.002) and np.all(group >= p.group * 0.8))

    def solve(self, T, dt, near=None, reach=0.0, neat=None) -> Plan:
        """Solve; ``near`` (what stands in each step) and ``reach`` (the share a length may move) free
        the lengths. ``neat``: a plan of these lengths, for a price on every deed and every second a machine
        runs that comes to a hundredth of its minutes in all, so that nothing is done that need not be.
        Raises ``GaveUp``."""
        t0 = time.time()
        self.toil = 0.0
        if neat:
            mine = np.array([a[0] != "burn" for a in self.acts])
            self.toil = 0.01 * neat.minutes / (neat.P[:, mine].sum() + 1e-3 * neat.x.sum() + 1)
        A, lo, hi, cl, cu, c = self.build(T, dt, near, reach)
        q = highspy.HighsLp()
        q.num_row_, q.num_col_ = A.shape
        q.col_cost_, q.col_lower_, q.col_upper_, q.row_lower_, q.row_upper_ = c * FINELY, cl, cu, lo, hi
        q.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        q.a_matrix_.start_, q.a_matrix_.index_, q.a_matrix_.value_ = A.indptr, A.indices, A.data
        for corner in (False, True):                    # where the quick way does not get there: the sure one
            h = highspy.Highs()
            for k, v in (("output_flag", False), ("threads", self.threads), ("time_limit", self.limit),
                         ("solver", "ipm"), ("run_crossover", "on" if corner else "off")):
                h.setOptionValue(k, v)
            h.passModel(q)
            h.run()
            said = h.modelStatusToString(h.getModelStatus())
            self.solves += 1
            if said == "Optimal" or corner:
                break
        self.last = time.time() - t0
        if said != "Optimal":
            raise GaveUp(said)
        s = h.getSolution()
        v, y, o, n = np.array(s.col_value), np.array(s.row_dual) / FINELY, self.o, self.n
        return Plan(unarmed=float(v[o["P"] + np.array(self.bare, int)].sum()), T=dict(T), dt=v[o["D"]:o["L"]].copy(), x=v[:o["P"]], P=v[o["P"]:o["S"]].reshape(n, -1),
                    S=v[o["S"]:o["N"]].reshape(n + 1, self.ni), N=v[o["N"]:o["D"]].reshape(n, self.nk),
                    late=dict(zip(self.tk, v[o["L"]:o["done"]])), done=float(v[o["done"]]) if self.w.goal
                    else 1.0, y=y, ids=self.ids, start=self.start, far=self.far.copy(),
                    trip=self.trip.copy(), evo=self.evo.copy(), share=self.share.copy(), group=self.group.copy(), fine=self.fine)

    # -- ways with modules and beacons --

    def price(self, p: Plan, margin=0.02) -> int:
        """Add, for each machine, recipe and step, the fill whose gain at the prices of ``p`` is the
        most, where it is over ``margin`` of what it makes. ``p`` is a plan with its lengths free: only
        there does time have a price. Returns how many were added."""
        w, n, row = self.w, self.n, self.row
        if not w.modules:
            return 0
        opens = {m: self.from_when(m, self.window) for m in (*w.modules, *w.beacons)}
        first = min(opens.values())
        if first >= n:
            return 0
        Y = p.y[:n * self.m].reshape(n, self.m)
        learn = dict(zip(self.tk, p.y[self.e2:self.e2 + len(self.tk)]))
        added = 0
        for r, k in w.pairs:
            if not w.kinds[k].slots or len(w.fills(r, k)) < 2:
                continue
            a, z = max(self.window[r][0], first), min(self.window[r][1], n)
            if a >= z:
                continue
            steps = np.arange(a, z)
            alike = {}
            for t in steps:                             # the steps in which this machine works alike
                alike.setdefault((w.bonus(k, self.known[t]), bool(self.quick <= t)
                                  or not w.counts_hands(k)), []).append(t)
            rec = w.recipes[r]
            for (b, fast), ts in alike.items():
                ts = np.array(ts)
                t, y = self.rates(r, k, b, fast), Y[ts]

                def worth(d):
                    return sum((y[:, row[x]] * v for x, v in d.items() if x in row), np.zeros(len(ts)))
                takes = worth(rec.takes) - worth(rec.plain)
                gives = np.full(len(ts), learn.get(r[2:], 0.0) / w.units[r[2:]]) if r.startswith("T:") \
                    else worth(rec.gives)
                far = self.far[ts]
                gain = (np.outer(t["crafts"] * t["more"], gives) - np.outer(t["crafts"], takes)
                        - np.outer(t["mw"], y[:, row["elec"]]) - np.outer(t["burn"], y[:, row["heat"]])
                        - np.outer(t["hands"], y[:, row["hand"]])
                        - np.outer(t["smoke"], y[:, row["smoke"]] * self.share[ts])
                        - np.outer(t["moved"], y[:, row["carry"]] * far) - y[:, row["N", k]][None, :])
                held, late = self._holds(r, k)
                gain -= held @ y[:, [row["N", x] for x in (*w.modules, *w.beacons)]].T
                shut = np.zeros(gain.shape, bool)
                for j, x in enumerate((*w.modules, *w.beacons)):
                    shut |= np.outer(held[:, j] > 0, ts < opens[x] + (0 if opens[x] == 0 else 1))
                gain = np.where(shut, -1e30, gain)
                made = np.abs(np.outer(t["crafts"] * t["more"], gives)) + 1e-12
                best = gain.argmax(0)
                for j, s in enumerate(ts):
                    f = int(best[j])
                    if f and gives[j] > 1e-9 and gain[f, j] > margin * made[f, j] \
                            and (r, k, f) not in self.extra[s]:
                        self.extra[s].add((r, k, f))
                        added += 1
        return added

    def _holds(self, r, k):
        """What each fill takes up of every module and beacon, as an array."""
        key = "holds", r, k
        if key not in self._tables:
            names = (*self.w.modules, *self.w.beacons)
            fills = self.w.fills(r, k)
            a = np.zeros((len(fills), len(names)))
            for i, f in enumerate(fills):
                for m, v in f.holds.items():
                    a[i, names.index(m)] = v
            self._tables[key] = a, None
        return self._tables[key]

    def cut(self, t, share=0.5):
        """Room for one more step: step ``t`` is cut in two."""
        self.n += 1
        self.extra.insert(t, set(self.extra[t]))
        self.far = np.insert(self.far, t, self.far[t])
        self.trip = np.insert(self.trip, t, self.trip[t])
        self.evo = np.insert(self.evo, t, self.evo[t])
        self.share = np.insert(self.share, t, self.share[t])
        self.group = np.insert(self.group, t, self.group[t])

    # -- reading a plan --

    def timetable(self, p: Plan) -> dict:
        """The plan as plain data (what the audit replays and the JSON file holds): for each step its
        length in seconds, what is known in it, what ran (machine-seconds), what the player did, what was
        put down at its end."""
        w, steps = self.w, []
        dust = 1e-7                                     # the solver's: too little to matter
        for t in range(self.n):
            runs = []
            for i, v in zip(p.ids[t], p.x[p.start[t]:p.start[t + 1]]):
                if v < dust:
                    continue
                recipe, kind, f, *_ = self.ways[i]
                fill = w.fills(recipe, kind)[f]
                run = {"recipe": recipe, "machine": kind, "seconds": float(v)}
                if fill.own:
                    run["modules"] = dict(fill.own)
                if fill.beacon:
                    run["beacons"] = {"beacon": fill.beacon, "layout": fill.layout, "reach": fill.reach,
                                      "share": fill.share, "modules": dict(fill.inside)}
                runs.append(run)
            step = {"length": float(p.dt[t]), "opens": sorted(k for k, s in p.T.items() if s == t),
                    "runs": runs, "crafts": {}, "digs": {}, "burns": {}, "puts": {}, "lays": {},
                    "uses": {}, "guards": {}}
            for (what, x), v in zip(self.acts, p.P[t]):
                if v > dust * (0.01 if what == "put" else 1):
                    step[{"craft": "crafts", "dig": "digs", "burn": "burns", "put": "puts",
                          "lay": "lays", "use": "uses", "guard": "guards"}[what]][x] = float(v)
            if p.far[t]:
                step["way"] = float(p.far[t])
            if R.FLYER in w.kinds:
                step["trip"] = float(p.trip[t])
            if w.attacks:
                step["evolution"], step["reaches"], step["group"] = map(float, (p.evo[t], p.share[t], p.group[t]))
            steps.append(step)
        return {"goal": dict(w.goal), "learn": sorted(w.learn), "place": self.place, "well": w.well,
                "hands": bool(w.state.hands), "trip": self.fixed, "nests": w.nests,
                "start": {"machines": {k: float(v) for k, v in zip(self.kinds, p.N[0]) if v > 1e-9},
                          "given": {k: v for k, v in w.state.machines.items() if v},
                          "stock": {k: v for k, v in w.state.stock.items() if v},
                          "technologies": sorted(w.known), "power": w.state.power,
                          "seconds": w.begun[0], "polluted": w.begun[1], "from": w.state.said},
                "opens_at_the_end": sorted(k for k, s in p.T.items() if s == self.n),
                "minutes": p.minutes, "steps": steps,
                "small": dict(w.small),
                "beside": {k: dict(d.beside) for k, d in w.kinds.items()}}
