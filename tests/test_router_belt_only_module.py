"""A module that holds only belts is a module, not ground (M14): its nets are laid inside its box, none of them
outside, and a net written outside places nothing inside. No game."""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

LONE = '''
module Bend<before=4, after=4> box (0, 0) ($before, $after) {
  port a: in iron-plate @(0, 0, w)
  port b: out iron-plate @($before, $after, s)
  net n: a -> b
}
box (-4, -4) (20, 20)
src = Src<item=iron-plate> @(-3, 0)
m = Bend<before=%d, after=%d> @(0, 0)
dst = Dst<item=iron-plate> @(%d, %d)
net p: src.take -> m.a rate=2/s
net q: m.b -> dst.fill rate=2/s
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class BeltOnly(unittest.TestCase):

    def test_M14_a_belt_only_module_is_laid_inside_its_box(self):
        for w, h in ((3, 2), (9, 6)):
            d = design(LONE % (w, h, w, h + 4))
            t, o = asks(d), ROUNDS[1]
            r = route(d, None, t, options=o)
            lay = r.layout
            inside = [lay.xy(e) for k, e in lay.entities.items() if k.startswith("~")
                      and 0 <= lay.xy(e)[0] <= w and 0 <= lay.xy(e)[1] <= h]
            self.assertEqual(len(inside), w + h + 1, sorted(inside))      # the bend, and nothing else
            self.assertTrue(judge(d, lay, t, routed=r, options=o).verdict.complete, r.lines)


if __name__ == "__main__":
    unittest.main()
