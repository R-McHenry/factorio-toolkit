"""A net is judged on all of it, not on its outermost ends alone (J1, J5): a loop has no ends, and a stretch
between belts the player drew can be missing while every end is served. What the judge owns to, the router
lays (R1, S3). No game."""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from fk.judge import bare
from fk.judge.flat import flatten
from tests._judgekit import asks, cat, codes, design, judge, route, standing

FILES = {"endr.ent": "transport-belt 0,1 N\ntransport-belt 0,0 W\n",
         "endl.ent": "transport-belt 0,0 S\ntransport-belt 0,1 E\n",
         "mid.ent": "transport-belt 1,0 W\ntransport-belt 0,0 S\ntransport-belt 0,1 E\ntransport-belt 1,1 E\n"
                    "transport-belt 0,3 E\ntransport-belt 1,3 E\n"}
ENDS = '''
module EndR box (0, 0) (0, 1) {
  c = Literal<file="endr.ent"> @(0, 0)
  port i: in iron-plate @(0, 1, w)
  port o: out iron-plate @(0, 0, w)
  net n: i -> o
}
module EndL box (0, 0) (0, 1) {
  c = Literal<file="endl.ent"> @(0, 0)
  port i: in iron-plate @(0, 0, e)
  port o: out iron-plate @(0, 1, e)
  net n: i -> o
}
box (0, 0) (9, 1)
'''
RING = ENDS + '''
l = EndL @(0, 0)
r = EndR @(9, 0)
net a: l.o -> r.i
net b: r.o -> l.i
'''
OPEN = ENDS + '''
port feed: in iron-plate @(0, 1, w)
port back: out iron-plate @(0, 0, w)
r = EndR @(9, 0)
net a: feed -> r.i
net b: r.o -> back
'''
# a road straight through m, and a side road that leaves m and comes back to it
SIDE = ENDS.replace("box (0, 0) (9, 1)", "box (0, 0) (9, 3)") + '''
module Mid box (0, 0) (1, 3) {
  c = Literal<file="mid.ent"> @(0, 0)
  port i: in iron-plate @(0, 3, w)
  port o: out iron-plate @(1, 3, e)
  port po: out iron-plate @(1, 1, e)
  port pi: in iron-plate @(1, 0, e)
  net n: i, pi -> o, po
}
port feed: in iron-plate @(0, 3, w)
port take: out iron-plate @(9, 3, e)
m = Mid @(0, 0)
r = EndR @(9, 0)
net a: feed -> m.i
net p: m.po -> r.i
net q: r.o -> m.pi
net z: m.o -> take
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


class BarePorts(unittest.TestCase):

    def test_J1_a_loop_with_nothing_laid_is_short(self):
        d = design(RING, FILES)
        got = judge(d, standing(d), asks(d))
        self.assertFalse(got.verdict.complete)
        self.assertEqual(got.verdict.unresolved, 1)
        self.assertEqual(len(codes(got, "port-bare")), 1, got.findings)

    def test_J1_S2_the_router_lays_a_loop(self):
        d = design(RING, FILES)
        t, o = asks(d), ROUNDS[1]
        r = route(d, None, t, options=o)
        self.assertEqual(len([k for k in r.layout.entities if k.startswith("~")]), 16, r.lines)
        got = judge(d, r.layout, t, routed=r, options=o)
        self.assertTrue(got.verdict.complete, got.findings)
        self.assertEqual(codes(got, "port-bare"), [])

    def test_J1_J7_a_side_road_is_owed_and_a_way_through_is_not_asked(self):
        """A loop hung on a road that is served without it is owed. A stretch between the ends is the ends' own to
        show: a belt that reaches the taker without crossing at the port is no gap (J7)."""
        d = design(SIDE, FILES)
        fn = flatten(d, standing(d), asks(d)).nets[0]
        self.assertEqual({p for p in fn.parts if not bare._shown(d, fn, p)}, {"p", "q", "r/n"})
        lay = standing(d)
        self.assertEqual({p for p, _c in bare.bare(d, lay, cat(), fn)}, {"m.po", "m.pi", "r.i", "r.o"})

    def test_N1_S3_an_open_end_with_nothing_at_it_is_routed(self):
        d = design(OPEN, FILES)
        t, o = asks(d), ROUNDS[1]
        r = route(d, None, t, options=o)
        self.assertEqual(len([k for k in r.layout.entities if k.startswith("~")]), 18, r.lines)
        self.assertTrue(judge(d, r.layout, t, routed=r, options=o).verdict.complete, r.lines)


if __name__ == "__main__":
    unittest.main()
