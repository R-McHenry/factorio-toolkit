"""A factory arranged from modules: what is wanted, what comes in and an area -> one `.fk` that the toolkit compiles complete.
Uses only ``fk.api`` and the other scripts (B18).

    python3.12 -m scripts.arrange automation-science-pack=30/min logistic-science-pack=30/min --raw iron-plate --raw copper-plate \\
        --area 80x45 -o science.fk --make make_science.py

    from scripts.arrange import arrange
    f = arrange({"logistic-science-pack": "30/min"}, {"iron-plate": 1, "copper-plate": [20]}, (70, 40))
    f.write("green.fk")
    f.complete, f.short                                 # the toolkit's verdict on all of it, and what is wrong where it is not

The toolkit places no machine (R5), and this keeps it so: the script writes a design, which the player reads, moves about and
compiles. Raw things come in on the west edge, on the belts there are of each (a number, or the rows), and what is made leaves by
the east edge.

- ``choose``: a recipe for each thing, the fewest tiles of machine from the raw things down, and how much of it is wanted;
  ``share_out``: how many modules that is, no road carrying more than a belt.
- ``write_parts``: the modules, by ``scripts.author``.
- ``Search``: one arrangement, walked backwards from what is wanted; ``source``: it as a design; ``compile_design``: its verdict.
- ``arrange``: the first arrangement that is complete, else the one with the least wrong.
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import heapq
import itertools
import math
import os
import re
import sys
import tempfile
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Effort, Misuse, Options, Scoped, judge, merge, place_poles, write_layout

from scripts._common import plural
from scripts.author import (CannotAuthor, Kinds, a_minute, author, effort_text, figures, ident, is_recycling, offer, rate_of,
                            research_text, wrap)
from scripts.hierarchy import route_hierarchy


class CannotArrange(Misuse):
    """No factory as asked: the message says why and what to do."""


# -- the plan: a recipe for each thing, and how much of it is wanted -------------------------------

@dataclasses.dataclass
class Making:
    """One thing and how it is made. ``needs`` and ``makes`` are one machine's, a second; ``rate`` what is wanted of it."""
    item: str
    recipe: str
    machine: str
    fuel: str
    needs: dict
    makes: dict
    rate: float = 0.0
    each: float = 0.0           # what one module of it makes, and how many modules there are
    copies: int = 1


def best_machine(k, recipe, done, burn):
    """The machine a recipe is made on, and its fuel: electric before burning, then the most work on a tile."""
    have = [e for e in k.crafters(k.cat.recipe(recipe)) if k.has(e["name"], done) and e["type"] != "rocket-silo"
            and (e["energy"]["source"] != "burner" or set(burn) & set(k.cat.burns(e["name"])))]
    if not have:
        return None
    e = max(have, key=lambda e: (e["energy"]["source"] == "electric", e["crafting_speed"] / (e["tile_width"] * e["tile_height"]), e["name"]))
    return e, next((b for b in burn if b in k.cat.burns(e["name"])), "") if e["energy"]["source"] == "burner" else ""


def cheapest(k, raw, done, avoid=()):
    """{thing: (its cost, its recipe)} for everything that can be made from the raw things: the tiles of machine that one a second
    takes, all the way down, and a little for what goes in. A thing is settled before it is used, so no chain goes round."""
    cat = k.cat
    book, use = {}, collections.defaultdict(list)
    for r in cat.recipes():
        ins, outs = {i["name"] for i in r["ingredients"]}, {i["name"] for i in r["products"]}
        if is_recycling(r) or r["name"] in avoid or not ins or not outs or ins & outs or not any(w <= done for w in k.recipe_ways(r["name"])):
            continue
        got = best_machine(k, r["name"], done, [i for i in raw if not cat.is_fluid(i)])
        if got:
            needs, makes = cat.recipe_rates(r["name"], got[0]["crafting_speed"])
            book[r["name"]] = got[0], got[1], needs, makes
            for i in needs:
                use[i].append(r["name"])
    cost, how, best, settled, heap = {}, {}, {}, set(), [(0.05 if cat.is_fluid(i) else 1.0, i) for i in raw]
    wait = {n: len(b[2]) for n, b in book.items()}
    heapq.heapify(heap)
    while heap:
        v, p = heapq.heappop(heap)
        if p in settled:
            continue
        settled.add(p)
        cost[p] = v
        for n in use[p]:
            wait[n] -= 1
            if wait[n]:
                continue
            e, _fuel, needs, makes = book[n]
            for o in makes:
                if o in settled or o in raw:
                    continue
                w = (e["tile_width"] * e["tile_height"] + 14 + 8 * (len(makes) - 1) + 2 * len(needs)
                     + sum(cost[q] * a for q, a in needs.items())) / makes[o]
                if w < best.get(o, math.inf):
                    best[o], how[o] = w, n
                    heapq.heappush(heap, (w, o))
    return {p: (cost[p], how.get(p)) for p in settled}


