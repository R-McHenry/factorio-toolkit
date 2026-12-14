"""A wide net's balancer size, smallest that meets the asks (N2, N3; router pass 43, card 0019).

- The sizes are tried from the smallest that holds the net's belts; the first size whose laying
  the judge finds meeting every ask is kept, else the next size is laid. hourglass-16to16 round 3
  (22.4/s, two yellow belts) laid the 4-belt balancer, 231 belts, because the old order preferred
  a size at which each producer group fits one lane; now the 2-belt one.
- hourglass-32to32 round 4: the 2-belt laying is short, so the 4-belt one is laid and kept, and
  the route row says why.
- A wide gathering belt's drivers fill its two lanes evenly: a lane is full past half the group's
  flow (the owner: "V and W sideloads are one chest early, leaving a group of 3 and 5").
No game.
"""
import os
import unittest
from types import SimpleNamespace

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


class SizeOrder(unittest.TestCase):

    def test_N2_hourglass_16to16_round_3_lays_the_2_belt_balancer(self):
        _d, _t, r, j = routed("hourglass-16to16", 3)
        self.assertTrue(j.verdict.complete, j.lines)
        lay = r.layout
        # the 2-belt balancer is one splitter; each consumer pair's dealing adds at most one
        self.assertLessEqual(sum(1 for e in lay.entities.values() if e.name == "splitter"), 3)
        self.assertLess(sum(1 for e in lay.entities.values() if e.name.endswith("transport-belt")),
                        150)

    def test_N2_hourglass_32to32_round_4_keeps_the_4_belt_one_and_says_why(self):
        _d, _t, r, j = routed("hourglass-32to32", 4)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertIn("balancer of 4 belts: the judge finds the laying with 2 short",
                      r.of("plates").reason)


class EvenLanes(unittest.TestCase):

    def test_N2_a_wide_group_fills_its_lanes_evenly(self):
        from fk.router.search import lanesearch as ls
        rates = {f"p{k}": 1.4 for k in range(8)}
        job = SimpleNamespace(rates=rates, cap=7.5, spread=False, thru=None, puts={})
        tree = SimpleNamespace(loads=[5.6, 0.0])
        # four on lane 0 (5.6 of the group's 11.2): the fifth goes to lane 1, though lane 0
        # has room for it (7.0 of 7.5)
        self.assertEqual(ls._full_lanes(tree, job, ("source", "p4")), 1)
        tree = SimpleNamespace(loads=[4.2, 0.0])
        self.assertEqual(ls._full_lanes(tree, job, ("source", "p3")), 0)

    def test_N2_hourglass_16to16_puts_four_producers_on_each_lane(self):
        _d, _t, r, _j = routed("hourglass-16to16", 3)
        lay = r.layout
        at = {lay.xy(e): e for k, e in lay.entities.items() if k.startswith("~plates/")}
        # the upper group's jog sits between p3 (row 14) and p4 (row 16): the belt from p4-p7
        # turns off at row 15, not at row 17 (3 and 5)
        self.assertIn((10, 15), at)
        self.assertEqual(lay.dir(at[(10, 15)]) // 4, 1, "the jog turns east at row 15")
        self.assertNotEqual(lay.dir(at[(10, 17)]) // 4, 1)


if __name__ == "__main__":
    unittest.main()
