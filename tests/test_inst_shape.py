"""A module's shape area as the layout records it (M13, G25, I1, L3).

Elaborate writes an instance's shape into its ``InstRec`` as the sorted cells it holds; the
layout's text writes and reads the same cells (``inst ... cells x,y ...``), and the invariants
judge an entity against those cells.
"""
import unittest

from fk.layout import text as T
from fk.layout.invariants import invariants
from tests.test_design_elaborate import compile, cat

# an L: rows 0 and 1 run x 0..4, rows 2..4 hold x 0..1; the cell (3, 3) is the notch
L_SRC = "module L shape (0, 0) (4, 0) (4, 1) (1, 1) (1, 4) (0, 4) {\n}\nl = L @(20, 20)\n"


def _l_cells():
    return {(x, y) for y in (0, 1) for x in range(5)} | {(x, y) for y in (2, 3, 4) for x in (0, 1)}


class TestInstShape(unittest.TestCase):

    def setUp(self):
        self.d = compile(L_SRC)
        self.lay = self.d.layout

    def test_M13_G25_record_holds_the_shape_as_its_cells(self):
        """M13, G25: the instance record's area is the shape's cells, sorted, not vertices."""
        a = self.lay.insts["l"].area
        self.assertEqual(a, tuple(sorted(_l_cells())))
        self.assertEqual(set(T.area_frame(a).tiles()), _l_cells())

    def test_L3_M13_shape_round_trips_through_text(self):
        """L3, M13: dumps writes the shape as cells; loads reads back the same record."""
        text = T.dumps(self.lay)
        line = next(ln for ln in text.splitlines() if ln.startswith("inst l "))
        self.assertIn(" cells ", line)
        self.assertNotIn(" shape ", line)
        back = T.loads(text)
        self.assertEqual(back.insts["l"], self.lay.insts["l"])
        self.assertEqual(T.dumps(back), text)

    def test_L3_old_vertex_shape_reads_as_its_cells(self):
        """L3: an older ``shape`` line of vertices reads as the same cells."""
        text = ("fkp 3 t\ninst l module origin 20,20 rot 0 "
                "shape 0,0 4,0 4,1 1,1 1,4 0,4\n")
        self.assertEqual(T.loads(text).insts["l"].area, tuple(sorted(_l_cells())))

    def _with(self, x, y):
        text = T.dumps(self.lay) + f"e l/c wooden-chest {x},{y}\n"
        return T.loads(text)

    def test_I1_entity_in_the_notch_of_an_L_is_outside_the_area(self):
        """I1: an entity on the L's notch is outside its module's area; one on the L is not."""
        bad = [f for f in invariants(self._with(23, 23), cat()) if "outside the area" in f.text()]
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("l/c", bad[0].where)
        ok = [f for f in invariants(self._with(20, 23), cat()) if "outside" in f.text()]
        self.assertEqual(ok, [])
        ok = [f for f in invariants(self._with(24, 21), cat()) if "outside" in f.text()]
        self.assertEqual(ok, [])

    def test_I1_turned_L_is_judged_in_its_turned_cells(self):
        """I1, G25: the record's cells are about the origin and turn with the instance."""
        d = compile(L_SRC.replace("@(20, 20)", "@(20, 20, rot 1)"))
        rec = d.layout.insts["l"]
        self.assertEqual(rec.rot, 1)
        # (0, 4) of the L turned a quarter clockwise is (-4, 0): on the L; (3, 3) -> (-3, 3): off
        text = T.dumps(d.layout)
        on = T.loads(text + f"e l/c wooden-chest {rec.x - 4},{rec.y}\n")
        off = T.loads(text + f"e l/c wooden-chest {rec.x - 3},{rec.y + 3}\n")
        self.assertEqual([f for f in invariants(on, cat()) if "outside" in f.text()], [])
        self.assertEqual(len([f for f in invariants(off, cat()) if "outside the area" in f.text()]),
                         1)


if __name__ == "__main__":
    unittest.main()
