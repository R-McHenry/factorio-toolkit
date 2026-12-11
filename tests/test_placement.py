"""Placement through ``fkcore.transform``: one small test per promise.

- A corner hint places every cell of an instance where its origin hint's ``Transform`` puts it,
  for frames in any quadrant at every rot (``expand.corner_hint``, ``_turn_box``).
- ``flat.tree`` is the elaborated instance tree: a machine's own footprint in a module nested
  three deep, turned at every level, converts to the factory's cells in one call and lands
  where ``expand_factory`` lays it.
- The layout's instance record is that placement: its origin cell and its turn (SPEC G8, G9).
- A port record of a turned module is where the instance's transform puts it.
"""
import itertools
import unittest

from fkcore import cells, expand, fkp, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()


class CornerHintTest(unittest.TestCase):
    def test_corner_hint_places_as_the_origin_turns(self):
        for fx, fy, w, h, rot in itertools.product((-3, 0, 2), (-2, 0), (1, 2, 5), (1, 3), range(4)):
            frame = (fx, fy, fx + w - 1, fy + h - 1)          # first and last cells
            hint = (7, -4, rot)
            cx, cy, _r = expand.corner_hint(hint, frame)
            self.assertEqual(expand.origin_hint((cx, cy, rot), frame), hint)
            place = expand.hint_transform(hint)
            if (fx, fy) == (0, 0):       # a frame from its own cell (0, 0), by its size
                self.assertEqual(expand.corner_transform((cx, cy, rot), (w, h)), place)
            for x, y in itertools.product(range(fx, fx + w), range(fy, fy + h)):
                b = expand._turn_box((x, y, x, y), rot, frame)
                self.assertEqual((b[0] + cx, b[1] + cy), place.cell(x, y),
                                 f"cell {x},{y} of {frame} at rot {rot}")


class FlatFramesTest(unittest.TestCase):
    SRC = """
kind Asm = Machine<entity=assembling-machine-2, recipe=iron-gear-wheel>
module A { m = Asm @(2, 3) }
module B { a = A @(3, 0, rot R2) }
module C { b = B @(-2, 5, rot R1) }
c = C @(40, 30, rot R0)
"""

    def test_a_deep_local_converts_in_one_call(self):
        for r0, r1, r2 in itertools.product(range(4), repeat=3):
            src = self.SRC.replace("R0", str(r0)).replace("R1", str(r1)).replace("R2", str(r2))
            f = lang.parse(src, "<t>")
            flat = elaborate(f, dict(f.modules), CAT)
            here = flat.tree.find("c/b/a/m")
            box = here.box(0, 0, 2, 2).in_(flat.tree).tuple(flat.tree)
            lay, _notes = expand.expand_factory(flat, CAT)
            e = lay.entities["c/b/a/m/m0"]
            # the cells the machine covers are its own 3x3 box, read in the factory's node
            self.assertEqual(lay.cells(CAT, e), set(cells.box_cells(box)),
                             f"rots {r0} {r1} {r2}")
            # the layout's record of the instance is its node's placement in the factory
            self.assertEqual(lay.insts["c/b/a/m"].transform(), here.to_world(),
                             f"rots {r0} {r1} {r2}")


class PortRecordTurnedTest(unittest.TestCase):
    def test_a_turned_port_record_is_checked_where_it_turns_to(self):
        # the record holds the origin cell: the port turns about it, whatever the module's size
        port = fkp.PortRec("m.p", 4, 0, 0, "L", "iron-plate")           # 5x2: the NE cell
        got = {rot: fkp.port_tile(fkp.Inst("m", "M", {}, 10, 20, rot, ""), port)
               for rot in range(4)}
        self.assertEqual(got, {0: (14, 20), 1: (10, 24), 2: (6, 20), 3: (10, 16)})


if __name__ == "__main__":
    unittest.main()
