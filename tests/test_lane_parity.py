"""5.0 finish, W2: the parity harness for the lane search's two legs.

A fixed-seed corpus of ``LaneJob``s (``corpus()``), each routed twice: under ``FK_NATIVE=check``
(every leg run in fkroute and in ``_leg_py``, an AssertionError on the first difference) and
under ``FK_NATIVE=0`` (Python alone). The two results must be one: ``Result.key()``, every
``LaneTree.key()``, the order kept, the cost, the problems and the log.

The corpus is made of families, one per kind of job the search takes (belt ends stated in
lanes, pairs, hosts with passengers, machine drivers and taps, hand options, straight nets,
machine-to-machine links, a standing tree grown, waypoints, soft prices and other price sets),
so a move the kernel mirrors is on some job's path. ``CoverageTest`` holds that: the legs the
kernel ran, the moves on the paths, the tree's hops.

With no fkroute at all (or FK_NATIVE=0) ``native_on()`` is False, every leg runs in Python and
there is nothing to compare: the comparing tests are *skipped*, never passed. A kernel that is
not the one ``lanesearch.KERNEL`` names (a stale one found first on the path) is an error:
``native_on()`` raises ``KernelMismatch`` naming tools/native_build.py. ``PlantedTest`` plants one-line
changes in ``_leg_py``'s own source and holds that the corpus catches each.

    python -m unittest tests.test_lane_parity            (inside 30 s)
    python tests/test_lane_parity.py --list              the corpus, a line a job
"""
import inspect
import os
import random
import re
import sys
import time
import unittest
from unittest import mock

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import arms, handopts, lanesearch as ls, steiner
from fkcore.steiner import Grid

N, E, S, W = 0, 1, 2, 3
A, B, F = 1, 2, ls.FOREIGN
#: a leg's node limit in the corpus: small, so a job with no route costs little
LIMIT = 4000
RATES = {"inserter": 0.83, "long-handed-inserter": 1.15, "fast-inserter": 2.31}
PRICES = {"inserter": 1.0, "long-handed-inserter": 1.6, "fast-inserter": 2.2}


def kernel():
    """The fkroute ``import`` found, as it names itself, or None."""
    n = steiner._native
    return None if n is None else str(getattr(n, "__version__", "?"))


def why_python():
    """Why the legs run in Python here (the skip's reason)."""
    if os.environ.get("FK_NATIVE", "1") == "0":
        return "FK_NATIVE=0: the legs run in Python, nothing to compare"
    try:
        import fkroute
        found = f"fkroute {getattr(fkroute, '__version__', '?')} ({fkroute.__file__})"
    except ImportError:
        found = "no fkroute"
    return (f"{found}: the legs run in Python, nothing to compare (python tools/native_build.py "
            f"builds {ls.KERNEL})")


# -- the corpus -------------------------------------------------------------------------------------
class Case:
    """One job of the corpus: the ground, the job, the standing hosts and how ``route`` is asked."""

    def __init__(self, name, occ, job, hosts=(), size=(22, 16), soft=None, costs=None,
                 orders=None, ug_open=False):
        self.name, self.occ, self.job = name, set(occ), job
        self.hosts = hosts if isinstance(hosts, ls.Hosts) else list(hosts)   # (its alias kept)
        self.size, self.soft, self.costs, self.orders = size, soft, costs, orders
        self.ug_open = ug_open

    def grid(self):
        w, h = self.size
        occ = set(self.occ)
        occ |= {(x, y) for x in range(-1, w + 1) for y in (-1, h)}
        occ |= {(x, y) for x in (-1, w) for y in range(-1, h + 1)}
        g = Grid(occ, (), {0: set(), 1: set()})
        if self.soft:
            g.soft = dict(self.soft)
        return g

    def route(self, mode):
        """The job routed with FK_NATIVE = ``mode``, on a ground of its own."""
        costs = self.costs
        with mock.patch.dict(os.environ, {"FK_NATIVE": mode}):
            if not self.ug_open:
                return ls.route(self.grid(), self.job, hosts=self.hosts, costs=costs,
                                limit=LIMIT, orders=self.orders)
            # route --cost's open-ground tunnels: the kernel's ground reads steiner's prices
            with mock.patch.dict(steiner.COSTS, {"ug_open": True}):
                return ls.route(self.grid(), self.job, hosts=self.hosts,
                                costs=dict(costs or ls.COSTS, ug_open=True), limit=LIMIT,
                                orders=self.orders)


