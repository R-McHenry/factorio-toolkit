"""Gap pass 29, the power check: the poles ``place_wires`` places to carry a circuit wire (owned
``=<wire path>``, with no copper, Y13) are not power poles to ``check_power`` (Q11, Q10)."""
import unittest

from fk.circuits.place import place_wires
from fk.covers.power import check_power
from fk.design import WireEnd, WireNet
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.layout import Layout, WireRec

CAT = Catalog.load()


def layout(*rows, wires=()):
    base = Layout(name="t", node=Node("t"))
    ents = [base.entity(k, n, x, y, None, a[0] if a else {}) for k, n, x, y, *a in rows]
    return base.with_entities(add=ents)._replace(wires=tuple(wires))


class WirePoles(unittest.TestCase):

    def test_Q11_Y13_a_wire_pole_is_neither_a_network_part_nor_idle(self):
        """Q11 Y13: a powered row and two `=w` poles far off: no `not-one-network` and no
        `serves-nothing` finding names a wire pole."""
        lay = layout(("m/a", "assembling-machine-1", 0, 0),
                     ("+power/p0", "small-electric-pole", 3, 1),
                     ("=w/p1", "small-electric-pole", 20, 0),
                     ("=w/p2", "small-electric-pole", 26, 0),
                     wires=[WireRec("w", "red", "=w/p1", "=w/p2")])
        got = check_power(lay, catalog=CAT)
        self.assertEqual([f for f in got if "=w" in f.where or "=w" in f.msg], [])
        self.assertEqual([f.code for f in got], [])

    def test_Q10_a_power_pole_that_serves_nothing_is_still_reported(self):
        """Q10: the same layout with the far pole owned by the power cover is reported."""
        lay = layout(("m/a", "assembling-machine-1", 0, 0),
                     ("+power/p0", "small-electric-pole", 3, 1),
                     ("+power/p9", "small-electric-pole", 20, 0))
        codes = sorted(f.code for f in check_power(lay, catalog=CAT))
        self.assertTrue(codes, codes)
        self.assertTrue(any("+power/p9" in f.where or "+power/p9" in f.msg
                            for f in check_power(lay, catalog=CAT)))

    def test_Y9_Q11_the_poles_place_wires_places_pass_the_power_check(self):
        """Y9 Q11: a long wire placed along new poles beside a powered machine: the check names
        none of the wire's poles."""
        lay = layout(("e/a", "constant-combinator", 0, 0), ("e/b", "small-lamp", 30, 0),
                     ("m/a", "assembling-machine-1", 0, 3),
                     ("+power/p0", "small-electric-pole", 3, 3))
        net = WireNet("w", "red", (WireEnd("e/a", "circuit"),), (WireEnd("e/b", "circuit"),))
        wired = place_wires(type("D", (), {"wires": {"w": net}})(), lay, catalog=CAT).layout
        poles = [k for k in wired.entities if k.startswith("=w/")]
        self.assertTrue(poles)
        got = check_power(wired, catalog=CAT)
        self.assertEqual([f.text() for f in got if any(p in f.where or p in f.msg for p in poles)],
                         [])


if __name__ == "__main__":
    unittest.main()