def choose(goals, raw, *, kinds, research=None, belt=None, inserter=None, avoid=()):
    """The recipe of each thing the goals take, from the raw things down, and how much of each: (offer, {item: Making}, {raw
    item: a second}, {what a by-product of another covers: a second})."""
    k = kinds
    names = [g if k.cat.has_recipe(g) else (k.makes.get(g) or [None])[0] for g in goals]
    for g, n in zip(goals, names):
        if n is None:
            raise CannotArrange(f"nothing makes {g}: check the name (hyphens, as in iron-gear-wheel)")

    def reach(done):
        return cheapest(k, raw, done, avoid)

    def chain(got):
        out, todo = {}, list(goals)
        while todo:
            p = todo.pop()
            if p in raw or p in out:
                continue
            out[p] = got[p][1]
            todo += [i["name"] for i in k.cat.recipe(out[p])["ingredients"]]
        return out
    o = offer(k, names, belt=belt, inserter=inserter, research=research)
    got = reach(o.done)
    lost = [g for g in goals if g not in got and g not in raw]
    if lost and research is None:                   # with more researched: then the least that gives the recipes chosen
        wide = reach(frozenset(k.tech))
        if all(g in wide for g in lost):
            o = offer(k, sorted(set(names) | set(chain(wide).values())), belt=belt, inserter=inserter)
            got = reach(o.done)
            lost = [g for g in goals if g not in got and g not in raw]
    if lost:
        raise CannotArrange(f"{lost[0]} cannot be made from {', '.join(raw)}: " + why_not(k, lost[0], got, o.done, raw))
    how, lean, made = chain(got), set(), {}

    def plan():
        """How much of each thing is wanted with ``lean`` taken from by-products: ({item: Making}, each after all that take it;
        what is wanted of everything; what is made of each by-product)."""
        order, seen = [], set()

        def visit(p):
            if p in how and p not in lean and p not in seen:
                seen.add(p)
                for q in made_of(p).needs:
                    visit(q)
                order.append(p)
        for g in goals:
            visit(g)
        want, spare = collections.Counter(goals), collections.Counter()
        for p in reversed(order):
            m = made[p]
            m.rate = want[p]
            for q, v in m.needs.items():
                want[q] += m.rate * v / m.makes[p]
            for q, v in m.makes.items():
                if q != p:
                    spare[q] += m.rate * v / m.makes[p]
        return {p: made[p] for p in reversed(order)}, want, spare

    def made_of(p):
        if p not in made:
            e, fuel = best_machine(k, how[p], o.done, [i for i in raw if not k.cat.is_fluid(i)])
            made[p] = Making(p, how[p], e["name"], fuel, *figures(k, how[p], e["name"], fuel))
        return made[p]

    def under(p, seen):
        for q in made[p].needs:
            if q in how and q not in lean and q not in seen:
                seen.add(q)
                under(q, seen)
        return seen
    # what a by-product covers with half of it, as a splitter gives, needs no module of its own
    kept = set(goals)
    while True:
        out, want, spare = plan()
        over = [q for q in lean if want[q] > 0.5 * spare[q]]
        if over:
            lean -= set(over)
            kept |= set(over)
            continue
        q = next((q for q in out if q not in kept and 0 < want[q] <= 0.5 * spare[q]
                  and not any(q in m.makes and q in under(p, set()) for p, m in out.items() if p != q)), None)
        if q is None:
            break
        lean.add(q)
    return o, out, {q: want[q] for q in raw if want[q]}, {q: want[q] for q in lean}


def share_out(makings, goals, raw, cap, fluids):
    """How many modules each thing takes and what each makes. A road carries a belt, and a lane where hands load it, and it comes from one
    module: so a module makes no more than that, nor more than its own inputs' roads bring; then the needs of a thing are dealt out to
    as few modules as can meet them. -> the ways each goal leaves by, [(item, a second)]."""
    most = {i: math.inf if i in fluids else cap for i in raw}
    for p in reversed(makings):                     # a thing after all it is made of
        m = makings[p]
        most[p] = min([math.inf if p in fluids else cap / 2] + [most[q] * m.makes[p] / v for q, v in m.needs.items() if q in most])
    outs = [(g, r / n) for g, r in goals.items() for n in [max(1, math.ceil(r / most.get(g, math.inf) - 1e-6))] for _ in range(n)]
    asks = collections.defaultdict(list)
    for g, r in outs:
        asks[g].append(r)
    for p, m in makings.items():
        loads = []
        for v in sorted(asks[p], reverse=True):
            at = next((i for i, w in enumerate(loads) if w + v <= most[p] * 1.0001), None)
            if at is None:
                loads.append(v)
            else:
                loads[at] += v
        m.copies, m.each = len(loads), max(loads, default=0)
        for w in loads:
            for q, v in m.needs.items():
                asks[q].append(w * v / m.makes[p])
    return outs


def why_not(k, p, got, done, raw):
    """What stands in the way of making a thing: down the recipes to one that nothing here gives."""
    seen = set()
    while True:
        seen.add(p)
        rs = [r for r in k.makes.get(p, ()) if any(w <= done for w in k.recipe_ways(r))]
        if not rs:
            return f"{p} is neither among them nor made by a recipe that is researched; add it to what comes in"
        miss = [i["name"] for i in k.cat.recipe(rs[0])["ingredients"] if i["name"] not in got]
        if not miss or miss[0] in seen:
            return f"{p} has no recipe that starts from them; add it to what comes in"
        p = miss[0]


# -- the search: modules and roads on a field ------------------------------------------------------

DIR = ((0, -1), (1, 0), (0, 1), (-1, 0))            # n e s w


def spin(k, x, y):
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


class Shut(Exception):
    """A walk found no way: ``at`` is where it started."""
    at = (0, 0)


@dataclasses.dataclass
class Part:
    """A written module as the search sees it: a box and its ports, ``ports`` {name: (x, y, side as a number)}."""
    key: str
    recipe: str
    size: tuple
    ports: dict
    ins: list                   # (port, item)
    outs: list
    full: dict                  # {port: a second at the rate it was written for}
    count: int
    main: str                   # what it is there for; the others are by-products
    duty: float
    copies: int = 1             # how many of it, or of its other shape, the plan has
    text: str = ""


def part_of(m, key):
    ports = {n: (*e.cell, "nesw".index(e.side)) for n, e in m.ports.items()}
    return Part(key, m.recipe, m.size, ports, [(n, e.item) for n, e in m.ports.items() if not e.out],
                [(n, e.item) for n, e in m.ports.items() if e.out], {n: e.rate for n, e in m.ports.items()}, m.count, m.product, m.plan.duty, text=m.text)


