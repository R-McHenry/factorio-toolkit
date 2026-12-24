"""The routes of a Stack's cell, laid once and placed at every copy, are kept by the top-level route (B9, S2): the cells meet each
other face to face, so nothing is laid between them and nothing in them is laid again."""
import dataclasses
import os
import tempfile
import unittest

from fk import force
from fk.api import Effort, Options, Scoped, judge
from fk.layout.record import owner_kind
from fk.router import problem
from scripts.hierarchy import route_hierarchy

TEXT = '''
import Assembler from "machines.fk"
module Cell box (-1, -3) (1, 3) {
  m = Assembler<entity=assembling-machine-1, recipe=iron-gear-wheel> @(0, 0)
  port i_in: in iron-plate @(-1, -3, w)
  port i_out: out iron-plate @(1, -3, e)
  port g_in: in iron-gear-wheel @(-1, 3, w)
  port g_out: out iron-gear-wheel @(1, 3, e)
  net i: i_in -> i_out, m.feed
  net g: g_in, m.take -> g_out
}
module Rows<n = 3> box (0, 0) (3 * $n + 3, 13) {
  port i: in iron-plate @(0, 0, w)
  port g: out iron-gear-wheel @(0, 7, w)
  a = Stack<cell=Cell, n=$n> @(2, 3)
  b = Stack<cell=Cell, n=$n> @(3 * $n - 1, 10, rot 2)
  net i: i -> a[0].i_in
  net i2: a[-1].i_out -> b[0].i_in
  net g2: a[-1].g_out -> b[0].g_in
  net g: b[-1].g_out -> g
}
'''


class KeptCells(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        force.force("all")
        seen, was = [], problem._kept_inside

        def spy(cands, gs, out):
            got = was(cands, gs, out)
            seen.append((len(cands), len(got)))
            return got
        problem._kept_inside = spy
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "rows.fk")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(TEXT)
                off = frozenset({(1, 1)})                       # of the top level alone: the cell has its own frame
                cls.h = route_hierarchy(path, module="Rows", options=Options(effort=Scoped(Effort(ground=True, lanes=True)), keep_off=off))
        finally:
            problem._kept_inside = was
        cls.kept = seen[-1]
        cls.j = judge(cls.h.design, cls.h.routed.layout, cls.h.table, routed=cls.h.routed)

    @classmethod
    def tearDownClass(cls):
        force.clear()

    def test_B9_one_kind_laid_for_every_copy(self):
        self.assertEqual((len(self.h.alone), len(self.h.copies)), (1, 6))
        self.assertTrue(self.j.verdict.complete, [f.msg for f in self.j.findings if not f.warning])

    def test_S2_every_part_inside_a_cell_is_kept(self):
        self.assertEqual(self.kept, (12, 12))                   # two nets in each of six cells

    def test_B9_the_pieces_of_a_copy_are_the_ones_laid_alone(self):
        alone = next(iter(self.h.alone.values())).layout
        want = sorted((e.name, *alone.xy(e)) for e in alone.entities.values() if owner_kind(e.owner) == "net")
        lay = self.h.routed.layout
        got = sorted((e.name, x - 2, y - 3) for e in lay.entities.values() for x, y in [lay.xy(e)]
                     if owner_kind(e.owner) == "net" and 1 <= x <= 3 and 0 <= y <= 6)
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
