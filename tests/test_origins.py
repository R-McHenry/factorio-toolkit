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
module Gears box (0,0) (%d,9) {
  c = Chest<requester, item=iron-plate, rate=1> @(1, 1)
  a = Assembler<recipe=iron-gear-wheel> @(9, 2)
  b = Chest<provider> @(18, 5)
  acc = Entity<name=accumulator> @(4, 6)
}
"""


def laid(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay = expand.expand_factory(flat, CAT)[0]
    return {k: lay.xy(e) for k, e in lay.entities.items()}


def turned(x, y, rot):
    for _ in range(rot):
        x, y = -y, x
    return x, y


def origin(cells):
    """The origin cell of a footprint that has no direction (G11): on each axis the middle
    cell, the higher of the two middle ones on an even side."""
    xs, ys = sorted({x for x, _ in cells}), sorted({y for _, y in cells})
    return xs[len(xs) // 2], ys[len(ys) // 2]


def footprint(x, y, w, h):
    """The cells of a w x h piece whose origin cell is (x, y)."""
    return [(x - w // 2 + i, y - h // 2 + j) for i in range(w) for j in range(h)]


class OriginsTest(unittest.TestCase):
    def test_a_turned_module_turns_about_its_origin(self):
        # footprints in the module: two chests, a 3x3 assembler and a 2x2 accumulator, whose
        # origin is the higher middle cell, so a turn moves it within the footprint
        local = {"ga/c/c0": footprint(1, 1, 1, 1), "ga/a/m0": footprint(9, 2, 3, 3),
                 "ga/b/c0": footprint(18, 5, 1, 1), "ga/acc/m0": footprint(4, 6, 2, 2)}
        for rot in range(4):
            got = laid(GEARS % 19 + f"ga = Gears @(40, 40, rot {rot})\n")
            for key, cells in local.items():
                # every cell turned about the module's origin cell
                want = origin([(40 + tx, 40 + ty) for tx, ty in
                               (turned(x, y, rot) for x, y in cells)])
                self.assertEqual(got[key], want, (rot, key))
        # rot 3: cells 45..46 x 36..37, the origin cell (4, 6) itself at (46, 36)
        self.assertEqual(got["ga/acc/m0"], (46, 37))

    def test_a_turned_module_that_grows_keeps_its_pieces(self):
        for rot in range(4):
            small = laid(GEARS % 19 + f"ga = Gears @(40, 40, rot {rot})\n")
            big = laid(GEARS % 29 + f"ga = Gears @(40, 40, rot {rot})\n")
            self.assertEqual(small, big, rot)

    def test_nested_turns_compose_about_each_origin(self):
        text = GEARS % 19 + """
module Pair box (0,0) (39,29) {
  g = Gears @(4, 0, rot 1)
}
p = Pair @(99, 99, rot 2)
"""
        got = laid(text)
        x, y = turned(1, 1, 1)
        x, y = turned(x + 4, y, 2)
        self.assertEqual(got["p/g/c/c0"], (99 + x, 99 + y))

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
            got = sorted(lay.xy(e) for e in lay.entities.values())
            self.assertEqual(got, [(105, 103), (108, 103)])
            # a chest added west of them moves nothing that stood
            rows.insert(0, {"name": "wooden-chest", "x": 1.5, "y": 3.5})
            with open(os.path.join(d, "two.json"), "w") as fh:
                json.dump(rows, fh)
            flat = elaborate_file(path, CAT)
            lay = expand.expand_factory(flat, CAT)[0]
            got = sorted(lay.xy(e) for e in lay.entities.values())
            self.assertEqual(got, [(101, 103), (105, 103), (108, 103)])


if __name__ == "__main__":
    unittest.main()