@dataclasses.dataclass
class Placed:
    part: Part
    x: int
    y: int
    rot: int
    use: float                  # the share of its rate asked of it
    feeds: dict = dataclasses.field(default_factory=dict)       # {in port: its road, or the need still open}


@dataclasses.dataclass
class Road:
    item: str
    src: list                   # ("edge", y) or (placed module, port)
    dst: list                   # ("goal", name) or (placed module, port)
    flow: float
    cells: set = dataclasses.field(default_factory=set)
    waste: bool = False         # a by-product on its way out


@dataclasses.dataclass
class Need:
    """An end of a road still open: ``at`` (x, y, heading), the next cell of the road and the way it goes on."""
    id: int
    at: tuple
    item: str
    rate: float
    dst: tuple = None
    src: tuple = None           # a by-product's port: this road goes forward, to the edge


class Search:
    """One try. It walks backwards from what is wanted: a road piece moves the end of the walk, a module moves it and changes the
    item, and the module's other inputs are walks of their own. A walk ends where a raw thing comes in, on the west edge, or on a
    road of the same thing that has enough to spare: the road is split there, and what lies behind it works more. A by-product walks forward,
    to the east edge or a road of its own that goes there; a later need may take up to half of it, as a splitter gives."""

    def __init__(self, parts, inlets, fluids, W, H, cap, *, keep_off=(), gap=1, reserve=2, heat=None, more=0, limit=60000, greed=1.7):
        self.parts, self.fluids, self.W, self.H, self.cap = parts, fluids, W, H, cap
        self.more = more                            # modules of a thing beyond the plan's, where the ones there are out of reach
        self.gap, self.reserve, self.heat, self.limit, self.greed = gap, reserve, dict(heat or {}), limit, greed
        self.inlets = {i: (v if isinstance(v, int) else list(v)) for i, v in inlets.items()}
        self.taken = [0] * H                        # a row of the field as bits
        self.kept, self.under, self.owner, self.wet = {}, {}, {}, {}
        self.roads, self.placed, self.todo, self.waste, self.edge = [], {}, [], [], set()
        self.looked = 0
        self.ids = itertools.count(1)
        self.take(keep_off)
        self.by, self.shape = collections.defaultdict(list), {}
        for k, p in parts.items():
            for port, item in p.outs:
                self.by[item].append((k, port))
            for r in range(4):
                c = [spin(r, 0, 0), spin(r, p.size[0] - 1, p.size[1] - 1)]
                self.shape[k, r] = ((min(c[0][0], c[1][0]), min(c[0][1], c[1][1]), max(c[0][0], c[1][0]), max(c[0][1], c[1][1])),
                                    {n: (*spin(r, x, y), (d + r) % 4) for n, (x, y, d) in p.ports.items()})
        # about what a thing costs from here to the west edge, and how many modules stand behind it
        self.cost, self.deep = {i: 2.0 for i in inlets}, {i: 0 for i in inlets}
        for _ in range(40):
            for p in parts.values():
                if all(i in self.cost for _n, i in p.ins):
                    v = p.size[0] * p.size[1] / 4 + 8 * (len(p.outs) - 1) + sum(self.cost[i] + 3 for _n, i in p.ins)
                    for _n, i in p.outs:
                        if i not in inlets and v < self.cost.get(i, math.inf) - 1e-9:
                            self.cost[i], self.deep[i] = v, 1 + max([self.deep[q] for _n, q in p.ins] or [0])

    # -- what stands
    def take(self, cells):
        for x, y in cells:
            if 0 <= y < self.H and 0 <= x < self.W:
                self.taken[y] |= 1 << x

    # -- how much more a road can bring
    def spare(self, i, extra, do=False):
        """Whether road ``i`` can carry ``extra`` more, and what makes it can make that; ``do``: it does."""
        r = self.roads[i]
        if r.item not in self.fluids and r.flow + extra > self.cap * 1.0001:
            return False
        if r.waste:
            if r.flow + extra > 0.5 * sum(self.placed[m].use * self.placed[m].part.full[n] for m, n in r.src):
                return False
        elif r.src[0][0] != "edge":
            m, n = r.src[0]
            if not self.work_more(m, (r.flow + extra) / self.placed[m].part.full[n], do):
                return False
        if do:
            r.flow += extra
        return True

    def work_more(self, m, use, do):
        p = self.placed[m]
        if use > 1.0001:
            return False
        if use <= p.use:
            return True
        for n, _item in p.part.ins:
            more, w = (use - p.use) * p.part.full[n], p.feeds[n]
            if isinstance(w, Need):
                if do:
                    w.rate += more
            elif not self.spare(w, more, do):
                return False
        if do:
            p.use = use
        return True

    # -- the west edge
    def inlet(self, item, y):
        """Whether a road of a raw thing may come in at row ``y``: on one of the belts there are of it, clear of the others."""
        v = self.inlets.get(item)
        if v is None or any(abs(y - e) < (2 if item in self.fluids else 1) for e in self.edge):
            return False
        return v > 0 if isinstance(v, int) else y in v

    def any_inlet(self, item):
        return bool(self.inlets.get(item))

    # -- one walk
    def walk(self, need):
        """The cheapest way from an open end to where it can end -> (its steps, how it ended, the rate at each place)."""
        W, H, out = self.W, self.H, need.src is not None
        wet = need.item in self.fluids
        first = (*need.at, need.item)
        blocked = list(self.taken)
        for (x, y), i in self.kept.items():
            if i != need.id and 0 <= y < H and 0 <= x < W:
                blocked[y] |= 1 << x
        whole = (1 << W) - 1
        stand = collections.Counter(p.part.recipe for p in self.placed.values())

        def free(x, y, item):
            return 0 <= x < W and 0 <= y < H and not blocked[y] >> x & 1 and (item not in self.fluids or self.wet.get((x, y), item) == item)

        def box_free(b):
            if b[0] < 1 or b[1] < 0 or b[2] > W - 2 or b[3] >= H:
                return False
            m = ((1 << (b[2] - b[0] + 1)) - 1) << b[0]
            round_ = (m | m << self.gap | m >> self.gap) & whole
            return (not any(blocked[y] & m for y in range(b[1], b[3] + 1))
                    and not any(self.taken[y] & round_ for y in range(max(0, b[1] - self.gap), min(H, b[3] + 1 + self.gap))))
        joins = collections.defaultdict(list)
        for i, r in enumerate(self.roads):
            if len(r.cells) >= 3 and (r.waste or not out):
                xs, ys = [c[0] for c in r.cells], [c[1] for c in r.cells]
                joins[r.item].append((i, min(xs), min(ys), max(xs), max(ys)))
        joinable = {(item, i) for item, v in joins.items() for i, *_ in v}

        def left(x, y, item):
            if out:
                v = max(0, W - x)
            elif item in self.inlets:
                v = 2.0 + x if self.any_inlet(item) else math.inf
            else:
                a = 9 * self.deep.get(item, 0) - x          # room for all that stands behind it
                v = self.cost.get(item, math.inf) + (2.5 * a if a > 0 else -0.6 * a)
            for _i, a, b, c, d in joins.get(item, ()):
                v = min(v, max(a - x, 0, x - c) + max(b - y, 0, y - d) + 3)
            return v
        seen, prev, rate, ran = {first: 0.0}, {}, {first: need.rate}, {first: 0}
        heap, tick, looked = [(left(*first[:2], need.item), 0, 0.0, first)], 0, 0

        def crosses(s, cells):
            while s != first:
                s, _, cs = prev[s]
                if not cells.isdisjoint(cs):
                    return True
            return False

        def steps(s):
            got = []
            while s != first:
                q, m, cs = prev[s]
                got.append((q, m, cs))
                s = q
            return got[::-1]
        while heap:
            est, _, d, s = heapq.heappop(heap)
            if est == math.inf:
                break
            if d > seen[s]:
                continue
            x, y, hd, item = s
            if out and x == W and hd == 1 or not out and x == -1 and hd == 3 and self.inlet(item, y) \
                    and (item in self.fluids or rate[s] <= self.cap * 1.0001):
                self.looked += looked
                return steps(s), ("edge", y), rate
            o = self.owner.get((x, y))
            if o is not None and (item, o) in joinable and (out or self.spare(o, rate[s])):
                self.looked += looked
                return steps(s), ("join", o), rate
            looked += 1
            if looked > self.limit:
                break
            if not 0 <= x < W:
                continue
            ways = []
            if free(x, y, item):
                for t, c in ((0, 1.0), (1, 2.5), (3, 2.5)):
                    h = (hd + t) % 4
                    ways.append(((x + DIR[h][0], y + DIR[h][1], h, item), ("road",), frozenset([(x, y)]), c, None))
                dx, dy = DIR[hd]
                for n in range(2, 11 if item in self.fluids else 6):
                    e = x + dx * n, y + dy * n
                    if free(*e, item) and not any(self.under.get((x + dx * i, y + dy * i)) == hd % 2 for i in range(n + 1)):
                        ways.append(((e[0] + dx, e[1] + dy, hd, item), ("under", n), frozenset([(x, y), e]), n + 5.0, None))
            if not out and item not in self.inlets:
                for k, port in self.by.get(item, ()):
                    p = self.parts[k]
                    use = rate[s] / p.full[port]
                    if use > 1.0001 or stand[p.recipe] >= p.copies + self.more:
                        continue
                    r = next(q for q in range(4) if self.shape[k, q][1][port][2] == (hd + 2) % 4)
                    b, ports = self.shape[k, r]
                    ox, oy = x - ports[port][0], y - ports[port][1]
                    box = b[0] + ox, b[1] + oy, b[2] + ox, b[3] + oy
                    if not box_free(box):
                        continue
                    ends = {n: (q[0] + ox + DIR[q[2]][0], q[1] + oy + DIR[q[2]][1], q[2]) for n, q in ports.items() if n != port}
                    names = dict(p.ins + p.outs)
                    if any(c[0] >= 0 and not (free(c[0] + DIR[c[2]][0] * i, c[1] + DIR[c[2]][1] * i, names[n])
                                              or not 0 <= c[0] + DIR[c[2]][0] * i < W) for n, c in ends.items() for i in range(2)):
                        continue
                    cells = frozenset((a, c) for a in range(box[0], box[2] + 1) for c in range(box[1], box[3] + 1))
                    size = 3.0 * max(0, 3 - ran[s]) + p.size[0] * p.size[1] / 4 + 8 * (len(p.outs) - 1)
                    # what comes from the west has to get round a module that takes it on its east side
                    size += sum((3, 12, 3, 0)[ends[n][2]] for n, _i in p.ins)
                    for n, main in p.ins:
                        guard = cells | {(c[0] + DIR[c[2]][0] * z, c[1] + DIR[c[2]][1] * z) for q, c in ends.items() if q != n for z in range(2)}
                        rest = sum(min(left(*ends[q][:2], i), 1e6) + 3 for q, i in p.ins if q != n)
                        ways.append(((*ends[n], main), ("make", k, r, ox, oy, port, n, use, ends), guard, size + rest, use * p.full[n]))
            for t, m, cells, c, rt in ways:
                nd = d + c + (sum(self.heat.get(q, 0) for q in cells) if self.heat else 0)
                if nd >= seen.get(t, math.inf) or crosses(s, cells):
                    continue
                seen[t], prev[t], rate[t] = nd, (s, m, cells), rate[s] if rt is None else rt
                ran[t] = ran[s] + len(cells) if m[0] != "make" else 0
                tick += 1
                heapq.heappush(heap, (nd + self.greed * left(t[0], t[1], t[3]), tick, nd, t))
        self.looked += looked
        e = Shut(f"{need.item} at {need.at[0]},{need.at[1]}: " + (f"nothing in {looked} places" if looked > self.limit else f"shut in after {looked} places"))
        e.at = need.at[:2]
        raise e

    def shuts(self, steps, need):
        """Where something still open would be shut in, were this walk built; or None."""
        W, H = self.W, self.H
        taken = list(self.taken)
        open_ = [(n.at, n.id, n.src is not None, n.item) for n in self.todo + self.waste if n is not need]
        for _s, m, cells in steps:
            for x, y in cells:
                if 0 <= x < W and 0 <= y < H and not (m[0] == "make" and self.outside(m, x, y)):
                    taken[y] |= 1 << x
            if m[0] == "make":
                items = dict(self.parts[m[1]].ins + self.parts[m[1]].outs)
                outs = {n for n, _i in self.parts[m[1]].outs}
                open_ += [(c, None, n in outs, items[n]) for n, c in m[8].items() if n != m[6]]
        front = {}
        for at, _i, _f, _it in open_:
            for z in range(2):
                front.setdefault((at[0] + DIR[at[2]][0] * z, at[1] + DIR[at[2]][1] * z), at)
        enough = 260
        for at, i, fwd, item in open_:
            if (not fwd and at[0] < 0) or (fwd and at[0] >= W):
                continue
            others = {q for q, k in self.kept.items() if k != i and i is not None}

            def free(x, y):
                return 0 <= x < W and 0 <= y < H and not taken[y] >> x & 1 and front.get((x, y), at) == at and (x, y) not in others
            if not free(*at[:2]):
                return at
            seen, todo, got, k = {at}, [at], set(), 0
            while k < len(todo) and len(got) < enough:
                x, y, h = todo[k]
                k += 1
                if x < 0 or x >= W:
                    break
                if not free(x, y):
                    continue
                got.add((x, y))
                nxt = [(x + DIR[(h + z) % 4][0], y + DIR[(h + z) % 4][1], (h + z) % 4) for z in (0, 1, 3)]
                for z in range(2, (10 if item in self.fluids else 5) + 1):
                    c = x + DIR[h][0] * z, y + DIR[h][1] * z
                    if free(*c):
                        nxt.append((c[0] + DIR[h][0], c[1] + DIR[h][1], h))
                for c in nxt:
                    if c not in seen:
                        seen.add(c)
                        todo.append(c)
            else:
                if len(got) < enough:
                    return at
        return None

    def outside(self, m, x, y):
        """Whether a cell of a module's step is one kept before its ports and not of its box."""
        b, _ = self.shape[m[1], m[2]]
        return not (b[0] + m[3] <= x <= b[2] + m[3] and b[1] + m[4] <= y <= b[3] + m[4])

    def sure(self, need):
        """A walk that leaves everything else a way out: where one does not, those cells cost more and it is walked again."""
        at = need.at
        for _ in range(7):
            got = self.walk(need)
            at = self.shuts(got[0], need)
            if at is None:
                return got
            self.warm(at, 6, 1.5)
        e = Shut(f"{need.item}: every way shuts something else in, last at {at[0]},{at[1]}")
        e.at = at[:2]
        raise e

    def warm(self, at, far, by):
        for i in range(-far, far + 1):
            for j in range(-far, far + 1):
                self.heat[at[0] + i, at[1] + j] = self.heat.get((at[0] + i, at[1] + j), 0) + by

    # -- the whole
    def open(self, at, item, rate, *, dst=None, src=None):
        n = Need(next(self.ids), at, item, rate, dst, src)
        (self.waste if src else self.todo).append(n)
        for i in range(self.reserve):
            self.kept.setdefault((at[0] + DIR[at[2]][0] * i, at[1] + DIR[at[2]][1] * i), n.id)
        return n

    def lay(self, i, steps):
        """The cells of a road's steps are its own."""
        r = self.roads[i]
        for s, m, cells in steps:
            r.cells |= cells
            self.take(cells)
            for c in cells:
                self.owner[c] = i
                if r.item in self.fluids:
                    for q in (c, *((c[0] + a, c[1] + b) for a, b in DIR)):
                        self.wet.setdefault(q, r.item)
            if m[0] == "under":
                for n in range(m[1] + 1):
                    self.under[s[0] + DIR[s[2]][0] * n, s[1] + DIR[s[2]][1] * n] = s[2] % 2

    def road(self, item, steps, src, dst, flow, waste=False):
        self.roads.append(Road(item, [src] if src else [], [dst] if dst else [], flow, waste=waste))
        self.lay(len(self.roads) - 1, steps)
        return len(self.roads) - 1

    def fed(self, dst, road):
        if dst[0] != "goal":
            self.placed[dst[0]].feeds[dst[1]] = road

    def waits(self, item):
        """Whether a need of this waits for the road of a by-product: no module is there to make it, and no such road is laid yet."""
        return (item not in self.inlets and all(self.parts[k].main != item for k, _n in self.by.get(item, ()))
                and not any(r.waste and r.item == item for r in self.roads))

    def solve(self, goals):
        """``goals``: (row on the east edge, item, a second, name)."""
        for y, item, rate, name in goals:
            self.open((self.W - 1, y, 3), item, rate, dst=("goal", name))
        while self.todo or self.waste:
            ready = [n for n in self.todo if not self.waits(n.item)]
            if not ready and self.waste:
                self.lead_out(self.waste.pop(0))
                continue
            n = max(ready or self.todo, key=lambda n: self.cost.get(n.item, math.inf))
            self.todo.remove(n)
            self.build(n)
        return self

    def build(self, need):
        steps, end, rate = self.sure(need)
        self.kept = {c: i for c, i in self.kept.items() if i != need.id}
        dst, item, r, run = need.dst, need.item, need.rate, []
        for s, m, cells in steps:
            if m[0] != "make":
                run.append((s, m, cells))
                continue
            _, k, rot, ox, oy, port, main, use, ends = m
            p, name = self.parts[k], f"m{len(self.placed)}"
            self.placed[name] = here = Placed(p, ox, oy, rot, use)
            self.take(c for c in cells if not self.outside(m, *c))
            self.fed(dst, self.road(item, run, (name, port), dst, r))
            run = []
            for n, i in p.ins:
                if n != main:
                    here.feeds[n] = self.open(ends[n], i, use * p.full[n], dst=(name, n))
            for n, i in p.outs:
                if n != port:
                    self.open(ends[n], i, 0, src=(name, n))
            item, r, dst = dict(p.ins)[main], use * p.full[main], (name, main)
            here.feeds[main] = Need(0, (0, 0, 0), item, r)
        if end[0] == "join":
            i = end[1]
            self.spare(i, r, True)
            self.roads[i].dst.append(dst)
            self.lay(i, run)
        else:
            i = self.road(item, run, ("edge", end[1]), dst, r)
            self.edge.add(end[1])
            v = self.inlets[item]
            if isinstance(v, int):
                self.inlets[item] = v - 1
            else:
                v.remove(end[1])
        self.fed(dst, i)

    def lead_out(self, need):
        steps, end, _ = self.sure(need)
        self.kept = {c: i for c, i in self.kept.items() if i != need.id}
        if end[0] == "join":
            self.roads[end[1]].src.append(need.src)
            self.lay(end[1], steps)
        else:
            i = self.road(need.item, steps, need.src, ("out", end[1]), 0, waste=True)
            self.roads[i].dst = [("out", end[1])]


