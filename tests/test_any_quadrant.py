"""Frames in any quadrant (ISOTROPY-AUDIT migration step 3): one small test per promise.

- A ``box (x0,y0) (x1,y1)`` module is sealed around its origin at every rot, its inside where
  ``flat.tree`` puts it, and ``@w2`` counts from the box's own corner.
- A ``shape`` with corners behind the origin is a frame, not a ``bad-shape``.
- ``fk layout --write`` writes a box module's hints as the designer wrote them.
- A factory reaches behind its origin: ``Layout.low``, the ``box`` line, no invariant broken.
- A plot turns its factory about its origin cell, whatever the factory's size.
"""
import itertools
import unittest

from fkcore import compose, expand, fkp, lang, layout
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()


def flat_of(src):
    f = lang.parse(src, "<t>")
    return elaborate(f, dict(f.modules), CAT)


BOX = """
module M box (-4,-3) (3,2) {
  port p_in : in iron-plate @(-4, -1, w)
  c = Chest<provider> @(-3, -2)
  d = Chest<provider> @(2, 1)
  net p: p_in -> c, d
}
m = M @(20, 20, rot ROT)
"""


class BoxModuleTest(unittest.TestCase):
    def test_a_box_seals_round_the_origin_at_every_rot(self):
        for rot in range(4):
            flat = flat_of(BOX.replace("ROT", str(rot)))
            lay, _notes = expand.expand_factory(flat, CAT)
            want = flat.tree.find("m").box(-4, -3, 3, 2).in_(flat.tree).tuple(flat.tree)
            self.assertEqual(expand.frame_shape_of(flat, lay, "m", CAT).box, want, f"rot {rot}")
            for k in ("c", "d"):
                e = lay.entities[f"m/{k}/c0"]
                cell = flat.tree.find(f"m/{k}").cell(0, 0).in_(flat.tree)
                self.assertEqual(lay.xy(e), cell.xy(flat.tree))
            self.assertNotIn("bad-shape", [c.code for c in flat.checks])

    def test_a_port_counts_from_the_box_corner(self):
        flat = flat_of(BOX.replace("ROT", "0"))
        lay, _notes = expand.expand_factory(flat, CAT)
        edge = expand.port_edges(flat, lay, CAT)["m/p_in"]
        self.assertEqual((edge.inside, edge.outside), ((16, 19), (15, 19)))   # x -4, y -3 + 2


class ShapeBehindTest(unittest.TestCase):
    def test_a_shape_behind_the_origin_is_a_frame(self):
        flat = flat_of("""
module L shape (-6,-4) (1,-4) (1,1) (-6,1) {
  c = Chest<provider> @(-5, -3)
}
l = L @(30, 30)
""")
        lay, _notes = expand.expand_factory(flat, CAT)
        self.assertNotIn("bad-shape", [c.code for c in flat.checks])
        self.assertEqual(expand.frame_shape_of(flat, lay, "l", CAT).box, (24, 26, 31, 31))
        self.assertEqual(lay.xy(lay.entities["l/c/c0"]), (25, 27))


class WrittenHintTest(unittest.TestCase):
    def test_layout_writes_the_designers_hints(self):
        for rot in range(4):
            flat = flat_of(BOX.replace("ROT", str(rot)))
            for path in ("m", "m/c", "m/d"):
                inst = flat.insts[path]
                laid = inst.hints.get("origin") or inst.hints["at"]
                self.assertEqual(expand.designer_hint(flat, path, laid)[:2],
                                 tuple(inst.hints["written"][:2]), f"{path} rot {rot}")
            corner = flat.insts["m"].hints["at"]
            at = layout.hint_placement(corner, expand._own_frame(flat, "m", CAT, {}))
            self.assertEqual(layout.spec_hint(flat, CAT, "m", at), (20, 20, rot))


class FactoryExtentTest(unittest.TestCase):
    SRC = """
c = Chest<provider> @(-5, -7)
d = Chest<provider> @(3, 2)
"""

    def test_a_factory_reaches_behind_its_origin(self):
        lay, _notes = expand.expand_factory(flat_of(self.SRC), CAT)
        self.assertEqual(fkp.extent(lay), (-5, -7, 3, 2))
        self.assertEqual(fkp.invariants(lay, CAT), [])
        text = fkp.dumps(lay)
        self.assertIn("\nbox -5,-7 3,2\n", text)
        self.assertEqual(fkp.loads(text).extent(), (-5, -7, 3, 2))

    def test_a_frame_from_the_origin_is_written_as_before(self):
        lay, _notes = expand.expand_factory(flat_of("d = Chest<provider> @(3, 2)"), CAT)
        self.assertIn("\nsize 4x3\n", fkp.dumps(lay))


class PlotFrameTest(unittest.TestCase):
    def test_a_plot_turns_its_factory_about_its_origin(self):
        surface = fkp.loads("fkp 2 surface s\nplot f origin 119,50 rot 1 size 20x30\n")
        for size in ("3x2", "9x5"):          # the factory's size moves nothing
            fac = fkp.loads(f"fkp 2 factory f\nsize {size}\ne c/c0 wooden-chest 0,0\n")
            s = compose.compose(surface, {"f": fac}, CAT)
            e = s.entities["s:f/c/c0"]
            self.assertEqual((e.x, e.y), (119, 50), size)     # (0, 0) stands on the origin
        self.assertEqual(surface.plots["f"].box(), (100, 50, 119, 79))


if __name__ == "__main__":
    unittest.main()
