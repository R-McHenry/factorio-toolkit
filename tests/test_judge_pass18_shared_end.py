"""A port that two nets name in one role is one end of them, not a place they meet (N1, J7;
router pass 18).

The oddity of the filtered-pick design: a design's port named as the driver of net ``fe`` (into
an iron furnace) and of net ``cu`` (into a chest). The two nets meet at the port, so they are one
joined net; every port named twice was read as the place two parts meet, so the joined net had
no driver: the router placed nothing ("no driver end of the net could be placed") and the judge said
``net cu: short: f1.feed asked 0.312 can carry 0`` (the furnace's row is the joined net's, under
its name, J7). A port is where parts meet only where it is a driver in one and a consumer in
another, or seen from both sides of its module (``flat.meeting_ports``); named by two parts in one
role from one side it is one end of the joined net, its figures summed (``flat.flatten``).

That design was written ``in iron-ore | copper-ore``; the two lanes are now two ports and two
nets (``fe_ore, cu_ore``), each met on its own. The shared end itself stays: one port of one item
named by two nets as their driver.
"""
import unittest

from tests._judgekit import asks, design, judge, route


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


#: one port of one item named by two nets as their driver: one joined net, one end
SHARED = '''
import Furnace from "machines.fk"
box (0, -6) (20, 10)
port ore: in iron-ore @(0, 5, w) rate=2/s
f1 = Furnace<recipe=iron-plate, fuel=coal> @(10, 1)
k = Dst<item=iron-ore> @(14, 6)
net fe: ore -> f1.feed
net ko: ore -> k.fill rate=1/s
'''

#: the old ``in iron-ore | copper-ore`` port: two ports, two nets
PAIR = '''
import Furnace from "machines.fk"
box (0, -6) (20, 10)
port fe_ore, cu_ore: in iron-ore | copper-ore @(0, 5, w)
f1 = Furnace<recipe=iron-plate, fuel=coal> @(10, 1)
k = Dst<item=copper-ore> @(14, 6)
net fe: fe_ore -> f1.feed
net cu: cu_ore -> k.fill rate=1/s
'''


class SharedEnd(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SHARED)

    def test_J7_the_port_is_the_joined_nets_one_driver(self):
        from fk.judge import flat as fl
        ms = [self.d.nets["fe"], self.d.nets["ko"]]
        self.assertEqual(fl.meeting_ports(self.d, ms), set())

    def test_N1_J7_the_shared_end_is_one_connection_its_figures_summed(self):
        from fk.judge import flat as fl
        t = asks(self.d)
        flat = fl.flatten(self.d, self.d.layout, t)
        fn = flat.net("fe")
        self.assertIs(fn, flat.net("ko"))
        ends = [c for c in fn.connections if c.port == ".ore"]
        self.assertEqual(len(ends), 1)
        figs = [r.figure for r in t.rows if r.port == ".ore"]
        self.assertAlmostEqual(ends[0].figure, sum(figs))


class TwoLanes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(PAIR)
        cls.r = route(cls.d)
        cls.j = judge(cls.d, cls.r.layout, routed=cls.r)

    def test_N1_the_two_lanes_are_two_nets(self):
        self.assertNotEqual(self.d.nets["fe"].joined or "fe", self.d.nets["cu"].joined or "cu")

    def test_N1_the_pair_is_placed_and_both_consumers_are_met(self):
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        rows = {r.port: r for r in self.j.rows}
        self.assertGreaterEqual(rows["f1.feed"].got, 0.3125 * 0.99)
        self.assertGreaterEqual(rows["k.fill"].got, 0.99)


if __name__ == "__main__":
    unittest.main()