# -- the source of what was found --------------------------------------------------------------------

def pull_apart(text):
    """A written module's file -> (its imports, its modules)."""
    lines = text.split("\n")
    return [l for l in lines if l.startswith("import ")], "\n".join(itertools.dropwhile(lambda l: l.startswith(("#", "import ")) or not l, lines))


def source(s, goals, title):
    """The factory as a design: its modules, the ports on its edges, where each module stands, and a net for each road."""
    imports, mods = set(), {}
    for p in s.placed.values():
        i, body = pull_apart(p.part.text)
        imports |= set(re.sub(r"import | from.*", "", i[0]).split(", ")) if i else set()
        mods.setdefault(p.part.key, body)
    used, names = set(), {}

    def name(base):
        n, k = base, 1
        while n in used:
            k += 1
            n = f"{base}_{k}"
        used.add(n)
        return n
    ports, nets, stands = [], [], []
    goal = {g[3]: name(ident(g[1])) for g in goals}
    for y, item, rate, g in goals:
        ports.append(f"port {goal[g]}: out {item} @({s.W - 1}, {y}, e) rate={rate:.6g}/s")
    for m, p in s.placed.items():
        names[m] = name("make_" + ident(p.part.main))
        duty = f"<duty={math.ceil(p.part.duty * p.use * 1e4 - 1e-3) / 1e4:g}>" if p.use < 0.9995 else ""
        stands.append(f"{names[m]} = {p.part.key}{duty} @({p.x}, {p.y}{f', rot {p.rot}' if p.rot else ''})")
    for r in s.roads:
        base = ident(r.item)

        def end(e):
            if e[0] == "goal":
                return goal[e[1]]
            if e[0] == "edge":
                q = name(base + "_in")
                ports.append(f"port {q}: in {r.item} @(0, {e[1]}, w)")
                return q
            if e[0] == "out":
                q = name(base + "_left")
                ports.append(f"port {q}: out {r.item} @({s.W - 1}, {e[1]}, e)")
                return q
            return f"{names[e[0]]}.{e[1]}"
        nets.append(f"net {name('road_' + base)}: {', '.join(end(e) for e in r.src)} -> {', '.join(end(e) for e in r.dst)}")
    head = [l for h in title for l in wrap("# " + h)]
    imp = [f'import {", ".join(sorted(imports))} from "machines.fk"'] if imports else []
    return "\n".join([*head, "", *imp, "", *(m + "\n" for m in mods.values()), f"box (0, 0) ({s.W - 1}, {s.H - 1})", *ports, *stands, *nets]) + "\n"