def _rects(rnd, sizes, w=20, h=14, gap=1):
    """Rects (x0, y0, x1, y1), x1 and y1 outside, ``gap`` tiles apart, or None where one of
    ``sizes`` [(wd, ht)] finds no room."""
    out = []
    for wd, ht in sizes:
        for _ in range(100):
            x, y = rnd.randint(1, w - wd - 1), rnd.randint(1, h - ht - 1)
            rc = (x, y, x + wd, y + ht)
            if all(rc[2] + gap <= o[0] or o[2] + gap <= rc[0] or rc[3] + gap <= o[1]
                   or o[3] + gap <= rc[1] for o in out):
                out.append(rc)
                break
        else:
            return None
    return out


def _tiles(rects):
    return {(x, y) for rc in rects for x in range(rc[0], rc[2]) for y in range(rc[1], rc[3])}


def _host_row(rnd, w, h):
    """A standing belt row heading east with a tunnel in it some of the time."""
    y, x0 = rnd.randrange(2, h - 2), rnd.randrange(0, 6)
    x1 = min(w - 1, x0 + rnd.randrange(6, 14))
    lanes_ = rnd.choice([(F, 0), (0, F), (0, 0)])
    row = [((x, y), E, "belt", lanes_) for x in range(x0, x1)]
    occ = set()
    if x1 - x0 >= 8 and rnd.random() < 0.5:
        a = rnd.randrange(2, 4)
        b = a + rnd.randrange(2, 4)
        occ = {(x0 + i, y) for i in range(a + 1, b)}           # what the tunnel passes under
        row = [r for r in row if not x0 + a < r[0][0] < x0 + b]
        row = [((t, hd, "ug_in" if t[0] == x0 + a else "ug_out" if t[0] == x0 + b else kind, ln))
               for t, hd, kind, ln in row]
    return row, occ


def fam_ends(rnd):
    """Belt ends stated in lanes: one or two nets from belt ends or chests, hosts to ride."""
    w, h = 22, 16
    occ = {(rnd.randrange(w), rnd.randrange(h)) for _ in range(rnd.randrange(20, 70))}
    hosts = []
    if rnd.random() < 0.5:
        hosts, under = _host_row(rnd, w, h)
        occ -= {t for t, *_r in hosts}
        occ |= under | {t for t, *_r in hosts}
    two = rnd.random() < 0.6
    ids = [A, B] if two else [A]
    starts, sources = {}, {}
    used = {t for t, *_r in hosts}
    for me in ids:
        if rnd.random() < 0.3:
            x, y = rnd.randrange(1, 5), rnd.randrange(1, h - 1)
            if (x, y) in used:
                x, y = 1, 0
            occ.add((x, y))
            used.add((x, y))
            sources[me] = [(f"box{me}", (x, y, x + 1, y + 1))]
        else:
            y = rnd.randrange(0, h)
            starts[me] = [((0, y), E, rnd.choice([(me, me), (me, 0), (0, me)]))]
            occ.discard((0, y))
            used.add((0, y))
        if rnd.random() < 0.3:
            y = rnd.randrange(0, h)
            if (0, y) not in used:
                starts.setdefault(me, []).append(((0, y), E, (me, me)))
                occ.discard((0, y))
                used.add((0, y))
    goals = []
    for _ in range(rnd.randrange(1, 3)):
        t = (rnd.randrange(12, w), rnd.randrange(h))
        if t in used:
            continue
        used.add(t)
        occ.discard(t)
        if two:
            need = rnd.choice([(A, B), (A, B), (A, 0), (0, B), (A, ls.ANY)])
        else:
            need = rnd.choice([(A, A), (A, 0), (0, A), (A, ls.ANY), (ls.ANY, A)])
        goals.append(ls.Fixed(f"c{len(goals)}", t, rnd.randrange(4), need))
    if not goals:
        return None
    job = ls.LaneJob(["a", "b"] if two else ["a"], starts, sources, goals,
                     no_stub=rnd.random() < 0.15)
    return Case("", occ, job, hosts, (w, h))


def fam_prices(rnd):
    """``fam_ends`` under other prices: soft tiles (a negotiation's), a dear belt, open-ground
    tunnels."""
    c = fam_ends(rnd)
    if c is None:
        return None
    kind = rnd.choice(["soft", "soft", "belt2", "open", "ug"])
    if kind == "soft":
        w, h = c.size
        c.soft = {(rnd.randrange(w), rnd.randrange(h)): rnd.choice([0.5, 1.0, 2.5, 4.0])
                  for _ in range(rnd.randrange(10, 60))}
    elif kind == "belt2":
        c.costs = dict(ls.COSTS, belt=2.0)
    elif kind == "ug":
        c.costs = dict(ls.COSTS, ug=3.0, turn=0.2, max_ug=7)
    else:
        c.ug_open = True
    return c


