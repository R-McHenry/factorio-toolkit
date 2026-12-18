"""`balance lane` nets use the lane-mixing balancers (N3), and parts 5 to 8 hold for a net
whatever carries it (N4).
"""
import unittest

from fk.layout.invariants import invariants
from fk.router import Effort, Options
from fk.router.options import Scoped
from fk.router.result import FAILED
from tests._judgekit import asks, cat, codes, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


FAST = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                    tier="fast-transport-belt")))
PLAIN = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True)))


def wide(n, rate, reach="", gap=20):
    rows = [f"p{k} = Src<item=iron-plate> @(8, {8 + 2 * k})" for k in range(n)]
    rows += [f"c{k} = Dst<item=iron-plate> @({8 + gap}, {8 + 2 * k})" for k in range(n)]
    drv = ", ".join(f"p{k}.take rate={rate}/s" for k in range(n))
    con = ", ".join(f"c{k}.fill rate={rate}/s" for k in range(n))
    word = f" {reach}" if reach else ""
    return "\n".join(rows) + f"\nnet plates{word}: {drv} -> {con}\n"


def go(src, options=FAST):
    d = design(src)
    t = asks(d)
    r = route(d, standing(d), t, options=options)
    return d, t, r, judge(d, r.layout, t)


def record(r, net):
    return {x.net: x for x in r.routes}[net]


def splitter_count(layout, net):
    return sum(1 for e in layout.route_of(net) if e.name.endswith("splitter"))


def _stands_whole(layout, fname, net="plates"):
    """Does the balancer of ``fk/facts/data/balancers/<fname>`` stand whole in ``net``'s route,
    at one offset and quarter turn, each row's piece kind (any tier) and direction?"""
    import os
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fk",
                        "facts", "data", "balancers", fname)
    head = {"N": 0, "E": 1, "S": 2, "W": 3}
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line or line.startswith("positions"):
                continue
            w = line.split()
            rows.append((w[0], float(w[1]), float(w[2]), head[w[3]]))
    c = cat()
    route = list(layout.route_of(net))
    pieces = {(frozenset(layout.cells(c, e)), layout.dir(e)): e for e in route}
    for r in range(4):
        tpl = []
        for name, x, y, h in rows:
            for _ in range(r):
                x, y = -y, x
            hh = (h + r) % 4
            tpl.append((name, frozenset(c.tiles(name, x, y, hh * 4)), hh * 4))
        first = next(t for t in tpl if t[0] == "splitter")
        for s in route:
            if not s.name.endswith("splitter") or layout.dir(s) != first[2]:
                continue
            cells = sorted(layout.cells(c, s))
            dx = cells[0][0] - min(first[1])[0]
            dy = cells[0][1] - min(first[1])[1]
            if all((e := pieces.get((frozenset((x + dx, y + dy) for x, y in tc), dr)))
                   is not None and e.name.endswith(name) for name, tc, dr in tpl):
                return True
    return False


def malformed(layout):
    return [f.msg for f in invariants(layout, cat())]


class BalanceLane(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mix = go(wide(16, 2, "balance lane"))
        cls.plain = go(wide(16, 2))

    def test_N3_a_balance_lane_net_is_placed_with_the_lane_mixing_balancer(self):
        _d, _t, r, _j = self.mix
        rec = record(r, "plates")
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        from fk.router.search import widebal
        mixed = sum(1 for row in widebal.template(2, False, True) if row[0] == "splitter")
        plain = sum(1 for row in widebal.template(2, False, False) if row[0] == "splitter")
        self.assertGreater(mixed, plain)
        # the plain balancer's splitters all appear in the mix variant too: the route holds
        # at least the mix template's splitters more than the plain route does
        # (pass 43: the two routes may stand at different places, their dealing belts split
        # differently: the mix route holds at least the mix template's splitters)
        self.assertGreaterEqual(splitter_count(r.layout, "plates"), mixed)

    def test_N3_the_default_word_uses_the_plain_balancer(self):
        r = self.plain[2]
        rec = record(r, "plates")
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        from fk.router.search import widebal
        plain = sum(1 for row in widebal.template(2, False, False) if row[0] == "splitter")
        self.assertGreaterEqual(splitter_count(r.layout, "plates"), plain)
        # the lane-mixing balancer (b2-mix) stands whole in the mix route and nowhere in the
        # plain one (pass 61: was "fewer splitters than the mix route", which a dealing belt's
        # splitter beside the plain balancer can break, as tests/test_router_p26_balance_lane
        # notes since pass 43)
        self.assertTrue(_stands_whole(self.mix[2].layout, "b2-mix.txt"))
        self.assertFalse(_stands_whole(r.layout, "b2-mix.txt"))
        self.assertTrue(_stands_whole(r.layout, "b2.txt"))

    def test_N3_a_balance_lane_net_is_judged_complete(self):
        _d, _t, r, j = self.mix
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])
        self.assertFalse(codes(j, "partly-connected"))


def _fluid():
    from tests import test_router_fluid_player as fp
    return fp


PLAIN_NET = '''
a = Src<item=iron-plate> @(8, 8)
b = Dst<item=iron-plate> @(20, 8)
net one: a.take rate=5/s -> b.fill rate=5/s
'''


class WhateverCarriesIt(unittest.TestCase):
    """N4: the same outward promises for a net whatever engine placed it."""

    def check(self, r, d, t, net, j):
        rec = record(r, net)
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        pieces = list(r.layout.route_of(net))
        self.assertTrue(pieces, net)
        for e in pieces:
            self.assertTrue(e.key.startswith("~"), e.key)
            self.assertIn(net, e.owner[1:].replace("+", "|").split("|"), e.key)
        self.assertEqual(malformed(r.layout), [])
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_N4_a_one_belt_net(self):
        d, t, r, j = go(PLAIN_NET, PLAIN)
        self.check(r, d, t, "one", j)

    def test_N4_a_wide_balanced_net(self):
        d, t, r, j = go(wide(16, 2))
        self.check(r, d, t, "plates", j)

    def test_N4_a_wide_balance_lane_net(self):
        d, t, r, j = go(wide(16, 2, "balance lane"))
        self.check(r, d, t, "plates", j)

    def test_N4_a_wide_any_net(self):
        d, t, r, j = go(wide(16, 2, "any"))
        self.check(r, d, t, "plates", j)

    def test_N4_a_fluid_net(self):
        fp = _fluid()
        from fk import force
        force.force("all")
        try:
            d, r, j = fp.compile(fp.TOP, "pipe 4,1\npipe 3,1\n")
        finally:
            force.force("none")
        t = asks(d)
        self.check(r, d, t, "lube", j)


if __name__ == "__main__":
    unittest.main()
