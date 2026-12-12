"""Areas about an origin (no-size): one small test per promise.

- SPEC G3: a box is its first and last cells, in the cells of the thing it belongs to.
- SPEC G25: a module's, a plot's and a Literal's area is a box or a shape about the thing's origin
  cell, which may stand anywhere inside or outside it; no area is given as a width and height.
- SPEC G8: nothing past the parser holds a corner, or a width and height in place of a box.
"""
import os
import tempfile
import unittest

from fkcore import compose, elaborate as elabmod, expand, fkp, fragments, lang, layout, literal
from fkcore import surface, territory
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.frame import Frame

CAT = Catalog.load()

#: LANGUAGE.md's "Areas" examples: a box round the origin, and one wholly behind it in negative cells
TAIL = """
module Tail box (-11,-9) (0,0) {
  port fe_in : in  iron-plate      @(-8, -9, n)
  port g_out : out iron-gear-wheel @(0, -7, e)
  g = Assembler<recipe=iron-gear-wheel> @(-8, -6)
  net fe: fe_in -> g
  net gw: g -> g_out
}
module Hub box (-3,-3) (3,3) {
  port fe : in iron-plate @(-3, 0, w)
  a = Assembler<recipe=iron-gear-wheel> @(0, 0)
  net f: fe -> a
}
h   = Hub @(20, 20, rot 1)
t   = Tail @(-60, -40)
src = Chest<requester, item=iron-plate, rate=1/s> @(-68, -55)
box = Chest<provider> @(-52, -47)
net feed: src -> t.fe_in
net out: t.g_out -> box
"""


def flat_of(text):
    f = lang.parse(text, "t.fk")
    return elaborate(f, dict(f.modules), CAT)


class BoxTest(unittest.TestCase):
    """SPEC G3."""

    def test_a_box_is_its_first_and_last_cells_in_its_things_cells(self):
        mod = lang.parse("module M box (-2,1) (3,4) { }", "t.fk").modules["M"]
        self.assertEqual(mod.box, (-2, 1, 3, 4))
        f = Frame.from_box(*mod.box)
        self.assertEqual((f.area, min(f.tiles()), max(f.tiles())), (24, (-2, 1), (3, 4)))
        # the module's own cells: an instance placed at (10, 10) turned once covers them turned
        # about its origin, not a box of its columns and rows somewhere else
        flat = flat_of("module M box (-2,1) (3,4) { }\nm = M @(10, 10, rot 1)\n")
        lay, _notes = expand.expand_factory(flat, CAT)
        self.assertEqual(expand.frame_of(flat, lay, "m", CAT), (6, 8, 9, 13))
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse("module M box (3,0) (2,5) { }", "t.fk")      # the last before the first