def fam_soft(rnd):
    """``fam_way`` or ``fam_ends`` on soft ground almost everywhere, at prices that are not
    binary fractions (a ring's ``NEG_PRES * asked / len(tiles)``): a sum taken in another order
    is another float, and a tie goes another way."""
    c = (fam_way if rnd.random() < 0.6 else fam_ends)(rnd)
    if c is None:
        return None
    w, h = c.size
    c.soft = {(x, y): rnd.choice([0.1, 0.2, 0.3, 1 / 3, 1 / 7, 0.7])
              for x in range(w) for y in range(h) if rnd.random() < 0.8}
    return c


def fam_taps(rnd):
    """Machines fed by inserters: chests and belt ends into taps, a count or a lane need,
    reroute rounds."""
    ns, nt = rnd.randint(0, 3), rnd.randint(1, 4)
    rects = _rects(rnd, [(rnd.choice([1, 2]),) * 2 for _ in range(ns)]
                   + [(rnd.randint(1, 3), rnd.randint(1, 3)) for _ in range(nt)])
    if rects is None:
        return None
    occ = _tiles(rects)
    occ |= {(rnd.randrange(20), rnd.randrange(14)) for _ in range(rnd.randrange(0, 12))} - \
        {(x, 0) for x in range(20)}
    srcs = [(f"s{i}", rc) for i, rc in enumerate(rects[:ns])]
    starts = {}
    if not srcs or rnd.random() < 0.6:
        x = rnd.randint(0, 19)
        starts = {A: [((x, 0), S, rnd.choice([(A, A), (A, A), (A, 0), (0, A)]))]}
    goals = []
    for i, rc in enumerate(rects[ns:]):
        wide = starts and starts[A][0][2] == (A, A) and not srcs and rnd.random() < 0.2
        goals.append(ls.Tap(f"t{i}", rc, {A}, k=rnd.choice([1, 1, 2]),
                            need=(A, A) if wide else None))
    hands = rnd.choice([None, None, ("inserter",), ("long-handed-inserter", "inserter")])
    job = ls.LaneJob(["a"], starts=starts, sources={A: srcs} if srcs else None, goals=goals,
                     hands=hands, rounds=rnd.choice([0, 0, 3]), no_stub=rnd.random() < 0.5)
    return Case("", occ, job, size=(20, 14))


def fam_options(rnd):
    """Hand options (5.0 step 2.3): a tap met by any of its hand sets, a driver's ``Put``, a
    lane's cap, the far row last or with the rest."""
    ns, nt = rnd.randint(0, 2), rnd.randint(1, 3)
    rects = _rects(rnd, [(3, 3)] * (ns + nt), gap=2)
    if rects is None:
        return None
    occ = _tiles(rects)
    srcs = [(f"s{i}", rc) for i, rc in enumerate(rects[:ns])]
    starts = {}
    if not srcs or rnd.random() < 0.5:
        x = rnd.randint(0, 19)
        if (x, 1) in occ:
            return None
        starts = {A: [((x, 0), S, (A, A))]}
    goals, puts, rates = [], {}, {}
    for i, rc in enumerate(rects[ns:]):
        flow = rnd.choice([0.5, 1.0, 1.9, 2.6, 4.0])
        opts = handopts.options(flow, RATES, PRICES, room={1: 6, 2: 6})
        goals.append(ls.Tap(f"t{i}", rc, {A}, options=opts, prices=PRICES, rates=RATES,
                            flow=flow))
    for key, _rc in srcs:
        flow = rnd.choice([0.8, 1.6, 2.4])
        puts[key] = ls.Put(handopts.options(flow, RATES, PRICES, room={1: 6, 2: 6}), PRICES,
                           RATES, flow)
        rates[key] = flow
    job = ls.LaneJob(["a"], starts=starts, sources={A: srcs} if srcs else None, goals=goals,
                     rates=rates, cap=rnd.choice([None, 7.5]), puts=puts,
                     far_last=rnd.random() < 0.7, no_stub=True)
    return Case("", occ, job, size=(20, 14))


def fam_straight(rnd):
    """A straight net (D4): a belt end down a lane, taps along it, things to tunnel under."""
    h = 16
    x = rnd.randint(5, 14)
    occ, goals = set(), []
    y = rnd.randint(2, 4)
    while y < h - 3 and len(goals) < 4:
        side = rnd.choice([-1, 1])
        d = rnd.choice([2, 2, 3])          # a hand's tile, or a long hand's two, between
        rc = (x + side * d - (2 if side < 0 else 0), y, x + side * d + (1 if side < 0 else 3), y + 3)
        occ |= _tiles([rc])
        goals.append(ls.Tap(f"t{len(goals)}", rc, {A}, k=rnd.choice([1, 2])))
        y += rnd.randint(3, 5)
    for _ in range(rnd.randint(0, 2)):                 # a pole on the lane: the net tunnels
        occ.add((x, rnd.randint(2, h - 2)))
    occ.discard((x, 0))
    occ.discard((x, 1))
    job = ls.LaneJob(["a"], starts={A: [((x, 0), S, (A, A))]}, goals=goals, straight=True,
                     no_stub=True)
    return Case("", occ, job, size=(20, h))