def cells_of(text):
    """The kinds of module a design's rows are stacked from: each is laid once, for all its copies."""
    return sorted(set(re.findall(r"^module (\w+Cell)<", text, re.M)))


def compile_design(text, o, size, keep_off=(), *, seconds=300):
    """The design compiled with what the research offers, and powered -> (what is wrong, the layout)."""
    t0 = time.time()
    w, h = size
    off = frozenset(keep_off) | {(x, y) for x in range(-8, w + 8) for y in range(-8, h + 8) if not (0 <= x < w and 0 <= y < h)}
    with tempfile.TemporaryDirectory(prefix="fk-arrange-") as tmp:
        f = os.path.join(tmp, "factory.fk")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        e = Effort(lanes=True, ground=True, inserters=o.hands, tier=o.belt)
        got = route_hierarchy(f, options=Options(effort=Scoped(e), keep_off=off), kinds=cells_of(text), stop=lambda: time.time() - t0 > seconds)
    d, r = got.design, got.routed
    j = judge(d, r.layout, got.table, routed=r)
    bad = [f"{x.code} {x.where} {x.msg}" for x in (*d.findings, *j.findings) if not x.warning]
    if not j.verdict.complete and not bad:
        bad = [str(j.verdict)]
    standing = [k for k, q in r.layout.entities.items() if "electric-pole" in q.name]
    c = place_poles(r.layout, pole=list(o.poles), standing=standing, keep_off=off)
    bad += [f"power: {x.msg}" for x in c.findings if x.code != "no-source" and not x.warning]
    return bad, merge(r.layout, c.layout)


