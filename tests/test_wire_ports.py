"""5.1 wire ports (exp10 finding 19): a sealed module declares a circuit connection point on its
edge, ``port NAME : wire red @(2, 0, n)``, so a machine inside it can be gated by a signal from outside
without breaking the seal. One small test per promise."""
import unittest

from fkcore import lang
from fkcore.elaborate import ElabError

from tests.test_circuits import CAT, flat_of, laid, with_attr

SRC = """
module Gears box (0,0) (9,5) {
  port ctl : wire red @{side}
  src  = Chest<requester, item=iron-plate, rate=1/s> @(1, 2)
  dst  = Assembler<recipe=iron-gear-wheel>           @(5, 2)
  net feed: src -> dst  when ctl.iron-gear-wheel < 50
}
g = Gears @({gx}, 0{rot})
k = Constant<signals="iron-gear-wheel=10"> @({kx}, {ky})
wire W red: k -> g.ctl
"""


#: the module's pinned edges by side and column: its cell inside the 10x6 frame and the side
EDGE = {"n2": "(2, 0, n)", "s2": "(2, 5, s)"}


def src(side="n2", rot="", gx=0, kx=2, ky=8):
    side = EDGE.get(side, side)
    out = SRC
    for k, v in (("side", side), ("rot", rot), ("gx", gx), ("kx", kx), ("ky", ky)):
        out = out.replace("{" + k + "}", str(v))
    return out


class WirePortTest(unittest.TestCase):
    def test_it_parses_as_a_wire_port_not_an_item_port(self):
        f = lang.parse(src(), "t.fk")
        mod = f.modules["Gears"]
        self.assertEqual(mod.ports, [])
        self.assertEqual([(p.name, p.colour, p.side, p.pos) for p in mod.wire_ports],
                         [("ctl", "red", "n", 2)])

    def test_a_port_wired_outside_gates_the_inner_inserters_on_the_outer_wire(self):
        flat, lay, lines, cks = laid(src())
        self.assertEqual(with_attr(lay, "if"), {"~g/feed/i0": "iron-gear-wheel<50"})
        # one network: the parent's wire, from the constant straight to the inner hand
        self.assertEqual([(w.net, w.colour, {w.a, w.b}) for w in lay.wires],
                         [("W", "red", {"k/m0", "~g/feed/i0"})])
        self.assertEqual([c for c in flat.checks if c.code in ("no-wire", "no-signal")], [])
        self.assertEqual(cks, [])

    def test_a_port_used_inside_that_nothing_outside_wires_is_a_check_line(self):
        flat = flat_of(src().replace("wire W red: k -> g.ctl", ""))
        got = [c for c in flat.checks if c.where == "port g.ctl"]
        self.assertEqual(len(got), 1)
        self.assertIn("no wire outside reaches it", got[0].msg)
        self.assertIn("never opens or always does", got[0].msg)

    def test_a_port_wired_outside_that_nothing_inside_uses_is_a_check_line(self):
        flat = flat_of(src().replace("  when ctl.iron-gear-wheel < 50", ""))
        got = [c for c in flat.checks if c.where == "port g.ctl"]
        self.assertEqual(len(got), 1)
        self.assertIn("nothing in module Gears uses it", got[0].msg)

    def test_a_wire_to_an_inner_machine_is_refused_and_the_refusal_suggests_a_wire_port(self):
        with self.assertRaises(ElabError) as cm:
            flat_of(src().replace("k -> g.ctl", "k -> g.dst"))
        msg = str(cm.exception)
        self.assertIn("is a sealed module", msg)
        self.assertIn("port NAME : wire red @SIDE", msg)
        self.assertIn("ctl (wire red)", msg)

    def test_a_long_wire_goes_through_a_pole_on_the_port_tile(self):
        _flat, lay, lines, cks = laid(src(side="s2", ky=22))
        self.assertEqual(cks, [])
        pole = lay.entities["circuit-poles/port-g-ctl"]
        ends = {e for w in lay.wires for e in (w.a, w.b)}
        self.assertIn(pole.key, ends)
        self.assertEqual(lay.xy(pole)[0], 2)                 # column 2 of the south edge
        self.assertGreater(lay.xy(pole)[1], lay.xy(lay.entities["~g/feed/i0"])[1])
        self.assertTrue(any("through port g.ctl" in ln for ln in lines))

    def test_a_turned_instance_puts_the_port_on_the_turned_edge(self):
        # @n2 at rot 1: the north edge turns to the east, and column 2 to row 2
        _flat, lay, _lines, cks = laid(src(side="n2", rot=", rot 1", gx=20, kx=35, ky=2))
        self.assertEqual(cks, [])
        pole = lay.entities["circuit-poles/port-g-ctl"]
        inner = [e for k, e in lay.entities.items() if k.startswith(("g/", "~g/"))]
        x, y = lay.xy(pole)
        self.assertEqual(y, 2)
        # east of every inner entity's centre (doubled: no half held)
        self.assertGreater(2 * x + 1, max(CAT.centre_of(e.name, lay.xy(e), lay.dir(e))[0] * 2
                                          for e in inner))
        rec = lay.insts["g"]
        self.assertTrue(rec.x <= x <= rec.x + 5)             # in the turned module's 6 columns

    def test_a_wire_line_inside_named_as_the_port_joins_its_ends_to_the_network(self):
        s = src().replace("  net feed:", "  wire ctl red: src\n  net feed:")
        flat, lay, _lines, cks = laid(s)
        self.assertEqual(cks, [])
        ends = {e for w in lay.wires if w.net == "W" for e in (w.a, w.b)}
        self.assertEqual(ends, {"k/m0", "~g/feed/i0", "g/src/c0"})
        self.assertEqual([c for c in flat.checks if c.code == "no-wire"], [])

    def test_a_net_that_names_a_wire_port_is_refused(self):
        with self.assertRaises(ElabError) as cm:
            flat_of(src() + "box = Chest<provider> @(0, 12)\nnet x: g.ctl -> box\n")
        self.assertIn("carries signals, not items", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
