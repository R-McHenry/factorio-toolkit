"""Y8: a ``set`` of a field the entity cannot carry is a finding naming near fields."""
import unittest

from tests import _judgekit as kit

SRC = """\
c = Literal<file="t.ent"> @(0, 0)
set %s
"""
ENT = """\
x: transport-belt 0,0 E
h: inserter 2,0 N
r: roboport 6,0
d: electric-mining-drill 10,0
"""


def found(line):
    d = kit.design(SRC % line, {"t.ent": ENT}, head=False)
    return [f for f in d.findings if f.code == "unknown-setting"]


class UnknownSetting(unittest.TestCase):
    def test_Y8_a_field_of_another_kind_names_the_near_ones(self):
        [f] = found("x: circuit_read_contents = true")
        self.assertFalse(f.warning)
        for part in ("circuit_read_contents", "transport-belt", "circuit_read_hand_contents"):
            self.assertIn(part, f.text())

    def test_Y8_a_key_inside_control_behavior_is_held_too(self):
        [f] = found("x: control_behavior = {circuit_read_contents: true}")
        self.assertIn("circuit_read_hand_contents", f.text())

    def test_Y8_fields_the_game_or_the_toolkit_takes_pass(self):
        for line in ("x: circuit_read_hand_contents = true, circuit_contents_read_mode = 1",
                     "x: control_behavior = {circuit_read_hand_contents: true}",
                     "h: override_stack_size = 2, filter = iron-plate",
                     "r: read_items_mode = 1, read_logistics = false",
                     "d: yield = 100, resource = crude-oil"):
            self.assertEqual(found(line), [], line)


if __name__ == "__main__":
    unittest.main()
