"""tools/isotropy.py, the isotropy audit's harness (assessment-20261208/ISOTROPY-AUDIT.md): its
source rewrites and its undo are right, and a design the toolkit turns cleanly reads as the same
at every rot. It tests the harness, not the toolkit: a toolkit anisotropy is the harness's
finding, not this test's failure."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import isotropy  # noqa: E402

SRC = """import X from "cells.fk"
kind K = Machine<entity=chemical-plant, recipe=plastic-bar>
copper = Chest<requester, item=copper-plate, rate=1/s> @(2, 12)
module M box (0,0) (3,3) {
  a = Assembler<recipe=iron-gear-wheel> @(0, 0, rot 1)
}
m = M @(3, -4, rot 1)
net n: copper -> m
power main: cover all
"""


class IsotropyToolTest(unittest.TestCase):
    def test_wrap_keeps_the_top_level_statements_outside(self):
        text = isotropy.wrap_source(SRC, (100, 100), 3)
        head, wrapped = text.split("module IsoWrap {")
        for line in ("import X", "kind K", "module M box (0,0) (3,3)", "power main"):
            self.assertIn(line, head)
        for line in ("copper = Chest", "m = M @(3, -4, rot 1)", "net n:"):
            self.assertIn(line, wrapped)
        self.assertTrue(text.rstrip().endswith("iso = IsoWrap @(100, 100, rot 3)"))

    def test_source_turns_top_level_hints_only(self):
        text = isotropy.turn_source(SRC, (100, 100), 1)
        self.assertIn("copper = Chest<requester, item=copper-plate, rate=1/s> @(88, 102, rot 1)",
                      text)
        self.assertIn("m = M @(104, 103, rot 2)", text)
        self.assertIn("a = Assembler<recipe=iron-gear-wheel> @(0, 0, rot 1)", text)

    def test_undo_inverts_the_turn(self):
        from fkcore.catalog import Catalog
        cat = Catalog.load()
        for rot in range(4):
            u = isotropy.Undo((100, 100), rot, (100, 100))
            for x, y in ((103, 102), (90, 117), (100, 100)):          # about cell (100, 100)
                tx, ty = isotropy.turn_pt(x - 100, y - 100, rot)
                self.assertEqual(u.tile((tx + 100, ty + 100)), (x, y))
            self.assertEqual(u.tile(tuple(v + 100 for v in isotropy.turn_pt(3, -2, rot))),
                             (103, 98))
            self.assertEqual(u.tile((100, 100)), (100, 100))
            self.assertEqual(u.dir((4 + 4 * rot) % 16), 4)
            # a box, its first and last cells
            ax, ay = isotropy.turn_pt(0, 0, rot)
            bx, by = isotropy.turn_pt(3, 1, rot)
            turned = (min(ax, bx) + 100, min(ay, by) + 100, max(ax, bx) + 100,
                      max(ay, by) + 100)
            self.assertEqual(u.box(turned), (100, 100, 103, 101))
            # an uneven entity (a 3x2 boiler, facing E at rot 0) turned with its build
            ox, oy = isotropy.turn_pt(2, 1, rot)
            self.assertEqual(u.entity(cat, "boiler", (ox + 100, oy + 100), (4 + 4 * rot) % 16),
                             ((102, 101), 4))

    def test_a_clean_design_reads_the_same_at_rot_2(self):
        _ok, results, builds = isotropy.run_design(
            os.path.join(isotropy.EX, "gears.fk"), rots=(0, 2), echo=lambda _l: None)
        self.assertIsNone(builds[0].error)
        parts = results["rot 2 at 100,100"]
        for part in ("entities", "boxes", "ports", "judge", "rates", "checks"):
            self.assertEqual(parts[part][0], "same", (part, parts[part]))
        self.assertIn(parts["routes"][0], ("same", "equal cost"))


if __name__ == "__main__":
    unittest.main()