# -- the whole ---------------------------------------------------------------------------------------

@dataclasses.dataclass
class Arranged:
    """A factory. ``complete``: the toolkit's verdict on all of it, power included; ``short``: what is wrong where it is not."""
    text: str
    complete: bool
    short: list
    size: tuple
    layout: object
    makings: dict
    placed: dict
    roads: list
    raw: dict                   # {raw item: a second it takes}
    left: dict                  # {by-product: a second that leaves}
    offer: object
    tries: int
    lines: tuple = ()

    def write(self, path):
        """The source into a file -> its path."""
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.text)
        return path

    def make_script(self, source, layout):
        """The text of a make script that compiles the file ``source`` into ``layout``: each module's cell is laid once."""
        w, h = self.size
        return f'''from fk.api import *
from scripts.hierarchy import route_hierarchy

force(research={research_text(self.offer.research)})
outside = frozenset((x, y) for x in range(-8, {w + 8}) for y in range(-8, {h + 8}) if not (0 <= x < {w} and 0 <= y < {h}))
effort = {effort_text(self.offer)}
r = route_hierarchy("{source}", options=Options(effort=Scoped(effort), keep_off=outside), kinds={cells_of(self.text)!r})
j = judge(r.design, r.routed.layout, r.table, routed=r.routed)
print(j.verdict)
for f in j.findings:
    if not f.warning:
        print(f.code, f.where, f.msg)
layout = r.routed.layout
poles = place_poles(layout, keep_off=outside, pole={list(self.offer.poles)!r}, standing=[k for k, e in layout.entities.items() if "electric-pole" in e.name])
write_layout(merge(layout, poles.layout), "{layout}")
'''


