"""A circuit wire of the design that the layout lacks is a warning and changes no verdict (J12, J8)."""
import unittest

from fk.circuits.place import place_wires
from tests._judgekit import design, judge, standing

SRC = """module End box (0, 0) (0, 0) {
  b = Literal<file="b.ent"> @(0, 0)
  port wire_at: wire g.circuit
}
a = End @(0, 0)
z = End @(3, 0)
wire w red: a.wire_at -> z.wire_at
"""


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class Unwired(unittest.TestCase):
    def setUp(self):
        self.d = design(SRC, {"b.ent": "g: transport-belt 0,0 E\n"}, head=False)

    def test_J12_a_wire_not_placed_is_one_warning(self):
        lay = standing(self.d)
        f, = [f for f in judge(self.d, lay).findings if f.code == "unwired"]
        self.assertTrue(f.warning)
        self.assertIn("1 circuit wire of the design is not in this layout: w (red)", f.msg)
        got = judge(self.d, place_wires(self.d, lay).layout)
        self.assertFalse([f for f in got.findings if f.code == "unwired"])
        self.assertEqual(got.verdict, judge(self.d, lay).verdict)


if __name__ == "__main__":
    unittest.main()