class AreaAboutOriginTest(unittest.TestCase):
    """SPEC G25."""

    def test_a_modules_area_may_lie_wholly_behind_its_origin(self):
        flat = flat_of(TAIL)
        lay, notes = expand.expand_factory(flat, CAT)
        self.assertEqual(notes, [])
        self.assertEqual(flat.insts["t"].box, (-11, -9, 0, 0))
        self.assertEqual(expand.frame_of(flat, lay, "t", CAT), (-71, -49, -60, -40))
        self.assertEqual(lay.xy(lay.entities["t/g/m0"]), (-68, -46))   # its origin cell
        # a box round the origin turns in place: the hub's area stays on its cells
        self.assertEqual(expand.frame_of(flat, lay, "h", CAT), (17, 17, 23, 23))
        self.assertEqual(lay.box[:2], (-71, -55))                     # the factory reaches west

    def test_a_shape_may_have_vertices_behind_its_origin(self):
        mod = lang.parse("module L shape (-5,-5) (4,-5) (4,0) (0,0) (0,4) (-5,4) { }",
                         "t.fk").modules["L"]
        self.assertEqual(mod.box, (-5, -5, 4, 4))
        self.assertNotIn("bad-shape", [c.code for c in flat_of(
            "module L shape (-5,-5) (4,-5) (4,0) (0,0) (0,4) (-5,4) { }\nl = L @(0, 0)\n").checks])

    def test_a_plots_area_is_a_box_about_its_origin(self):
        sf = surface.loads("surface s\nplace a = a origin 80,80 rot 0 box -40,-40 39,39\n")
        p = sf.places["a"]
        self.assertEqual((p.x, p.y, p.area, p.box()), (80, 80, (-40, -40, 39, 39), (40, 40, 119, 119)))
        turned = fkp.Plot("a", 80, 80, 2, (-40, -40, 39, 39))
        self.assertEqual(turned.box(), (41, 41, 120, 120))
        # a factory standing behind its origin fits that plot
        fac = fkp.loads("fkp 2 factory a\nbox -40,-40 39,39\ne c/c0 wooden-chest -40,-40\n"
                        "inst c Literal origin 0,0 rot 0 sig -\n")
        s = compose.compose(fkp.loads("fkp 2 surface s\nplot a origin 80,80 rot 0 box -40,-40 39,39\n"),
                            {"a": fac}, CAT)
        self.assertEqual(s.problems, [])
        self.assertEqual((s.entities["s:a/c/c0"].x, s.entities["s:a/c/c0"].y), (40, 40))

    def test_a_literals_area_is_its_box_about_the_files_origin(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lit.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('[{"name": "wooden-chest", "x": -6.5, "y": -3.5}, '
                         '{"name": "iron-chest", "x": -2.5, "y": -1.5}]')
            ents, box = literal.import_entities(path, "lit", CAT)
            self.assertEqual(box, (-7, -4, -3, -2))                   # first and last cells
            self.assertEqual(sorted(e.xy(e.node) for e in ents), [(-7, -4), (-3, -2)])
            src = f'lit = Literal<file="{path.replace(chr(92), "/")}"> @(10, 10)\n'
            flat = elaborate(lang.parse(src, os.path.join(d, "t.fk")), {}, CAT)
            lay, _notes = expand.expand_factory(flat, CAT)
            self.assertEqual(lay.xy(lay.entities["lit/wooden-chest0"]), (3, 6))
            self.assertEqual(expand.frame_of(flat, lay, "lit", CAT), (3, 6, 7, 8))

    def test_no_area_is_written_as_a_width_and_height(self):
        for text, fix in (("module M size 24x10 { }", "write `box (0,0) (23,9)`"),
                          ("size 16x16\n", "write `box (0,0) (15,15)`"),
                          ("module M { }\nm = M @(1, 1) size 4x3\n", "write `box (0,0) (3,2)`")):
            with self.assertRaises(lang.FkSyntaxError) as cm:
                lang.parse(text, "t.fk")
            self.assertIn(fix, str(cm.exception))
        with self.assertRaises(fkp.FkpError) as cm:
            fkp.loads("fkp 2 surface s\nplot a origin 0,0 rot 1 size 20x10\n")
        self.assertIn("write box 0,0 9,19", str(cm.exception))       # turned: the factory's own
        with self.assertRaises(surface.SurfaceError) as cm:
            surface.loads("surface s\nplace a = a origin 0,0 rot 0 size 20x10\n")
        self.assertIn("box 0,0 19,9", str(cm.exception))


class NothingPastTheParserTest(unittest.TestCase):
    """SPEC G8."""

    def test_hints_stay_as_written_and_areas_are_boxes(self):
        flat = flat_of(TAIL)
        written = {"h": (20, 20, 1), "t": (-60, -40, 0), "t/g": (-8, -6, 0), "src": (-68, -55, 0)}
        for path, want in written.items():
            self.assertEqual(tuple(flat.insts[path].hints["at"]), want, path)
            self.assertEqual(set(flat.insts[path].hints) - {"at"}, set(), path)
        for path, inst in flat.insts.items():
            self.assertFalse(hasattr(inst, "size"), path)
        for key, port in flat.ports.items():
            self.assertFalse(hasattr(port, "size"), key)
            self.assertEqual(port.box, flat.insts[port.scope].box, key)
        frag = expand.fragment_of(flat, "t/g", CAT)[0]
        self.assertEqual((frag.box, frag.entities[0].cell), ((-1, -1, 1, 1), (0, 0)))
        lay, _notes = expand.expand_factory(flat, CAT)
        self.assertFalse(hasattr(lay, "size") or hasattr(lay, "low"))
        self.assertEqual((lay.insts["t/g"].x, lay.insts["t/g"].y), (-68, -46))   # its origin
        for cls in (lang.Module, lang.Inst, elabmod.Inst, elabmod.PortInst, fragments.Fragment,
                    fkp.Layout, fkp.Plot, surface.Place, territory.Seed):
            fields = getattr(cls, "__dataclass_fields__", {})
            self.assertFalse({"size", "low", "shift", "w", "h", "corner"} & set(fields), cls)

    def test_no_corner_function_is_left(self):
        gone = {lang: ("cell_hint", "hint_cell"),
                expand: ("corner_hint", "origin_hint", "corner_transform", "transform_hint",
                         "designer_hint", "origin_hints", "own_size"),
                elabmod: ("_shifted", "_shift_hint", "_machine_hint"),
                layout: ("hint_placement",), territory: ("corner_hint",),
                compose: ("frame_turn", "turn_cell", "unturn_cell", "turn_box", "turn_piece",
                          "plot_frame", "plot_transform")}
        for mod, names in gone.items():
            for name in names:
                self.assertFalse(hasattr(mod, name), f"{mod.__name__}.{name}")
        for name in ("at_corner", "corner", "frame"):
            self.assertFalse(hasattr(fkp.Plot, name), name)
            self.assertFalse(hasattr(surface.Place, name), name)
        for name in ("turn", "unturn", "from_size"):
            self.assertFalse(hasattr(Frame, name), name)


if __name__ == "__main__":
    unittest.main()