def write_parts(k, o, makings, W, show):
    """A module for each thing, and one of four machines or more in a second shape with a row more: in an odd number of rows what it makes
    leaves opposite to where its ingredients enter, in an even number beside them."""
    parts = {}
    for m in makings.values():
        t, got = time.time(), []
        for more in (0, 1):
            try:
                got.append(author(m.recipe, m.each, machine=m.machine, fuel=m.fuel or None, pair=False, product=m.item, exact=True, belt=o.belt,
                                  inserter=o.hands, research=o.research, rows=got[0].rows + 1 if more else None, width=max(16, W // 3), kinds=k, seconds=40))
            except CannotAuthor as e:
                if not more:
                    raise CannotArrange(f"no module for {m.item}: {e}") from None
            if got[0].count < 4:
                break
        for i, a in enumerate(got):
            key = a.name + ("B" if i else "")
            a.text = re.sub(rf"\b{a.name}(Cell|Machine)?\b", lambda q: key + (q[1] or ""), a.text)
            parts[key] = part_of(a, key)
            parts[key].copies = m.copies
        show(f"{m.item}: {a_minute(m.rate)}/min, {m.copies * got[0].count} {m.machine}" + (f" in {m.copies} modules" if m.copies > 1 else "")
             + f", {' or '.join(f'{g.size[0]}x{g.size[1]}' for g in got)}, {time.time() - t:.1f} s")
    return parts


def arrange(goals, raw, area=None, *, research=None, belt=None, inserter=None, avoid=(), keep_off=(), tries=12, seconds=600, show=None, kinds=None):
    """A factory that makes ``goals`` ({item: rate}) from ``raw`` ({item: how many belts of it come in, or the rows of the west
    edge they come in at}) on ``area`` (columns, rows) -> Arranged, the first arrangement the toolkit compiles complete, else the one with the
    least wrong, which says what that is."""
    show = show or (lambda s: None)
    k = kinds or Kinds()
    t0 = time.time()
    goals = {g: rate_of(r) for g, r in goals.items()}
    fluids = {i for r in k.cat.recipes() for part in ("ingredients", "products") for i in (q["name"] for q in r[part]) if k.cat.is_fluid(i)}
    o, makings, takes, lean = choose(goals, raw, kinds=k, research=research, belt=belt, inserter=inserter, avoid=avoid)
    cap = k.cat.belt_throughput(o.belt)
    for i, v in takes.items():
        n = raw[i] if isinstance(raw[i], int) else len(raw[i])
        if i not in fluids and v > n * cap * 1.0001:
            raise CannotArrange(f"{a_minute(v)} {i} a minute are needed and {plural(n, o.belt)} of it "
                                f"{'brings' if n == 1 else 'bring'} {a_minute(n * cap)}: bring {math.ceil(v / cap)}, or ask for less")
    for i in raw:
        if i not in takes:
            show(f"{i}: nothing here takes it")
    for i, v in lean.items():
        show(f"{i}: {a_minute(v)}/min, from what {' and '.join(m.recipe for m in makings.values() if i in m.makes)} leaves")
    W, H = area or (0, 0)
    outs = share_out(makings, goals, takes, cap, fluids)
    parts = write_parts(k, o, makings, W or 60, show)
    if not area:
        A = 5.0 * sum(p.size[0] * p.size[1] * p.copies for p in {p.recipe: p for p in parts.values()}.values()) + 300
        W, H = max(30, round((A * 1.8) ** 0.5)), max(20, round((A / 1.8) ** 0.5))
    best, heat, last = None, {}, None
    for t in range(tries):
        if time.time() - t0 > seconds:
            break
        if not area and t and t % 4 == 0:
            W, H = round(W * 1.15), round(H * 1.15)
        rows = [(round((i + 0.5) * H / len(outs)), g, r, f"{g}#{i}") for i, (g, r) in enumerate(outs)]
        s = Search(parts, {i: raw[i] for i in takes}, fluids, W, H, cap, keep_off=keep_off, heat=heat, gap=(1, 2, 1, 2, 3, 2)[t % 6], reserve=(2, 3, 4)[t % 3],
                   more=t // 4)
        try:
            s.solve(rows)
        except Shut as e:
            last = str(e)
            show(f"try {t + 1}: {W}x{H}, no way for {e}")
            for i in range(-4, 5):
                for j in range(-4, 5):
                    heat[e.at[0] + i, e.at[1] + j] = heat.get((e.at[0] + i, e.at[1] + j), 0) + 0.4
            continue
        left = {r.item: sum(s.placed[m].use * s.placed[m].part.full[n] for m, n in r.src) - r.flow for r in s.roads if r.waste}
        title = headline(goals, takes, left, s, o)
        text = source(s, rows, title)
        t1 = time.time()
        bad, layout = compile_design(text, o, (W, H), keep_off, seconds=max(30, seconds - (time.time() - t0)))
        show(f"try {t + 1}: {W}x{H}, {plural(len(s.placed), 'module')}, {plural(len(s.roads), 'road')}, looked at {s.looked} places; "
             + ("complete" if not bad else f"{plural(len(bad), 'problem')}, first: {bad[0][:160]}") + f" ({time.time() - t1:.1f} s)")
        if bad:
            text = "\n".join(l for b in [f"NOT complete, {plural(len(bad), 'problem')}:", *bad[:12]] for l in wrap("# " + b)) + "\n" + text
        got = Arranged(text, not bad, bad, (W, H), layout, makings, s.placed, s.roads, takes, left, o, t + 1, tuple(title))
        if best is None or len(bad) < len(best.short):
            best = got
        if not bad:
            return best
    if best is None:
        raise CannotArrange(f"no arrangement found on {W}x{H} in {plural(tries, 'try')}, the last: {last}. Give it a larger area, or more tries")
    return best


def headline(goals, takes, left, s, o):
    def say(d):
        return ", ".join(f"{i} {a_minute(v)}" for i, v in d.items())
    out = [f"{' and '.join(goals)}: {plural(len(s.placed), 'module')}, {sum(p.part.count for p in s.placed.values())} machines on {s.W}x{s.H}",
           f"makes a minute: {say(goals)}", f"takes a minute: {say(takes)}"]
    if any(v > 1e-9 for v in left.values()):
        out.append(f"by-products that have to be taken away, or what makes them stops: {say({i: v for i, v in left.items() if v > 1e-9})}")
    return out + [f"compiled with force(research={research_text(o.research)}) and", effort_text(o)]


def main(argv=None):
    a = argparse.ArgumentParser(prog="python3.12 -m scripts.arrange", description=__doc__)
    a.add_argument("goal", nargs="+", help="ITEM=RATE, as automation-science-pack=30/min")
    a.add_argument("--raw", action="append", required=True, help="ITEM or ITEM=BELTS or ITEM@ROW,ROW: what comes in on the west edge")
    a.add_argument("--area", help="COLUMNSxROWS (default: as large as it needs)")
    a.add_argument("-o", "--out", default="factory.fk")
    a.add_argument("--make", metavar="FILE", help="also write a make script for it")
    a.add_argument("--layout", metavar="FILE", help="also write the compiled layout (.fkp)")
    a.add_argument("--research")
    a.add_argument("--belt")
    a.add_argument("--inserter", action="append")
    a.add_argument("--avoid", action="append", default=[], help="a recipe not to use")
    a.add_argument("--tries", type=int, default=12)
    q = a.parse_args(argv)
    try:
        goals = dict(g.split("=", 1) if "=" in g else (g, "15/min") for g in q.goal)
        raw = {}
        for r in q.raw:
            m = re.fullmatch(r"([\w-]+)(?:=([1-9]\d*)|@(\d+(?:,\d+)*))?", r)
            if not m:
                raise CannotArrange(f"--raw {r}: write ITEM, ITEM=2 for two belts of it, or ITEM@10,11 for the rows it comes in at")
            raw[m[1]] = [int(v) for v in m[3].split(",")] if m[3] else int(m[2] or 1)
        if q.area and not re.fullmatch(r"\d+x\d+", q.area):
            raise CannotArrange(f"--area {q.area}: write COLUMNSxROWS, as 90x50")
        area = tuple(int(v) for v in q.area.split("x")) if q.area else None
        m = arrange(goals, raw, area, research=q.research, belt=q.belt, inserter=q.inserter, avoid=q.avoid, tries=q.tries, show=lambda s: print(s, flush=True))
    except Misuse as e:
        print(e)
        return 1
    m.write(q.out)
    if q.make:
        with open(q.make, "w", encoding="utf-8") as f:
            f.write(m.make_script(os.path.basename(q.out), os.path.basename(q.out).removesuffix(".fk") + ".fkp"))
    if q.layout:
        write_layout(m.layout, q.layout)
    print(f"{q.out}: " + ("complete" if m.complete else "NOT complete:"), *(m.short[:12]), sep="\n  " if not m.complete else "")
    return 0 if m.complete else 2


if __name__ == "__main__":
    sys.exit(main())
