"""SPEC Q10, Q11: every cover has a check that judges a layout as it stands and lays nothing
(``power.check``, ``robots.check``, ``beacons.check``); ``power.poles`` serves a subset
(``targets=``) and names the parts of a split network (``split``)."""
import unittest

from fkcore import beacons, fkp, power, robots
from fkcore.catalog import Catalog

CAT = Catalog.load()
HEAD = "fkp 2 factory t\nbox 0,0 199,11\ninst m Literal origin 0,0 rot 0 sig -\n"
CHESTS = HEAD + "e m/c0 passive-provider-chest 2,2\ne m/c1 passive-provider-chest 190,2\n"
MAKERS = (HEAD + "e m/a assembling-machine-1 3,3 recipe=iron-gear-wheel\n"
          "e m/b assembling-machine-1 190,3 recipe=iron-gear-wheel\n")


class PolesTest(unittest.TestCase):
    def test_targets_powers_only_those(self):
        lay = fkp.loads(MAKERS)
        got = power.poles(lay, CAT, targets=["m/a"])
        out = lay.with_(got)
        unpowered = [k for k, _w in power.check(out, CAT).unpowered]
        self.assertEqual(unpowered, ["m/b"])
        with self.assertRaises(ValueError):
            power.poles(lay, CAT, targets=["m/nope"])

    def test_a_split_network_names_its_parts(self):
        lay = fkp.loads(MAKERS)
        self.assertEqual(power.poles(lay, CAT).split, [])
        wall = {(x, y) for x in range(20, 180) for y in range(12)}
        got = power.poles(lay, CAT, keep_out=wall)
        self.assertEqual(len(got.split), got.networks)
        self.assertEqual(sorted(k for p in got.split for k in p), sorted(e.key for e in got.new))


class RobotsCheckTest(unittest.TestCase):
    def test_it_judges_what_stands_and_lays_nothing(self):
        lay = fkp.loads(CHESTS)
        got = robots.check(lay, CAT, mode="logistic")
        self.assertEqual(got.new, [])
        self.assertEqual([k for k, _w in got.uncovered], ["m/c0", "m/c1"])
        self.assertIn("no roboport's logistic area reaches it", got.uncovered[0][1])
        three = fkp.loads(CHESTS + "e m/p roboport 20,6\ne m/q roboport 180,6\n"
                                   "e m/z roboport 100,6\n")
        got = robots.check(three, CAT, mode="logistic")
        self.assertEqual((got.uncovered, got.split, got.idle),
                         ([], [["m/p"], ["m/q"], ["m/z"]], ["m/z"]))
        laid = lay.with_(robots.ports(lay, CAT, mode="logistic"))
        got = robots.check(laid, CAT, mode="logistic")
        self.assertEqual((got.uncovered, got.split, got.idle), ([], [], []))


class BeaconsCheckTest(unittest.TestCase):
    def test_it_judges_what_stands_and_lays_nothing(self):
        lay = fkp.loads(MAKERS)
        want = {"m/a": (2, ["speed-module", "speed-module"])}
        got = beacons.check(lay, CAT, wants=want)
        self.assertEqual((got.new, got.missed), ([], [("m/a", "0 of 2 beacons reach it")]))
        laid = lay.with_(beacons.cover(lay, CAT, wants=want))
        got = beacons.check(laid, CAT, wants=want)
        self.assertEqual((got.missed, got.have), ([], {"m/a": 2}))


if __name__ == "__main__":
    unittest.main()
