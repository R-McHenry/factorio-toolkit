"""5.0 review job "ports in the unit judge": the unit judge reads a unit's boundary ports and a
literal piece's belts as the whole-layout judge reads them (review findings ladder-judge 0-2,
empirical 4, tests-weakened 1)."""
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from fkcore import avail, centres, expand, flowcut, lang, rates, route, routed as routedmod  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.elaborate import elaborate  # noqa: E402

CAT = Catalog.load()


def build(src, lad=None, name="t"):
    f = lang.parse(src, name + ".fk")
    flat = elaborate(f, dict(f.modules), CAT, name)
    lay, _ = expand.expand_factory(flat, CAT)
    kw = {"net_settings": {"": lad}} if lad is not None else {}
    return flat, route.route_layout(flat, centres.enter(lay, CAT), CAT, **kw)


class _Fresh(unittest.TestCase):
    def setUp(self):
        avail.install(None)


class StackTest(_Fresh):
    """blue6: two sealed cells stacked on a pair port (sulfur | packs). Nothing outside brings
    packs to the bottom cell's in-port; the build runs at full rate."""

    @classmethod
    def setUpClass(cls):
        avail.install(None)
        path = os.path.join(HERE, "agent", "docs", "examples", "blue6.fk")
        with open(path, encoding="utf-8") as fh:
            cls.flat, cls.r = build(fh.read(), name="blue6")
        cls.model = rates.solve(cls.flat)

    def test_a_pair_port_seen_on_one_side_passes_nothing(self):
        flows = routedmod.port_flows(self.flat, self.model)
        self.assertEqual(flows[("blue/0/t_in", "chemical-science-pack")], 0.0)
        self.assertEqual([v for v, x in flows.items() if x == math.inf], [])

    def test_the_unit_judges_agree_with_the_whole_layout(self):
        whole = flowcut.judge_unit(self.flat, self.r.layout, CAT, None, None, model=self.model)
        self.assertEqual(whole.short_nets(), [])
        for unit in ("blue/0", "blue/1", ""):
            j = flowcut.judge_unit(self.flat, self.r.layout, CAT, None, unit, model=self.model)
            self.assertEqual((unit, j.short_nets()), (unit, []))
            self.assertTrue(j.met, unit)

    def test_the_report_has_no_short_line(self):
        self.assertEqual([l for l in self.r.lines if l.startswith("short")], [])


class LiteralPieceTest(_Fresh):
    """A net into a Balancer piece: the piece's belts stand in the layout and are read on
    their lanes."""

    def test_a_balancer_chain_is_not_read_as_unplaced(self):
        from tests.test_balance import chests, routed
        flat, r, rep = routed(chests(8, 8, "balance", "Balancer<belts=4>"))
        self.assertEqual(r.failed, {})
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})
        self.assertEqual([l for l in r.lines if "stand nowhere" in l], [])
        j = flowcut.judge_unit(flat, r.layout, CAT, None, None)
        # every belt out of the piece carries (5.0 each: the k chests are written no rate)
        self.assertGreaterEqual(j.got[("plates", "iron-plate")], 20.0)
        self.assertEqual({round(v, 2) for (n, _i), v in j.got.items() if "@bal.o" in n}, {5.0})


if __name__ == "__main__":
    unittest.main()