def fam_links(rnd):
    """Machine-to-machine links (5.0 step 2) beside the belts: machines close by, the search
    on for the ends no hand joins."""
    rects = _rects(rnd, [(3, 3)] * rnd.randint(3, 5), w=16, h=12, gap=rnd.choice([1, 1, 2]))
    if rects is None:
        return None
    ns = rnd.randint(1, 2)
    srcs = [(f"s{i}", rc) for i, rc in enumerate(rects[:ns])]
    goals = [ls.Tap(f"t{i}", rc, {A}) for i, rc in enumerate(rects[ns:])]
    link_k = {(sk, g.name): rnd.choice([1, 2]) for sk, _r in srcs for g in goals}
    job = ls.LaneJob(["a"], sources={A: srcs}, goals=goals, arms=arms.Arms(),
                     link_k=link_k, direct=True, rounds=rnd.choice([0, 3]), no_stub=True)
    return Case("", _tiles(rects), job, size=(16, 12))


def fam_standing(rnd):
    """A net that stands (5.0 step 3) and grows: its belt row seeded as the tree, new taps and
    a new driver searched off it and into it."""
    y, x0, x1 = rnd.randint(5, 8), rnd.randint(1, 3), rnd.randint(11, 15)
    row = [((x, y), E, "belt") for x in range(x0, x1)]
    rects, tries = [], 0
    while len(rects) < rnd.randint(1, 3) and tries < 50:
        tries += 1
        wd = rnd.randint(1, 3)
        rx = rnd.randint(1, 17 - wd)
        ry = rnd.choice([rnd.randint(0, y - wd - 1), rnd.randint(y + 2, 14 - wd)])
        rc = (rx, ry, rx + wd, ry + wd)
        if all(rc[2] + 1 <= o[0] or o[2] + 1 <= rc[0] or rc[3] + 1 <= o[1] or o[3] + 1 <= rc[1]
               for o in rects):
            rects.append(rc)
    if not rects:
        return None
    nsrc = 1 if len(rects) > 1 and rnd.random() < 0.5 else 0
    srcs = [(f"s{i}", rc) for i, rc in enumerate(rects[:nsrc])]
    goals = [ls.Fixed("end", (x1 - 1, y), E, (A, ls.ANY))]
    goals += [ls.Tap(f"t{i}", rc, {A}) for i, rc in enumerate(rects[nsrc:])]
    job = ls.LaneJob(["a"], starts={A: [((x0, y), E, (A, A))]},
                     sources={A: srcs} if srcs else None, goals=goals,
                     standing={A: ls.Standing(row)}, no_stub=True, rounds=rnd.choice([0, 3]))
    return Case("", _tiles(rects), job, size=(18, 14))


def fam_way(rnd):
    """A waypoint (PLAN-4.0 N3) on a pair's stem: the stem passes a tile holding its lanes."""
    w, h = 22, 16
    occ = {(rnd.randrange(w), rnd.randrange(h)) for _ in range(rnd.randrange(10, 40))}
    ya, yb = rnd.sample(range(1, h - 1), 2)
    way = (rnd.randrange(8, 12), rnd.randrange(2, h - 2))
    end = (rnd.randrange(15, w - 1), rnd.randrange(1, h - 1))
    occ -= {(0, ya), (0, yb), way, end, (1, ya), (1, yb)}
    goals = [ls.Way("w", way, (A, B), edir=rnd.choice([None, E])),
             ls.Fixed("c", end, rnd.choice([N, E, S]), (A, B))]
    job = ls.LaneJob(["a", "b"], starts={A: [((0, ya), E, (A, A))], B: [((0, yb), E, (B, B))]},
                     goals=goals)
    return Case("", occ, job, size=(w, h))


