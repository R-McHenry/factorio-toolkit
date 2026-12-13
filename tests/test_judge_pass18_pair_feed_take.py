"""The judge on a belt whose two lanes are two nets flowing the same way (N3, N13, F1, J1; router
pass 18): the PU cell's east belt carries red circuits in on its left lane (net ``rc``) and units
out on its right (net ``out``), its edge ``r_in, p_in: in advanced-circuit | processing-unit``.
Two nets, each judged alone: every driver of a net reaches every consumer of that net (N3), and a
net's lane at a port owes nothing of the other net."""
import unittest

from fk.judge import flat as flatmod

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class TwoNets(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.flat = flatmod.flatten(cls.d, cls.d.layout, cls.t)

    def test_N3_the_red_circuits_and_the_units_are_two_nets_of_one_item_each(self):
        """N3, N7: the two lanes of the pair are two nets; neither is sushi, each carries one item,
        and no connection of one is a connection of the other."""
        rc, out = self.flat.net("rc"), self.flat.net("out")
        self.assertIsNotNone(rc)
        self.assertIsNotNone(out)
        self.assertNotEqual(rc.net, out.net)
        self.assertFalse(rc.sushi or out.sushi)
        self.assertEqual({i for c in rc.connections for i in c.items}, {"advanced-circuit"})
        self.assertEqual({i for c in out.connections for i in c.items}, {"processing-unit"})
        self.assertFalse({c.port for c in rc.connections} & {c.port for c in out.connections})

    def test_F1_each_lane_port_stands_on_its_own_lane(self):
        """F1: a pair port is two ports, the red circuits' on the left lane (the last cell's
        ``r_out``, the red net's far end) and the units' on the right (the head cell's ``p_in``,
        the units net's open head)."""
        lanes = {c.port: c.lane for n in (self.flat.net("rc"), self.flat.net("out"))
                 for c in n.connections if c.port in ("pu/1.r_out", "pu/0.p_in")}
        self.assertEqual(lanes, {"pu/1.r_out": "L", "pu/0.p_in": "R"})


class OnTheRoute(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.r, cls.j = K.at_round(cls.d, cls.t, 1)

    def test_J1_N3_every_driver_reaches_every_consumer_of_its_own_net(self):
        """N3: no "not connected": the unit makers owe nothing to the red circuit feeds upstream
        of them, which are another net's consumers."""
        texts = [f.text() for f in self.j.findings if f.code in ("partly-connected", "no-route")]
        self.assertEqual(texts, [])

    def test_F1_J1_the_heads_empty_right_lane_is_no_leak(self):
        """F1, J1: at the first cell's pair port the right lane is the units net's open head: the
        red circuits on the left lane are no leak into it, and the units net is met. The one
        leak is at the tail (pass 37): the red circuits left over ride the units' belt to
        ``chips``, rc's leak by net, until the router lays a lane stop there."""
        leaks = [f for f in self.j.findings if f.code == "leak"]
        self.assertTrue(all(f.where == "rc" and "~out/" in f.msg for f in leaks),
                        [f.text() for f in leaks])
        self.assertFalse([f for f in leaks if "pu/0/" in f.msg])
        net = self.j.of("out")
        self.assertTrue(net.met, self.j.lines)


if __name__ == "__main__":
    unittest.main()
