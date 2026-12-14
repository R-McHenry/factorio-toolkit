"""Feeds from a design's west edge round a boxed module to its south ports (M16, pass 56).

bay-efbay and bay-pubay as written were short at round 5 after pass 55: the south copy's west
feeds could not reach their ports. Here four feeds from the design's west edge, each to a port
on the module's south edge, the ports in an order that makes them cross. The cause was the
search's bounds: a stand-in on a port's far cell used to widen the box of the call, and a
connector stands on nothing; the cells either side of every connector now count in the bounds
(``ground.pose``). No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

SRC = '''
module C box (0, 0) (40, 20) {
  d0 = Dst<item=coal> @(36, 10)
  d1 = Dst<item=copper-ore> @(20, 10)
  d2 = Dst<item=iron-ore> @(3, 10)
  d3 = Dst<item=stone> @(10, 10)
  port a0: in coal @(36, 20, s)
  port a1: in copper-ore @(20, 20, s)
  port a2: in iron-ore @(3, 20, s)
  port a3: in stone @(10, 20, s)
  net m0: a0 -> d0.fill
  net m1: a1 -> d1.fill
  net m2: a2 -> d2.fill
  net m3: a3 -> d3.fill
}
box (0, 0) (50, 34)
port s0: in coal @(0, 4, w) rate=5/s
port s1: in copper-ore @(0, 6, w) rate=5/s
port s2: in iron-ore @(0, 8, w) rate=5/s
port s3: in stone @(0, 10, w) rate=5/s
c = C @(4, 1)
net n0: s0 -> c.a0
net n1: s1 -> c.a1
net n2: s2 -> c.a2
net n3: s3 -> c.a3
'''


def setUpModule():
    force.force("all")


def tearDownModule():
    force.clear()


class Corridor(unittest.TestCase):

    def test_M16_feeds_round_a_box_to_its_south_ports_route(self):
        d = design(SRC)
        t = asks(d)
        o = ROUNDS[4]
        r = route(d, None, t, options=o)
        j = judge(d, r.layout, t, routed=r, options=o)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
