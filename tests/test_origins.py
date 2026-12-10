"""``@(x, y, rot r)`` puts an instance's origin cell on (x, y) and turns about it, and a Literal's
origin is its file's (0, 0). A turned module or a blueprint that grows keeps every piece where it
was."""
import json
import os
import tempfile
import unittest

from fkcore import expand, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate, elaborate_file

CAT = Catalog.load()

GEARS = """
module Gears size %dx10 {
  c = Chest<requester, item=iron-plate, rate=1> @(1, 1)
  a = Assembler<recipe=iron-gear-wheel> @(9, 2)
  b = Chest<provider> @(18, 5)
}
"""


def laid(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay = expand.expand_factory(flat, CAT)[0]
    return {k: (e.x, e.y) for k, e in lay.entities.items()}


def turned(x, y, rot):
    for _ in range(rot):
        x, y = -y, x
    return x, y


class OriginsTest(unittest.TestCase):
    def test_a_turned_module_turns_about_its_origin(self):
        local = {"ga/c/c0": (1.5, 1.5), "ga/a/m0": (9.5, 2.5), "ga/b/c0": (18.5, 5.5)}
        for rot in range(4):
            got = laid(GEARS % 20 + f"ga = Gears @(40, 40, rot {rot})\n")
            for key, (x, y) in local.items():
                tx, ty = turned(x - 0.5, y - 0.5, rot)          # about the middle of its cell
                self.assertEqual(got[key], (40.5 + tx, 40.5 + ty), (rot, key))

    def test_a_turned_module_that_grows_keeps_its_pieces(self):
        for rot in range(4):
            small = laid(GEARS % 20 + f"ga = Gears @(40, 40, rot {rot})\n")
            big = laid(GEARS % 30 + f"ga = Gears @(40, 40, rot {rot})\n")
            self.assertEqual(small, big, rot)

    def test_nested_turns_compose_about_each_origin(self):
        text = GEARS % 20 + """
module Pair size 40x30 {
  g = Gears @(4, 0, rot 1)
}
p = Pair @(99, 99, rot 2)
"""
        got = laid(text)
        x, y = turned(1.5, 1.5, 1)
        x, y = turned(x + 5, y, 2)
        self.assertEqual(got["p/g/c/c0"], (100 + x, 100 + y))

    def test_a_literal_is_placed_by_its_files_origin(self):
        with tempfile.TemporaryDirectory() as d:
            rows = [{"name": "wooden-chest", "x": 5.5, "y": 3.5},
                    {"name": "wooden-chest", "x": 8.5, "y": 3.5}]
            with open(os.path.join(d, "two.json"), "w") as fh:
                json.dump(rows, fh)
            text = 'lit = Literal<file="two.json"> @(100, 100)\n'
            path = os.path.join(d, "main.fk")
            with open(path, "w") as fh:
                fh.write(text)
            flat = elaborate_file(path, CAT)
            lay = expand.expand_factory(flat, CAT)[0]
            got = sorted((e.x, e.y) for e in lay.entities.values())
            self.assertEqual(got, [(105.5, 103.5), (108.5, 103.5)])
            # a chest added west of them moves nothing that stood
            rows.insert(0, {"name": "wooden-chest", "x": 1.5, "y": 3.5})
            with open(os.path.join(d, "two.json"), "w") as fh:
                json.dump(rows, fh)
            flat = elaborate_file(path, CAT)
            lay = expand.expand_factory(flat, CAT)[0]
            got = sorted((e.x, e.y) for e in lay.entities.values())
            self.assertEqual(got, [(101.5, 103.5), (105.5, 103.5), (108.5, 103.5)])


if __name__ == "__main__":
    unittest.main()
