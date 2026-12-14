"""A module with a box is reached only across its boundary (M16, M14; pass 44, the owner).

The owner: "When a module has a box the ports have to be on the edge of it to be reachable".
An edge port of a module that states an area whose edge is not on that area's boundary is a
finding (``port-off-edge``) naming the module kind, the port and its cell and side; it stops
nothing. A module with no stated area, a cells port, and a port on the boundary are not. Also
``seed`` takes a piece two nets share (S4, H4; trial 42 A1). No game.
"""
import unittest

from tests._judgekit import design

SRC = '''
module Box box (0, 0) (4, 2) {
  s = Src<item=iron-plate> @(1, 1)
  port good: out iron-plate @(4, 1, e)
  port bad: out iron-plate @(2, 1, e)
  port cell: out iron-plate @cells (1, 1)
  net a: s.take -> good
}
module Open {
  s = Src<item=iron-plate> @(1, 1)
  port inner: out iron-plate @(2, 1, e)
}
m = Box @(0, 0)
n = Box @(0, 5, rot 2)
o = Open @(10, 0)
'''


class PortEdge(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SRC)
        cls.found = [f for f in cls.d.findings if f.code == "port-off-edge"]

    def test_M16_a_port_inside_the_box_is_a_finding_once_per_kind(self):
        self.assertEqual([f.where for f in self.found], ["Box.bad"], self.found)
        f = self.found[0]
        self.assertIn("2,1", f.msg)
        self.assertIn("cannot be reached from outside", f.msg)
        self.assertTrue(f.warning)

    def test_M16_no_area_a_cells_port_and_a_boundary_port_are_not(self):
        wheres = {f.where for f in self.found}
        self.assertNotIn("Box.good", wheres)
        self.assertNotIn("Box.cell", wheres)
        self.assertNotIn("Open.inner", wheres)


class SeedPair(unittest.TestCase):

    def test_S4_H4_seed_takes_a_lane_pair_piece_under_both_nets(self):
        from fk.design.edit import seed
        from fk.layout.record import Layout
        from fk.router.standing import apply_seeds
        d = design('''
box (0, 0) (6, 1)
port a, b: in iron-plate | copper-plate @(0, 0, w)
port x, y: out iron-plate | copper-plate @(6, 0, e)
net fe: a -> x
net cu: b -> y
''')
        e = d.layout.entity("p", "transport-belt", 1, 0, 1, {})
        d2 = seed(d, "fe|cu", [e])
        self.assertEqual(d2.seeds[-1].net, "fe|cu")
        lay, _f = apply_seeds(d2.layout, d2)
        got = [x for x in lay.entities.values() if x.attr("seed")]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].owner, "~fe|cu")
        self.assertEqual(got[0].attr("net"), "fe|cu")
        self.assertTrue(lay.route_of("fe") and lay.route_of("cu"))
        del Layout


if __name__ == "__main__":
    unittest.main()
