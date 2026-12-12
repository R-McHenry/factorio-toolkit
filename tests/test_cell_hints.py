"""``@(x, y, rot r)`` names an origin cell (SPEC.md part 2): one small test per
promise.

- A single machine's origin cell is the one its centre floors to, facing north.
- Every thing turns rigidly about its origin cell, which stays put.
- A module turned turns every cell of its inside, machines' footprints with them.
- A placement is whole numbers.
"""
import unittest

from fkcore import cells as C
from fkcore import expand, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
FURNACE = "Machine<machine=stone-furnace, recipe=iron-plate, fuel=coal>"
ASM = "Machine<machine=assembling-machine-2, recipe=iron-gear-wheel>"


def laid(src):
    f = lang.parse(src, "<t>")
    flat = elaborate(f, dict(f.modules), CAT)
    lay, _notes = expand.expand_factory(flat, CAT)
    return lay


def tiles(lay, owner):
    return sorted(t for k, e in lay.entities.items() if k.startswith(owner + "/")
                  for t in lay.cells(CAT, e))


def box(x0, y0, x1, y1):
    return sorted(C.box_cells((x0, y0, x1, y1)))


class SingleMachines(unittest.TestCase):
    def test_the_origin_is_the_cell_the_centre_floors_to(self):
        lay = laid(f"a = {ASM} @(20, 20)\nf = {FURNACE} @(30, 30)\n"
                   "c = Chest<provider> @(3, 2)\np = Pump<fluid=water> @(9, 5)")
        self.assertEqual(tiles(lay, "a"), box(19, 19, 21, 21))
        self.assertEqual(tiles(lay, "f"), box(29, 29, 30, 30))
        self.assertEqual(tiles(lay, "c"), [(3, 2)])
        self.assertEqual(tiles(lay, "p"), box(9, 4, 9, 5))

    def test_a_machine_turns_about_its_origin_cell(self):
        for kind, size in ((FURNACE, (2, 2)), ("Pump<fluid=water>", (1, 2)), (ASM, (3, 3)),
                           ("Chest<provider>", (1, 1))):
            for rot in range(4):
                lay = laid(f"m = {kind} @(40, 30, rot {rot})")
                want = sorted(C.box_cells(C.footprint((40, 30), size, rot * C.QUARTER)))
                self.assertEqual(tiles(lay, "m"), want, (kind, rot))

    def test_a_furnace_at_rot_1(self):
        self.assertEqual(tiles(laid(f"f = {FURNACE} @(5, 5, rot 1)"), "f"), box(5, 4, 6, 5))


MODULE = f"""
module M {{
  f = {FURNACE} @(5, 5)
  c = Chest<provider> @(5, 6)
  p = Pump<fluid=water> @(9, 5, rot 1)
  a = {ASM} @(-4, 2)
}}
"""


class Modules(unittest.TestCase):
    def test_a_turned_module_is_its_cells_turned(self):
        flat = set(tiles(laid(MODULE + "m = M @(0, 0)"), "m"))
        for rot in range(4):
            lay = laid(MODULE + f"m = M @(200, 100, rot {rot})")
            want = sorted((C.turn(x, y, rot)[0] + 200, C.turn(x, y, rot)[1] + 100)
                          for x, y in flat)
            self.assertEqual(tiles(lay, "m"), want, rot)

    def test_a_module_in_a_module(self):
        src = MODULE + "module Outer {\n  m = M @(3, -2, rot 3)\n}\n"
        flat = set(tiles(laid(src + "o = Outer @(0, 0)"), "o"))
        for rot in range(4):
            lay = laid(src + f"o = Outer @(-50, 70, rot {rot})")
            want = sorted((C.turn(x, y, rot)[0] - 50, C.turn(x, y, rot)[1] + 70)
                          for x, y in flat)
            self.assertEqual(tiles(lay, "o"), want, rot)

    def test_turning_by_hand_is_turning_the_module(self):
        by_hand = (f"f = {FURNACE} @(-5, 5, rot 1)\nc = Chest<provider> @(-6, 5, rot 1)\n"
                   f"p = Pump<fluid=water> @(-5, 9, rot 2)\na = {ASM} @(-2, -4, rot 1)")
        got = sorted(t for o in "fcpa" for t in tiles(laid(by_hand), o))
        self.assertEqual(got, tiles(laid(MODULE + "m = M @(0, 0, rot 1)"), "m"))


class Frames(unittest.TestCase):
    def test_a_box_is_a_closed_pair_of_cells(self):
        mod = lang.parse("module M box (-4,-3) (3,2) { }", "<t>").modules["M"]
        self.assertEqual(mod.box, (-4, -3, 3, 2))           # SPEC G3, G25: about its origin
        one = lang.parse("module M box (5,5) (5,5) { }", "<t>").modules["M"]
        self.assertEqual(one.box, (5, 5, 5, 5))             # the origin outside the area

    def test_a_shape_holds_its_vertex_cells_and_what_lies_between(self):
        from fkcore.frame import Frame
        f = Frame.from_polygon([(0, 0), (3, 0), (3, 3), (0, 3)])
        self.assertEqual(f, Frame.from_box(0, 0, 3, 3))
        tri = Frame.from_polygon([(0, 0), (4, 0), (0, 4)])
        self.assertEqual(tri.rows_text(), ["#####", "####.", "###..", "##...", "#...."])


class Ports(unittest.TestCase):
    def test_a_pinned_port_is_the_edge_of_a_cell(self):
        mod = lang.parse("module M box (-2,-2) (1,1) {\n  port a : in iron-plate @(1, 0, eL)\n"
                         "  port b : wire red @(-2, 1, s)\n  port c : out iron-plate @w\n}",
                         "<t>").modules["M"]
        a, c = mod.ports
        self.assertEqual((a.side, a.cell, a.lane, a.pos), ("e", (1, 0), "L", 2))
        self.assertEqual((c.side, c.cell, c.pos), ("w", None, None))
        self.assertEqual((mod.wire_ports[0].side, mod.wire_ports[0].cell), ("s", (-2, 1)))

    def test_a_cell_off_that_side_and_the_old_form_are_refused(self):
        for port, why in (("@(1, 2, w)", "the one in its row is (0, 2)"),
                          ("@(9, 0, n)", "has no cell on its n side"),
                          ("@w2", "names its cell and the side")):
            with self.assertRaises(lang.FkSyntaxError) as cm:
                lang.parse(f"module M box (0,0) (3,3) {{\n  port a : in iron-plate {port}\n}}", "<t>")
            self.assertIn(why, str(cm.exception), port)


class WholeNumbers(unittest.TestCase):
    def test_half_a_cell_is_refused(self):
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("c = Chest<provider> @(3.5, 2)", "<t>")
        self.assertIn("whole numbers", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
