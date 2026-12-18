"""The router stays inside a stated box (I1, M13, M14): no route piece of a net is placed outside
the area of the module the net is written in, the design's own box for a net of the top level.

Repro (corpus pass, bay-yelbay): a lane pair from two edge ports of the design's east edge onto a
cell's belt; the router placed its pieces in the column just outside the box, beside the ports,
where the outside connection (and the oracle's stand-in) stands, and the judge said complete.
"""
import unittest

from tests._judgekit import asks, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


CELL = """$belt 3,3 N
$belt 3,2 N
$belt 3,1 N
$belt 3,0 N
feed: inserter 4,2 W
"""
CRAFTER = "m: $entity 0,0 recipe=$recipe\n"

SRC = '''
box (0, 0) (12, 12)

module Crafter<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="crafter.ent", entity=assembling-machine-2, recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
}
module Cell box (0, 0) (7, 3) {
  c = Literal<file="cell.ent", belt=transport-belt> @(0, 0)
  u = Crafter<recipe=electronic-circuit> @(6, 1)
  port a_in, b_in: in iron-plate | copper-cable @(3, 3, s)
  net xa: a_in -> u.feed
  net xb: b_in -> u.feed
}

port a: in iron-plate @(12, 4, e) rate=1/s
port b: in copper-cable @(12, 8, e) rate=1/s
k = Cell @(0, 0)
net na: a -> k.a_in
net nb: b -> k.b_in
'''


class Box(unittest.TestCase):

    def test_I1_M13_no_route_piece_outside_the_designs_box(self):
        from fk.corpus.rounds import ROUNDS
        d = design(SRC, files={"cell.ent": CELL, "crafter.ent": CRAFTER}, head=False)
        t = asks(d)
        st = standing(d)
        for options in ROUNDS:
            r = route(d, st, t, options=options)
            node = r.layout.node
            out = [(k, e.piece.xy(node)) for k, e in r.layout.entities.items()
                   if k.startswith("~") and not all(0 <= v <= 12 for v in e.piece.xy(node))]
            self.assertEqual(out, [], "route pieces outside the box (0, 0) (12, 12)")
            j = judge(d, r.layout, t, routed=r, options=options)
            if j.verdict.complete:
                break
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
