"""A boxed module whose own belts carry its net from port to port gets nothing placed for it,
where the piece at a port is a splitter (M14). The outside parts end at the ports' edges. No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

SRC = '''
module Cell box (0, 0) (3, 1) {
  k = Literal<file="cell.ent"> @(0, 0)
  port i: in iron-plate @(0, 1, w)
  port o: out iron-plate @(3, 1, e)
  net n: i -> o
}
box (0, 0) (16, 6)
src = Src<item=iron-plate> @(1, 3)
dst = Dst<item=iron-plate> @(14, 3)
c = Cell @(6, 2)
net a: src.take -> c.i rate=1/s
net b: c.o -> dst.fill rate=1/s
'''

FILES = {"cell.ent": "s: splitter 0,1 E\nb: transport-belt 1,1 E\nc: transport-belt 2,1 E\n"
                     "t: splitter 3,1 E\n"}


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class SplitterAtAPort(unittest.TestCase):

    def test_M14_the_module_carries_its_net_and_nothing_is_placed_in_it(self):
        d = design(SRC, files=FILES)
        o = ROUNDS[0]
        r = route(d, None, asks(d), options=o)
        j = judge(d, r.layout, asks(d), routed=r, options=o)
        self.assertTrue(j.verdict.complete, (j.lines, r.lines))
        inside = [k for k, e in r.layout.entities.items() if str(e.owner).startswith("~")
                  and 6 <= r.layout.xy(e)[0] <= 9 and 2 <= r.layout.xy(e)[1] <= 3]
        self.assertEqual(inside, [], r.lines)


if __name__ == "__main__":
    unittest.main()
