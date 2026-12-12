"""2.0.46: the bus base example (agent/docs/examples/busbase.fk) and what it needed.

Rory, 2026-10-26: "build a solid bus base demo ... an iron bus and a copper bus, a smelting spine fed
by mines for filling both busses, then a mall spine, and a science one ... a circuits bus that is fed
by a spine factory that uses copper and iron from the bus". It needed three things:

1. **A staircase stands in front of what it connects to**, not packed at the head: a spine's tap is
   under its port, so its plates don't run back along the bus. Only an endpoint beside the bus on
   its staircases' side counts, so a bus never grows into something in line with it.
2. **Several buses each have an in1**: their mouths' nets are named by the bus (febus_in1).
3. **The contract of an out port into a bus** reads what the module's makers put through it; the
   pool absorbed the port's nets, whose own rows read 0.0.
"""
import os
import unittest

from fkcore import centres, contract, expand, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate, load

CAT = Catalog.load()
BASE = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples", "busbase.fk")


def flat_of_file(path):
    f, modules = load(path)
    return elaborate(f, modules, CAT, "busbase")


class BusBaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = flat_of_file(BASE)
        lay, _notes = expand.expand_factory(cls.flat, CAT)
        cls.routed = route.route_layout(cls.flat, centres.enter(lay, CAT), CAT)

    def test_it_routes_clean(self):
        self.assertEqual(self.routed.failed, {})
        bad = [ln for ln in self.routed.lines if ln.startswith(("crosses-frame", "FRAME", "port"))
               or "SPILL" in ln and " 0 SPILL" not in ln]
        self.assertEqual(bad, [])
        self.assertEqual([c for c in self.flat.checks], [])
        self.assertEqual(sorted(self.flat.sealed), ["circ", "cu", "fe", "mall", "sci"])

    def test_each_load_and_tap_stands_in_front_of_its_spines_port(self):
        # ports pinned @sN along the spine's south side: spine x + N - the bus's head x
        febus, cubus, cbus = (self.flat.insts[b].params for b in ("febus", "cubus", "cbus"))
        self.assertEqual(febus["load"], ["n16"])                     # fe 0+16
        self.assertEqual(febus["tap"], ["n78", "n110", "n132"])     # circ 74+4, mall 104+6, sci 128+4
        self.assertEqual(cubus["load"], ["n52"])                     # cu 36+16
        self.assertEqual(cubus["tap"], ["n89", "n138"])             # circ 74+15, sci 128+10
        self.assertEqual(cbus["load"], ["n11"])                      # circ 74+7 (head 70)
        self.assertEqual(cbus["tap"], ["n46", "n74"])               # mall 104+12, sci 128+16

    def test_every_spine_stands_perpendicular_to_the_buses(self):
        # Rory: spine factories perpendicular to the bus, not parallel: each is taller (north-
        # south) than it is wide along the bus
        for path in ("fe", "cu", "circ", "mall", "sci"):
            x0, y0, x1, y1 = self.flat.insts[path].box
            w, h = x1 - x0 + 1, y1 - y0 + 1
            self.assertGreater(h, w, path)

    def test_the_contract_reads_the_smelters_and_the_stack(self):
        lines = {ln.split(":")[0]: ln for ln in contract.contract(self.flat)}
        self.assertIn("fe: out iron-plate 7.5/s via febus load n16", lines["fe"])
        self.assertIn("out electronic-circuit 4.0/s via cbus load n11", lines["circ"])
        self.assertIn("in iron-plate 3.3/s via febus tap n132 (got 3.3)", lines["sci"])


class MouthNamesTest(unittest.TestCase):
    def test_every_bus_has_its_own_mouth_net(self):
        text = """
a = Chest<requester, item=iron-plate, rate=1> @(0, 0)
b = Chest<requester, item=iron-plate, rate=1> @(0, 4)
c = Chest<requester, item=copper-plate, rate=1> @(0, 20)
x = Chest<provider> @(30, 0)
y = Chest<provider> @(30, 20)
febus = Bus<belts=2, item=iron-plate>(in1: a, in2: b, t1: x) @(4, 10)
cubus = Bus<belts=1, item=copper-plate>(in1: c, t2: y) @(4, 30)
"""
        f = lang.parse(text, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        for net in ("febus_in1", "febus_in2", "cubus_in1"):
            self.assertIn(net, flat.nets)
        self.assertNotIn("in1", flat.nets)
        one = text.split("cubus =")[0].replace("c = Chest<requester, item=copper-plate, rate=1> @(0, 20)\n", "")
        f = lang.parse(one, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertIn("in1", flat.nets)                 # a single bus keeps the plain names


class InLineTest(unittest.TestCase):
    def test_an_endpoint_in_line_with_the_bus_keeps_the_packed_place(self):
        text = """
module Rib box (0,0) (15,9) {
  port iron : in iron-plate @w
  g = AsmRow<n=1, recipe=iron-gear-wheel> @(2, 1)
  net fe: iron -> g
}
feed = Chest<requester, item=iron-plate, rate=4> @(0, 0)
bus  = Bus<belts=2, item=iron-plate>(in1: feed, fg: rib.iron) @(20, 0)
rib  = Rib @(40, 0)
"""
        f = lang.parse(text, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertEqual(flat.insts["bus"].params["tap"], ["n5"])  # packed: the rib is in line
        beside = text.replace("rib  = Rib @(40, 0)", "rib  = Rib @(40, -20)")
        f = lang.parse(beside, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        self.assertEqual(flat.insts["bus"].params["tap"], ["n20"])  # beside it: under its port


if __name__ == "__main__":
    unittest.main()