def fam_hop(rnd):
    """5.0.30 (kernel 0.5.14): a long hand's hop. A belt end or a source on one side of a wall
    (a row or a column of blocked tiles, with gaps a tunnel or a hop may take), machines with a
    small flow on the other: a leg may cross by a tunnel or by a long hand over the wall."""
    w, h = 20, 14
    horiz = rnd.random() < 0.5
    at = rnd.randint(4, 6)
    occ = set()
    for k in range(w if horiz else h):
        if rnd.random() < 0.85:
            occ.add((k, at) if horiz else (at, k))
    if rnd.random() < 0.5:                 # a second wall a tile on: a hop's other gap
        for k in range(w if horiz else h):
            if rnd.random() < 0.6:
                occ.add((k, at + 2) if horiz else (at + 2, k))
    occ |= {(rnd.randrange(w), rnd.randrange(h)) for _ in range(rnd.randrange(0, 6))}
    far = at + 4
    rects = []
    for _i in range(rnd.randint(1, 3)):
        sz = rnd.randint(1, 3)
        for _try in range(20):
            a, b = rnd.randint(0, (w if horiz else h) - sz), rnd.randint(far, (h if horiz else w) - sz)
            rc = (a, b, a + sz, b + sz) if horiz else (b, a, b + sz, a + sz)
            tiles = {(x, y) for x in range(rc[0] - 1, rc[2] + 1) for y in range(rc[1] - 1, rc[3] + 1)}
            if not tiles & (occ | _tiles(rects)):
                rects.append(rc)
                break
    if not rects:
        return None
    occ = (occ | _tiles(rects))
    x = rnd.randint(2, (w if horiz else h) - 3)
    start = ((x, 0), S) if horiz else ((0, x), E)
    occ -= {start[0]}
    lanes = rnd.choice([(A, A), (A, 0), (0, A)])
    goals = [ls.Tap(f"t{i}", rc, {A}, k=1, flow=rnd.choice([None, 0.4, 0.9, 3.0]))
             for i, rc in enumerate(rects)]
    job = ls.LaneJob(["a"], starts={A: [(start[0], start[1], lanes)]}, goals=goals,
                     rounds=rnd.choice([0, 0, 2]), no_stub=rnd.random() < 0.5)
    costs = dict(ls.COSTS, long_carry=rnd.choice([0.5, 1.0, 3.0, 3.0]), ug=rnd.choice([6.0, 9.0]),
                 carry_kinds=(("inserter", 0.83), ("fast-inserter", 2.31)),
                 long_carry_name="long-handed-inserter", long_carry_rate=1.15)
    return Case("", occ, job, size=(w, h), costs=costs)


def fam_alias(rnd):
    """A belt end with belts of the net's own standing on behind it (the finish's W11,
    ``Hosts.alias``: a template's feed belt): a leg that enters or rides onto one of them meets
    the end there (kernel 0.5.10, the finish's W17). The end's own tile is walled in on some
    seeds, so the row is the only way in."""
    w, h = 22, 16
    occ = {(rnd.randrange(w), rnd.randrange(h)) for _ in range(rnd.randrange(10, 40))}
    y, gx = rnd.randrange(2, h - 2), rnd.randrange(8, 13)
    x1 = min(w - 1, gx + 1 + rnd.randrange(3, 8))
    lanes_ = rnd.choice([(0, 0), (0, 0), (0, F), (F, 0)])
    row = [((x, y), E, "belt", lanes_) for x in range(gx + 1, x1)]
    tiles = {t for t, *_r in row}
    occ -= {(gx, y)}
    occ |= tiles
    if rnd.random() < 0.75:
        occ |= {(gx - 1, y), (gx, y - 1), (gx, y + 1)}          # the end only by its row
    starts, used = {}, {(gx, y)} | tiles
    for _ in range(rnd.randint(1, 2)):
        sy = rnd.randrange(0, h)
        if (0, sy) in used:
            continue
        starts.setdefault(A, []).append(((0, sy), E, rnd.choice([(A, A), (A, 0), (0, A)])))
        occ.discard((0, sy))
        used.add((0, sy))
    if not starts:
        return None
    # (a side-load onto the row puts the net on one lane: (A, A) is met only at the end's tile)
    need = rnd.choice([(A, 0), (0, A), (A, ls.ANY), (ls.ANY, A), (A, A)])
    goals = [ls.Fixed("c", (gx, y), E, need)]
    hosts = ls.Hosts(row, alias={((gx, y), E): tiles})
    job = ls.LaneJob(["a"], starts, None, goals, no_stub=rnd.random() < 0.3)
    return Case("", occ, job, hosts, (w, h))


#: (family, its maker, the seeds asked): a seed whose maker finds no room is no job
FAMILIES = (("ends", fam_ends, 30), ("prices", fam_prices, 18), ("taps", fam_taps, 36),
            ("options", fam_options, 24), ("straight", fam_straight, 14),
            ("links", fam_links, 16), ("standing", fam_standing, 16), ("way", fam_way, 10),
            ("soft", fam_soft, 16), ("alias", fam_alias, 24), ("hop", fam_hop, 30))
_CORPUS = []


def corpus():
    """[Case] the corpus: every family's seeds in turn, the same jobs on every run and in every
    process (``random.Random`` seeded with a string)."""
    if not _CORPUS:
        for fam, make, n in FAMILIES:
            for seed in range(n):
                case = make(random.Random(f"{fam}/{seed}"))
                if case is not None:
                    case.name = f"{fam}/{seed}"
                    _CORPUS.append(case)
    return _CORPUS


