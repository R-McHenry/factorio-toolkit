"""Router 5.0, the finish, W9: every kind of lane job grows from what stands of it
(``route._grow_net``: the net's own lane job over ``lanesearch.Standing``), and a seed (``fk
seed``) is a standing route with nothing taken up (``must_keep``). A lane pair's growth and its
held case are ``tests.test_lanes_pairs.PatchPairTest``; a plain net's are
``tests.test_lane_growth`` and the planted hole of ``tests.test_net_contract``. Here: a wide net,
a pin, and a seed for a pair and for a wide net."""
import re
import unittest

from fkcore import connect, expand, fkp, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from tests.test_lanejob import PIN, WIDE
from tests.test_lanes_pairs import PAIR, SMELT, committed

CAT = Catalog.load()


def routed(text, **kw):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, route.route_layout(flat, lay, CAT, **kw)


class Base(unittest.TestCase):
    def sound(self, flat, r):
        self.assertEqual(r.failed, {})
        self.assertEqual(fkp.invariants(r.layout, CAT, nets=flat.nets), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {n: "connected" for n in flat.nets})
        self.assertEqual(rep.checks, [])

    def stands(self, r, old):
        """Every carrier of ``old`` is in the layout as it was."""
        now = {(e.name, e.x, e.y, e.dir) for e in r.layout.entities.values()}
        self.assertEqual([e.key for e in old if (e.name, e.x, e.y, e.dir) not in now], [])


class WideGrowthTest(Base):
    @classmethod
    def setUpClass(cls):
        _flat, r = routed(WIDE)
        cls.old = committed(r)

    def test_a_new_driver_joins_the_wide_belt(self):
        flat, r = routed(WIDE.replace("dst = ", "s4  = Chest<requester, item=iron-plate, rate=5/s> "
                                                "@(0, 18)\ndst = ")
                         .replace("s1, s2, s3 ->", "s1, s2, s3, s4 ->"), patch=self.old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        self.assertRegex(r.patched["a"], r"^4 -> 1, s4\.out: \d+ belts, 2 inserters, .*; "
                                         r"(\d+) of \1 carriers kept$")
        self.stands(r, self.old["a"])

    def test_a_new_consumer_is_fed_from_the_wide_belt(self):
        flat, r = routed(WIDE.replace("net a", "dst2 = Chest<provider> @(16, 14)\nnet a")
                         .replace("-> dst", "-> dst, dst2"), patch=self.old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        m = re.match(r"^3 -> 2, dst2\.in1: .*; (\d+) of (\d+) carriers kept", r.patched["a"])
        self.assertTrue(m, r.patched["a"])
        kept, of = int(m.group(1)), int(m.group(2))
        self.assertGreaterEqual(kept, of - 1)        # at most the one belt a splitter or turn takes


class PinGrowthTest(Base):
    def test_a_new_consumer_of_a_pinned_net(self):
        _flat, r0 = routed(PIN)
        old = committed(r0)
        text = PIN.replace("box   = Chest<provider> @(2, 30)",
                           "box   = Chest<provider> @(2, 30)\n"
                           "        gears2 = AsmRow<n=2, recipe=iron-gear-wheel> @(20, 20)") \
            .replace("smelt -> gears", "smelt -> gears, gears2")
        flat, r = routed(text, patch=old)
        self.sound(flat, r)
        self.assertEqual((r.routed, r.again), ([], {}))
        self.assertRegex(r.patched["plates"], r"^1 -> 2, gears2\.in1: .*; \d+ of \d+ carriers kept")
        # the pin still holds at both rows: plates on the left lane only
        from fkcore import routed as routedmod
        self.assertEqual(routedmod.lane_checks(routedmod.solve(flat, r.layout, CAT)), [])


class SeedTest(Base):
    def seeded(self, text, net, pick):
        _flat, r0 = routed(text)
        trunk = [e for e in committed(r0)[net] if e.name == "transport-belt"
                 and e.net == (net if "|" in net else f"{net}|{net}")]
        seed = pick(trunk)
        flat, r = routed(text, seeds={net: seed})
        self.sound(flat, r)
        line = next(x for x in r.lines if x.split()[1] == f"{net}:")
        self.assertRegex(line, rf"through your seed, {len(seed)} carriers; \d+ carriers by the "
                               r"lane search over it; ")
        self.stands(r, seed)
        return r, line

    def test_a_seed_for_a_lane_pair(self):
        # a run of the trunk, the two nets' drivers each onto their own lane of it
        for pick in (lambda t: t[3:6], lambda t: t[:1]):
            _r, line = self.seeded(SMELT, PAIR, pick)
            self.assertRegex(line, r"ore\.out: .* side-loaded onto the left lane of ")
            self.assertRegex(line, r"coal\.out: .* side-loaded onto the right lane of ")

    def test_a_seed_for_a_wide_net(self):
        r, line = self.seeded(WIDE, "a", lambda t: [t[len(t) // 2]])
        self.assertIn("s1.out:", line)
        self.assertIn("a|a", {e.net for k, e in r.layout.entities.items() if k.startswith("~a/")})


if __name__ == "__main__":
    unittest.main()
