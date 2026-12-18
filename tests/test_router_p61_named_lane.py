"""Pass 61: a faster tier named loses no net the lesser round places (P2, N2, N3).

- hourglass-16to16 at round 4 (fast named): sixteen chests of 1.4/s gathered onto one fast belt.
  The search counted its lanes at the lowest tier's 7.5/s, so once both lanes passed that, the
  rest of the drivers went on any lane: eleven on one, 15.4/s of a fast lane's 15 (c15 short).
  The lanes are now counted at the named tier's lane (``route._lane_cap``, ``NetSpec.lane_cap``),
  and the drivers fill the two lanes evenly (N2).
- bus-4-routed at round 5 (express named): the bus's joined `balance belt` net, 45/s on four
  belts in and four out, fits one express belt by N2, and on one belt there is no balancer and
  the search places a balance net no splitter: it reached one output and had "nowhere to start
  from". A balance net with more than one belt end on each side is now two belts at least (N3).

Offline; the corpus designs as written. No game.
"""
import os
import unittest

from fk import api
from fk.corpus import entry as E
from fk.corpus.rounds import ROUNDS

ROOT = E.root()


def setUpModule():
    api.force(research="none")


def tearDownModule():
    from fk import force
    force.clear()


def routed(name, n):
    d = api.elaborate(os.path.join(ROOT, name, "design.fk"))
    t = api.asks(d)
    r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[n - 1])
    j = api.judge(d, r.layout, t, routed=r, options=ROUNDS[n - 1])
    return d, t, r, j


class FastBeltLanes(unittest.TestCase):
    """N2 P2: the drivers gathered onto one belt of the named tier fill its two lanes evenly."""

    def test_N2_P2_hourglass_16to16_complete_at_rounds_3_4_5(self):
        for n in (3, 4, 5):
            _d, _t, r, j = routed("hourglass-16to16", n)
            self.assertTrue(j.verdict.complete, (n, j.verdict.line(),
                                                 [f.text() for f in j.findings][:3]))
            if n == 4:
                names = {e.name for e in r.layout.route_of("plates")}
                self.assertIn("fast-transport-belt", names)


class ExpressBus(unittest.TestCase):
    """N3 P2: a balance net with belt ends apart on both sides is joined by a balancer."""

    def test_N3_P2_bus_4_routed_complete_at_rounds_3_4_5(self):
        for n in (3, 4, 5):
            _d, _t, r, j = routed("bus-4-routed", n)
            self.assertTrue(j.verdict.complete, (n, j.verdict.line()))
            if n == 5:
                placed = [e.name for k, e in r.layout.entities.items() if k.startswith("~c0/p4")]
                self.assertTrue(placed)
                self.assertTrue(any(x == "express-splitter" for x in placed))
                self.assertTrue(all(x.startswith("express-") for x in placed
                                    if x.endswith(("belt", "splitter"))))


class LaneCapOf(unittest.TestCase):
    """P2: the search's lane is the named tier's where the route's context names one."""

    def test_P2_lane_cap_named_else_lowest(self):
        from fk.router.search import route as R
        from fk.router.search.routesettings import RouteCtx
        from tests._judgekit import cat
        ctx = RouteCtx()
        ctx.lane_caps = {"n": 15.0}
        self.assertEqual(R._lane_cap(cat(), "n", ctx), 15.0)
        self.assertEqual(R._lane_cap(cat(), "m", ctx), 7.5)
        self.assertEqual(R._lane_cap(cat()), 7.5)


if __name__ == "__main__":
    unittest.main()
