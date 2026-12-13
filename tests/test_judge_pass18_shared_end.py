"""A port that drives two nets is one end of them, not a place they meet (N1, J7; router pass 18).

The lane-pair oddity of the filtered-pick design: a design's port ``in iron-ore | copper-ore``
named as the driver of net ``fe`` (into an iron furnace) and of net ``cu`` (into a chest). The two
nets meet at the port, so they are one joined net, named ``cu``; every port named twice was read
as the place two parts meet, so the joined net had no driver: the router laid nothing ("no driver
end of the net could be placed") and the judge said ``net cu: short: f1.feed asked 0.312 can
carry 0`` (the furnace's row is the joined net's, under its name, J7). A port is where parts meet
only where it is a driver in one and a consumer in another, or seen from both sides of its
module (``flat.meeting_ports``).
"""
import unittest

from tests._judgekit import design, judge, route


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


SRC = '''
import Furnace from "machines.fk"
box (0, -6) (20, 10)
port ore: in iron-ore | copper-ore @(0, 5, w) rate=2/s
f1 = Furnace<recipe=iron-plate, fuel=coal> @(10, 1)
k = Dst<item=copper-ore> @(14, 6)
net fe: ore -> f1.feed
net cu: ore -> k.fill rate=1/s
'''


class SharedEnd(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SRC)
        cls.r = route(cls.d)
        cls.j = judge(cls.d, cls.r.layout, routed=cls.r)

    def test_J7_the_port_is_the_joined_nets_one_driver(self):
        from fk.judge import flat as fl
        ms = [self.d.nets["fe"], self.d.nets["cu"]]
        self.assertEqual(fl.meeting_ports(self.d, ms), set())

    def test_N1_the_pair_is_laid_and_both_consumers_are_met(self):
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        rows = {r.port: r for r in self.j.rows}
        self.assertGreaterEqual(rows["f1.feed"].got, 0.3125 * 0.99)
        self.assertGreaterEqual(rows["k.fill"].got, 0.99)


if __name__ == "__main__":
    unittest.main()