def same(a, b):
    """What differs between two results of one job, as a short word, or None."""
    if a.key() != b.key():
        for me in sorted(set(a.trees) | set(b.trees)):
            ta, tb = a.trees.get(me), b.trees.get(me)
            if ta is None or tb is None or ta.key() != tb.key():
                return f"the tree of net {me}"
        return "the trees"
    for what in ("order", "cost", "problems", "log"):
        if getattr(a, what) != getattr(b, what):
            return what
    return None


# -- the tests ----------------------------------------------------------------------------------------
class GateTest(unittest.TestCase):
    """``native_on`` takes the kernel ``KERNEL`` names; any other found is an error."""

    def test_the_kernel_is_named_exactly(self):
        self.assertRegex(ls.KERNEL, r"^\d+\.\d+\.\d+$")
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "native", "fkroute", "Cargo.toml"), encoding="utf-8") as fh:
            crate = next(l.split('"')[1] for l in fh if l.startswith("version"))
        self.assertEqual(ls.KERNEL, crate, "lanesearch.KERNEL is not the crate's version")

    def test_any_other_version_is_an_error(self):
        n = steiner._native
        if n is None or not hasattr(n, "lane_astar"):
            self.skipTest("no fkroute of this tree to dress as another")

        class Other:
            def __init__(self, v):
                self.__version__ = v

            def __getattr__(self, name):
                return getattr(n, name)
        major, minor, patch = (int(x) for x in ls.KERNEL.split("."))
        with mock.patch.dict(os.environ, {"FK_NATIVE": "1"}):
            for v in (f"{major}.{minor}.{patch - 1}", f"{major}.{minor}.{patch + 1}",
                      f"{major}.{minor + 1}.0", f"{major}.{minor}", "0", "?"):
                with mock.patch.object(steiner, "_native", Other(v)):
                    with self.assertRaisesRegex(ls.KernelMismatch, "tools/native_build.py"):
                        ls.native_on()
                # an fkroute too old for steiner to drive (site-packages' 0.2.0) is named too
                with mock.patch.object(steiner, "_native", None), \
                        mock.patch.object(steiner, "_found", Other(v)):
                    with self.assertRaisesRegex(ls.KernelMismatch, re.escape(f"fkroute {v} found")):
                        ls.native_on()
            with mock.patch.object(steiner, "_native", Other(ls.KERNEL)):
                self.assertTrue(ls.native_on())
            with mock.patch.object(steiner, "_native", None), \
                    mock.patch.object(steiner, "_found", None):
                self.assertFalse(ls.native_on())
        with mock.patch.dict(os.environ, {"FK_NATIVE": "0"}), \
                mock.patch.object(steiner, "_native", Other("0.0.1")):
            self.assertFalse(ls.native_on())

    def test_a_stale_kernel_routes_nothing(self):
        """With another version on the path a route stops on the error, in check mode too; it
        lays no tree of Python legs in silence."""
        n = steiner._native
        if n is None or not hasattr(n, "lane_astar"):
            self.skipTest("no fkroute")

        class Stale:
            __version__ = "0.0.1"

            def __getattr__(self, name):
                return getattr(n, name)
        case = corpus()[0]
        with mock.patch.object(steiner, "_native", Stale()), \
                mock.patch.object(ls, "_leg_native", side_effect=AssertionError("native leg")):
            for mode in ("check", "1"):
                with self.assertRaises(ls.KernelMismatch):
                    case.route(mode)
            case.route("0")


