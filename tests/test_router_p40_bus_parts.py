"""The bus designs at every round (router pass 40; corpus ``bus-4-hand`` and ``bus-4-routed``).

- A part cut from a joined net is sized by its own nets (A3, A5): bus-4-hand's 12/s tap leg was
  sized by the joined net's 45/s ("width 6 (3 belts) ... each belt needs one of each") and
  refused at round 3.
- A joined net crossing the edge of a module with a stated area is placed as its parts each side,
  the inside one held to the module's area (I1, M13): bus-4-routed's own balancer stood one
  column outside the Bus4 box (x 5..10 for a box at x 6..11).
- Pass 44 (card 0026): round 4 names red; the bus is complete in red there.
- Pass 43 (the owner, card 0022): the second search at the lowest tier's width is taken out.
  With yellow the only tier and width allowed (round 3) the bus routes complete; at round 4 the
  width is taken from the fastest tier allowed (45/s fits one express belt) and a one-belt net
  cannot take the four standing input belts: short, recorded as found.
No game.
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


class PartSize(unittest.TestCase):

    def test_A3_A5_the_tap_legs_are_sized_by_their_own_asks(self):
        from fk.router import ends, standing as st
        d = api.elaborate(os.path.join(ROOT, "bus-4-hand", "design.fk"))
        t = api.asks(d)
        sizes = {}
        orig = ends._split

        def spy(*a, **kw):
            got = orig(*a, **kw)
            for name, g in got:
                sizes[tuple(g.parts)] = g.total
            return got
        ends._split = spy
        try:
            api.route(d, api.standing_layout(d, None), t, options=ROUNDS[2])
        finally:
            ends._split = orig
        legs = {p: v for p, v in sizes.items() if len(p) == 1 and p[0] in ("c0", "c1", "c2", "c3")}
        self.assertEqual(legs, {("c0",): 12.0, ("c1",): 11.0, ("c2",): 10.0, ("c3",): 12.0})
        self.assertEqual(st.sizes(t, [d.nets["c1"]], ())[0], 11.0)

    def test_A5_bus_4_hand_is_complete_at_round_3(self):
        _d, _t, _r, j = routed("bus-4-hand", 3)
        self.assertTrue(j.verdict.complete, j.lines)


class ModuleArea(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t, cls.r, cls.j = routed("bus-4-routed", 3)

    def test_I1_M13_the_bus_net_is_placed_inside_the_bus_box(self):
        lay = self.r.layout
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        inside = [e for k, e in lay.entities.items() if k.startswith("~c0/p4.")]
        self.assertTrue(inside)
        self.assertTrue(all(6 <= lay.xy(e)[0] <= 11 and 0 <= lay.xy(e)[1] <= 21 for e in inside),
                        sorted(lay.xy(e) for e in inside if not 6 <= lay.xy(e)[0] <= 11))
        self.assertTrue(any(e.name == "splitter" for e in inside))

    def test_I1_the_legs_stand_outside_it_and_meet_it_at_the_ports(self):
        lay = self.r.layout
        legs = [e for k, e in lay.entities.items()
                if k.startswith("~c0/") and not k.startswith("~c0/p4.")]
        self.assertTrue(all(lay.xy(e)[0] < 6 or lay.xy(e)[0] > 11 for e in legs))
        self.assertEqual({lay.xy(e) for e in legs if lay.xy(e)[0] in (5, 12)},
                         {(5, 0), (5, 3), (12, 0), (12, 3)})


class YellowWidth(unittest.TestCase):

    def test_P2_bus_4_routed_with_yellow_and_width_is_complete_in_yellow(self):
        _d, _t, r, j = routed("bus-4-routed", 3)
        self.assertTrue(j.verdict.complete, j.lines)
        names = {e.name for k, e in r.layout.entities.items() if k.startswith("~c0/")}
        self.assertTrue(names)
        self.assertFalse({n for n in names if n.startswith(("fast-", "express-"))}, names)

    def test_P2_round_4_names_red_and_is_complete_in_red(self):
        # pass 44 (card 0026): round 4 names red; 45/s is two red belts, which the four
        # standing input belts can start (with express allowed it was one belt, and short)
        _d, _t, r, j = routed("bus-4-routed", 4)
        self.assertTrue(j.verdict.complete, j.lines)
        names = {e.name for k, e in r.layout.entities.items() if k.startswith("~c0/")}
        self.assertTrue(names)
        self.assertTrue(all(n.startswith("fast-") for n in names if "belt" in n or
                            "splitter" in n), names)


if __name__ == "__main__":
    unittest.main()
