"""I1: the writer refuses an entity outside the design's own area (the top level's ``box``, M13),
naming it; the area travels with the layout: its text, a placing into another, a turn, a stand-in, and the
elaboration that states it. No compile, no game."""
import os
import tempfile
import unittest

from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.geom import Box, Cells, Node, cells as C
from fk.layout import Layout, InstRec, loads, dumps, invariants, InvariantError
from fk.layout import ops
from fk.compile.write import write_layout

CAT = Catalog.load()
BELT = "transport-belt"


def boxed(*rows, area=(0, 0, 9, 9), name="t"):
    node = Node(name)
    a = None if area is None else Box(*area, node)
    base = Layout(name=name, node=node, nets=("iron",), insts={
        "m": InstRec("m", "module", 2, 2, 0, (0, 0, 2, 2))}, area=a)
    return base.with_entities(add=[base.entity(k, n, x, y, d, at) for k, n, x, y, d, at in rows])


IN = ("~iron/1", BELT, 9, 5, C.E, {"net": "iron"})
OUT = ("~iron/2", BELT, 10, 5, C.E, {"net": "iron"})
OUT2 = ("+power/1", "small-electric-pole", -1, 0, None, {})


class RefuseTest(unittest.TestCase):
    def test_I1_a_route_piece_outside_the_designs_box_is_refused_by_its_key(self):
        found = invariants(boxed(IN, OUT), CAT)
        self.assertEqual([(f.code, f.where) for f in found], [("malformed", "~iron/2")])
        self.assertIn("outside the design's area 0,0,9,9", found[0].msg)
        self.assertIn("10,5", found[0].msg)

    def test_I1_write_layout_refuses_it_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.fkp")
            with self.assertRaises(InvariantError) as cm:
                write_layout(boxed(IN, OUT), path, catalog=CAT)
            self.assertIn("~iron/2", str(cm.exception))
            self.assertFalse(os.path.exists(path))

    def test_I1_every_piece_outside_is_named(self):
        lay = boxed(IN, OUT, OUT2)
        lay = lay._replace(covers=("power",))
        self.assertEqual(sorted(f.where for f in invariants(lay, CAT)), ["+power/1", "~iron/2"])

    def test_I1_a_piece_on_the_boxs_last_cell_is_inside(self):
        self.assertEqual(invariants(boxed(IN), CAT), ())

    def test_I1_an_entity_wider_than_one_cell_is_inside_only_whole(self):
        found = invariants(boxed(("~iron/s", "splitter", 0, 5, C.N, {"net": "iron"})), CAT)
        self.assertEqual([f.where for f in found], ["~iron/s"])

    def test_I1_a_layout_that_states_no_area_is_not_held_to_one(self):
        self.assertEqual(invariants(boxed(IN, OUT, area=None), CAT), ())

    def test_I1_a_shape_holds_its_cells_only(self):
        node = Node("s")
        base = Layout(name="s", node=node, nets=("iron",),
                      area=Cells([(0, 0), (1, 0), (2, 0)], node))
        lay = base.with_entities(add=[base.entity("~iron/1", BELT, 1, 0, C.E, {"net": "iron"}),
                                      base.entity("~iron/2", BELT, 1, 1, C.E, {"net": "iron"})])
        self.assertEqual([f.where for f in invariants(lay, CAT)], ["~iron/2"])


class TravelTest(unittest.TestCase):
    def test_L3_the_area_line_reads_back_and_the_text_is_canonical(self):
        text = dumps(boxed(IN), CAT)
        self.assertEqual(text.splitlines()[1], "area box 0,0,9,9")
        back = loads(text)
        self.assertEqual(back.area.tuple(back.node), (0, 0, 9, 9))
        self.assertEqual(dumps(back, CAT), text)

    def test_L3_a_shape_reads_back(self):
        node = Node("s")
        lay = Layout(name="s", node=node, area=Cells([(0, 0), (1, 0)], node))
        text = dumps(lay)
        self.assertIn("area cells 0,0 1,0", text)
        self.assertEqual(dumps(loads(text)), text)

    def test_I1_a_text_with_the_area_is_refused_on_writing_once_read(self):
        lay = loads(dumps(boxed(IN, OUT)))
        with self.assertRaises(InvariantError):
            dumps(lay, CAT)

    def test_G17_a_stand_in_keeps_the_files_area(self):
        root = Node("design")
        got = ops.stand_in(root, loads(dumps(boxed(IN))))
        self.assertEqual(got.area.in_(root).tuple(root), (0, 0, 9, 9))

    def test_G26_a_turned_layout_turns_its_area(self):
        t = ops.turned(boxed(IN), 1)
        self.assertEqual(t.area.in_(t.node).tuple(t.node), (-9, 0, 0, 9))
        self.assertEqual(invariants(t, CAT), ())

    def test_G17_a_layout_placed_under_a_prefix_does_not_take_its_area(self):
        into = Layout(name="big", node=Node("big"))
        got = ops.place_into(into, boxed(IN), 3, 3, 0, prefix="cell")
        self.assertIsNone(got.area)

    def test_M13_the_elaborated_layout_carries_the_designs_box(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "d.fk")
            with open(src, "w", encoding="utf-8") as f:
                f.write("box (0, 0) (5, 7)\n")
            design = elaborate(src)
        a = design.layout.area
        self.assertEqual(a.in_(design.root).tuple(design.root), (0, 0, 5, 7))


if __name__ == "__main__":
    unittest.main()