class CorpusTest(unittest.TestCase):
    def test_the_corpus_is_fixed(self):
        """The same jobs whoever asks: built twice, one description."""
        def word(c):
            j = c.job
            return (c.name, sorted(c.occ), j.nets, sorted(j.starts.items()),
                    sorted(j.sources.items()), [(type(g).__name__, g.name) for g in j.goals])
        first = [word(c) for c in corpus()]
        rebuilt = []
        for fam, make, n in FAMILIES:
            for seed in range(n):
                c = make(random.Random(f"{fam}/{seed}"))
                if c is not None:
                    c.name = f"{fam}/{seed}"
                    rebuilt.append(word(c))
        self.assertEqual(first, rebuilt)
        self.assertGreaterEqual(len(first), 120)
        for fam, _make, n in FAMILIES:
            self.assertGreaterEqual(sum(1 for w in first if w[0].startswith(fam + "/")),
                                    n // 2, fam)


class ParityTest(unittest.TestCase):
    """The kernel's legs against Python's over the corpus."""

    def setUp(self):
        if not ls.native_on():
            self.skipTest(why_python())

    def test_the_corpus(self):
        """Every job: FK_NATIVE=check finds no leg that differs, and the result is the one
        Python alone gives."""
        t0 = time.process_time()       # this process's seconds: a busy machine is not the corpus
        routed = 0
        for case in corpus():
            with self.subTest(job=case.name):
                a = case.route("check")
                b = case.route("0")
                self.assertIsNone(same(a, b), case.name)
                self.assertEqual(a.key(), b.key())
                for me, tree in a.trees.items():
                    self.assertEqual(tree.key(), b.trees[me].key(), (case.name, me))
                routed += not a.problems
        self.assertGreater(routed, len(corpus()) // 2)       # the corpus mostly routes
        self.assertLess(time.process_time() - t0, 30.0, "the corpus is to run inside 30 s")

    def test_a_difference_in_the_result_is_seen(self):
        """``same`` is not blind: with a kernel whose turns cost nothing (a planted ``_leg_py``
        in the kernel's place) some job's result is not the one Python gives."""
        leg = planted('(k["turn"] if nd != d else 0.0)', "0.0")
        seen = None
        with mock.patch.object(ls, "_leg_native", leg):
            for case in corpus()[:12]:
                seen = same(case.route("1"), case.route("0"))
                if seen:
                    break
        self.assertIsNotNone(seen)


class CoverageTest(unittest.TestCase):
    """What the corpus puts in front of the kernel."""

    def setUp(self):
        if not ls.native_on():
            self.skipTest(why_python())

    def test_the_kernel_runs_the_legs_and_every_move_is_on_some_path(self):
        real = ls._leg_native
        legs = {"asked": 0, "native": 0, "found": 0, "alias": 0}
        hows, fams = set(), {}

        def count(sp, starts, targets, limit):
            got = real(sp, starts, targets, limit)
            legs["asked"] += 1
            if got is not steiner._UNSUPPORTED:
                legs["native"] += 1
                if got is not None:
                    legs["found"] += 1
                    hows.update(how for _p, how in got[0])
                    hows.update({"exit"} if any(p[3] for p, _h in got[0]) else ())
                    fams[self.fam] = fams.get(self.fam, 0) + 1
                    end = got[0][-1][0]
                    legs["alias"] += got[1] >= 0 and (end[0], end[1]) in sp.alias.get(got[1], ())
            return got
        moves, kinds = set(), set()
        with mock.patch.object(ls, "_leg_native", count), \
                mock.patch.object(ls, "_leg_py", side_effect=AssertionError("a Python leg ran")):
            for case in corpus():
                self.fam = case.name.split("/")[0]
                res = case.route("1")
                for tree in res.trees.values():
                    moves.update(mv[0] for mv in tree.succ.values())
                    kinds.update(how[0] for _init, how in tree.roots.values())
                    kinds.update(("tap",) if tree.taps else ())
                    kinds.update(("link",) if tree.links else ())
                    kinds.update(("ride",) if tree.rides else ())
        self.assertEqual(legs["asked"], legs["native"])       # no leg fell back
        self.assertGreater(legs["found"], 300)
        # (kernel 0.5.10) a belt end met on its alias: the net's own belt behind it
        self.assertGreater(legs["alias"], 0)
        # the path's move codes: every one the kernel lays is on some path
        self.assertEqual({ls.STEP, ls.JUMP, ls.STUB, ls.ENTER, ls.RIDE, ls.LEAVE, ls.ATTACH,
                          ls.HOP} - hows, set())
        self.assertIn("exit", hows)
        for fam, _make, _n in FAMILIES:
            self.assertGreater(fams.get(fam, 0), 0, f"no leg found in family {fam}")
        self.assertEqual({"start", "drop", "stub", "tap", "link", "ride"} - kinds, set(), kinds)
        self.assertEqual({"side", "split"} - moves, set(), moves)


#: one-line changes planted in ``_leg_py``'s source: (what, the text, what it becomes, the
#: family whose jobs are asked first: where the move it touches is common). Changes that the
#: corpus cannot catch because they change nothing are not here (docs/notes-50-router50-side-
#: parity.md lists the ones tried): the order ``nd`` runs in (the heap orders by state, not by
#: push), an end met from behind (its front tile is closed to the leg), the stale-entry test
PLANTS = (
    ("a turn at no price", '(k["turn"] if nd != d else 0.0)', "0.0", "ends"),
    ("a tunnel a little dearer", 'cost = gs + k["ug"]', 'cost = gs + k["ug"] + 0.01', "ends"),
    ("a stub of three belts", 'cost = gs + 2 * k["belt"]', 'cost = gs + 3 * k["belt"]', "ends"),
    ("a ride at a belt's price", 'gs + k["ride"], hh)', 'gs + k["belt"], hh)', "ends"),
    ("a host entered at no price", '(0.0 if kind == 0 else k["ride"])', "0.0", "ends"),
    ("a leave without its belt", 'cost = gs + k["belt"]\n', "cost = gs\n", "ends"),
    ("a leave with passengers aboard", "if L not in (EMPTY, me) or R not in (EMPTY, me):",
     "if False:", "ends"),
    ("a tunnel straight out of an exit",
     "if ex or nd != d or came in (STUB, HOP) or (st in no_jump and came != UGSIDE):",
     "if nd != d or came in (STUB, HOP) or (st in no_jump and came != UGSIDE):", "ends"),
    ("an exit that turns",
     "fixed_heading = straight or ex or came in (STUB, UGSIDE, HOP) or st in no_turn",
     "fixed_heading = straight or came in (STUB, UGSIDE, HOP) or st in no_turn", "ends"),
    ("an exit meets an end any way", "(not ex or d == goal.edir)", "True", "ends"),
    ("a stub with no room behind", "if blocked(b) or b in fixed_tiles:",
     "if b in fixed_tiles:", "ends"),
    ("half the heuristic", "return float(best) * hscale if best < INF else 0.0",
     "return float(best) * hscale * 0.5 if best < INF else 0.0", "ends"),
    ("a tunnel under nothing", "if (seen_block or ug_open or came == UGSIDE) and",
     "if True and", "prices"),
    ("a stub's soft price halved", "cost += soft.get(b, 0.0)", "cost += 0.0", "prices"),
    ("a stub's two soft prices summed first",
     "cost += soft.get(n, 0.0)   # them: (n + b) first is another float\n"
     "                        cost += soft.get(b, 0.0)",
     "cost += soft.get(n, 0.0) + soft.get(b, 0.0)", "soft"),
    ("a tap's price not weighed", "if hit and price > 0.0:", "if hit and price > 1.0:",
     "options"),
    ("an end's alias not met",
     "if not hit and came in (ENTER, RIDE) and (x, y) in sp.alias.get(i, ()):", "if False:",
     "alias"),
    # 5.0.30 (kernel 0.5.14): the long hand's hop
    ("a hop over nothing", "if not (hop_open or blocked(g1) or blocked(g3)):", "if False:",
     "hop"),
    ("a hop a little dearer", "cost = gs + hop\n", "cost = gs + hop + 0.01\n", "hop"),
)


def planted(old, new):
    """``_leg_py`` with one piece of its source changed, compiled in lanesearch's own names."""
    src = inspect.getsource(ls._leg_py)
    if src.count(old) != 1:
        raise LookupError(f"{old!r} is in _leg_py {src.count(old)} times: the plant needs one")
    names = dict(vars(ls))
    exec(compile(src.replace(old, new), "<planted _leg_py>", "exec"), names)
    return names["_leg_py"]


class PlantedTest(unittest.TestCase):
    """The harness fails on a one-line change in ``_leg_py``."""

    def setUp(self):
        if not ls.native_on():
            self.skipTest(why_python())

    def caught(self, leg, first=""):
        """The first job of the corpus whose check run raises with ``leg`` as the Python leg;
        the jobs of family ``first`` are asked before the rest."""
        jobs = sorted(corpus(), key=lambda c: not c.name.startswith(first + "/"))
        with mock.patch.object(ls, "_leg_py", leg):
            for case in jobs:
                try:
                    case.route("check")
                except AssertionError:
                    return case.name
        return None

    def test_the_source_unchanged_passes(self):
        """The plant's own machinery changes nothing: ``_leg_py`` recompiled as it is."""
        src = inspect.getsource(ls._leg_py)
        names = dict(vars(ls))
        exec(compile(src, "<_leg_py again>", "exec"), names)
        with mock.patch.object(ls, "_leg_py", names["_leg_py"]):
            for case in corpus()[::7]:
                case.route("check")

    def test_every_plant_is_caught(self):
        for what, old, new, fam in PLANTS:
            with self.subTest(plant=what):
                self.assertIsNotNone(self.caught(planted(old, new), fam), what)


def _list():
    print(f"lanesearch.KERNEL {ls.KERNEL}; fkroute found: {kernel() or 'none'}; "
          f"legs run in {'fkroute' if ls.native_on() else 'python'}")
    for c in corpus():
        j = c.job
        res = c.route("0")
        print(f"  {c.name:<12} nets {len(j.nets)}  starts {sum(map(len, j.starts.values()))}"
              f"  sources {sum(map(len, j.sources.values()))}  goals {len(j.goals)}"
              f"  hosts {len(c.hosts):>2}  {'routed' if not res.problems else 'short '}"
              f"  cost {res.cost}")
    print(f"{len(corpus())} jobs")


if __name__ == "__main__":
    if "--list" in sys.argv:
        _list()
    else:
        unittest.main()
