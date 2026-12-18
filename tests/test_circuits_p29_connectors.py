"""Gap pass 29, circuits: a connector word the entity's kind lacks is a finding at elaboration
(Y4, Y9), and a wire port a module fans out to readers inside adds no driver to the network it
joins (Y6, Y7, M18)."""
import os
import tempfile
import unittest

from fk.circuits import wires as WI
from fk.design import elaborate
from fk.facts.catalog import Catalog

CAT = Catalog.load()

ENTS = """\
a: constant-combinator 0,0
b: small-lamp 3,0
d: decider-combinator 6,0
r: iron-chest 0,4
s: iron-chest 2,4
"""


def compile(text):
    with tempfile.TemporaryDirectory() as t:
        with open(os.path.join(t, "pair.ent"), "w") as f:
            f.write(ENTS)
        p = os.path.join(t, "m.fk")
        with open(p, "w") as f:
            f.write(text)
        return elaborate(p, catalog=CAT)


def found(d, code):
    return [f for f in d.findings if f.code == code]


class ConnectorWords(unittest.TestCase):

    def test_Y4_out_on_a_constant_combinator_is_a_finding_naming_entity_word_and_connectors(self):
        """Y4 Y9: `a.out` on a constant combinator (connectors 1, 2 only) is reported at
        elaboration with the entity, the word and the word its kind has."""
        d = compile('module P box (0, -1) (7, 5) {\n  c = Literal<file="pair.ent"> @(0, 0)\n'
                  '  wire w red: a.out -> d.in\n}\np = P @(0, 0)\n')
        f = found(d, "wire-connector")
        self.assertEqual([x.where for x in f], ["p/c/a"])
        self.assertIn("constant-combinator", f[0].msg)
        self.assertIn("'out'", f[0].msg)
        self.assertIn("circuit", f[0].msg)
        self.assertEqual(f[0].advice, "write a.circuit")
        self.assertEqual(f[0].step, "elaborate")

    def test_Y4_words_the_kind_has_raise_nothing(self):
        """Y4: `circuit` on a one-connector entity, `in` and `out` on a combinator are clean."""
        d = compile('module P box (0, -1) (7, 5) {\n  c = Literal<file="pair.ent"> @(0, 0)\n'
                  '  wire w red: a.circuit, d.out -> d.in, b.circuit\n'
                  '  wire v green: a -> r.circuit, s\n}\np = P @(0, 0)\n')
        self.assertEqual(found(d, "wire-connector"), [])

    def test_Y4_a_word_that_is_no_connector_word_is_a_finding(self):
        """Y4: a word no connector has (here `left`, a copper side) is reported on a wire."""
        d = compile('module P box (0, -1) (7, 5) {\n  c = Literal<file="pair.ent"> @(0, 0)\n'
                  '  wire w red: d.left -> b.circuit\n}\np = P @(0, 0)\n')
        self.assertEqual([x.where for x in found(d, "wire-connector")], ["p/c/d"])

    def test_M18_Y4_a_wire_port_on_a_connector_the_kind_lacks_is_a_finding(self):
        """M18 Y4: `port src: wire b.out` on a lamp names a connector the lamp lacks."""
        d = compile('module P box (0, -1) (7, 5) {\n  c = Literal<file="pair.ent"> @(0, 0)\n'
                  '  port src: wire b.out\n}\np = P @(0, 0)\nq = P @(10, 0)\n'
                  'wire link red: p.src -> q.d\n')
        self.assertIn("p/c/b", [x.where for x in found(d, "wire-connector")])

    def test_Y4_the_catalog_gives_each_kind_its_connectors(self):
        """Y4: connector ids come from the game's data: a combinator has 1-4, a constant
        combinator 1-2, a cliff none."""
        self.assertEqual(CAT.circuit_connectors("decider-combinator"), (1, 2, 3, 4))
        self.assertEqual(CAT.circuit_connectors("constant-combinator"), (1, 2))
        self.assertEqual(CAT.circuit_connectors("no-such-entity"), ())
        self.assertEqual(WI.connector_words((1, 2, 3, 4)), ("in", "out"))
        self.assertEqual(WI.connector_words((1, 2)), ("circuit",))
        self.assertEqual(WI.connector_words((5,)), ())
        self.assertEqual(WI.connector_id("out", "green"), 4)
        self.assertIsNone(WI.connector_id("left", "red"))


FANOUT = '''
module Reader box (0, -1) (7, 5) {
  c = Literal<file="pair.ent"> @(0, 0)
  port stock: wire d.in
  wire s red: stock -> r.circuit, s.circuit
}
module Source box (0, -1) (7, 5) {
  c = Literal<file="pair.ent"> @(0, 0)
  port out: wire a.circuit
}
src = Source @(0, 0)
m1 = Reader @(10, 0)
m2 = Reader @(20, 0)
wire stock red: src.out -> m1.stock, m2.stock
'''


class PortFanOut(unittest.TestCase):

    def test_Y6_a_port_fanned_out_inside_adds_no_driver(self):
        """Y6 M18: each reader module writes its port as the driver of its inner wire; joined,
        the network has the one driver the outside gives it and no `wire-drivers` note."""
        d = compile(FANOUT)
        w = d.wires["stock"]
        self.assertEqual([(e.entity, e.connector) for e in w.drivers], [("src/c/a", "circuit")])
        self.assertEqual(sorted((e.entity, e.connector) for e in w.readers),
                         [("m1/c/d", "in"), ("m1/c/r", "circuit"), ("m1/c/s", "circuit"),
                          ("m2/c/d", "in"), ("m2/c/r", "circuit"), ("m2/c/s", "circuit")])
        self.assertEqual(found(d, "wire-drivers"), [])
        self.assertEqual(found(d, "wire-no-driver"), [])
        self.assertEqual(found(d, "wire-twice"), [])

    def test_Y7_a_port_wired_only_inside_still_drives_its_wire(self):
        """Y7: with no wire outside, the inner wire keeps its port end as driver (no
        `wire-no-driver`): the port's entity stands on the network."""
        d = compile(FANOUT.replace("wire stock red: src.out -> m1.stock, m2.stock\n", ""))
        self.assertEqual([(e.entity, e.connector) for e in d.wires["m1/s"].drivers],
                         [("m1/c/d", "in")])
        self.assertEqual(found(d, "wire-no-driver"), [])

    def test_Y6_two_real_drivers_through_ports_are_still_noted(self):
        """Y6: two modules that drive the network from outside are two drivers."""
        d = compile(FANOUT.replace("wire stock red: src.out -> m1.stock, m2.stock",
                                 "src2 = Source @(30, 0)\n"
                                 "wire stock red: src.out, src2.out -> m1.stock, m2.stock"))
        self.assertEqual(len(d.wires["stock"].drivers), 2)
        self.assertEqual([f.where for f in found(d, "wire-drivers")], ["stock"])


if __name__ == "__main__":
    unittest.main()
