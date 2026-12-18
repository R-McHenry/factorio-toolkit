"""A design and its mirror judge alike (G26, A4; pass 56).

A chest at the top feeding a chest inside a boxed module, the net's figure written on the top net
(so on its driver; the consumer inside states none), judged "short, 0/s" though the route was placed
whole, while the mirror (a chest inside giving to a chest at the top, the figure on the consumer)
judged complete: a consumer owed no figure was no sink of the net's together test, while a driver
owed none gives without limit. Where no consumer states a figure, the consumers take what comes.
The same design turned half round judges the same. No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

IN = '''
module Outer box (0, 0) (6, 4) {
  d = Dst<item=iron-plate> @(4, 2)
  port p: in iron-plate @(0, 2, w)
  net m: p -> d.fill
}
box (0, 0) (16, 10)
src = Src<item=iron-plate> @(1, 4)
o = Outer @(6, 2)
net top: src.take -> o.p rate=1/s
'''

# the same, turned half round about the design's box
IN_TURNED = '''
module Outer box (0, 0) (6, 4) {
  d = Dst<item=iron-plate> @(2, 2)
  port p: in iron-plate @(6, 2, e)
  net m: p -> d.fill
}
box (0, 0) (16, 10)
src = Src<item=iron-plate> @(15, 6)
o = Outer @(4, 4)
net top: src.take -> o.p rate=1/s
'''

OUT = '''
module Outer box (0, 0) (6, 4) {
  d = Src<item=iron-plate> @(4, 2)
  port p: out iron-plate @(0, 2, w)
  net m: d.take -> p
}
box (0, 0) (16, 10)
dst = Dst<item=iron-plate> @(1, 4)
o = Outer @(6, 2)
net top: o.p -> dst.fill rate=1/s
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class Mirror(unittest.TestCase):

    def verdict(self, src):
        d = design(src)
        t = asks(d)
        o = ROUNDS[0]
        r = route(d, None, t, options=o)
        return judge(d, r.layout, t, routed=r, options=o)

    def test_G26_A4_a_consumer_inside_owed_no_figure_takes_what_comes(self):
        for src in (IN, IN_TURNED, OUT):
            j = self.verdict(src)
            self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
