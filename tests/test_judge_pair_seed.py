"""An edge-port driver written `in a | b` puts each item on its own lane (J1, F1).

The judge's item trace seeded every node of a driver's end with every item of the end, so a lane
pair driven from one edge port read both items on both lanes: four lane leaks on a route that
keeps each item on its lane (corpus pass 10, repro_hand_o).
"""
import unittest

from fk.judge import lanes as lanesmod
from fk.judge import leaks as leaksmod
from tests._judgekit import asks, codes, design, judge, route


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


SRC = '''
box (0, 0) (8, 6)
module Two box (0, 0) (0, 0) {
  c = Chest<entity=iron-chest> @(0, 0)
  port fill: in iron-plate | copper-plate @cells (0, 0)
}
port eg: in iron-plate | copper-plate @(4, 6, s) rate=1/s
t = Two @(4, 1)
net pair: eg -> t.fill
'''


class PairSeed(unittest.TestCase):

    def setUp(self):
        self.d = design(SRC)
        self.t = asks(self.d)
        self.r = route(self.d, table=self.t)

    def test_J1_F1_a_lane_pair_from_one_edge_port_reads_no_lane_leak(self):
        j = judge(self.d, self.r.layout, self.t)
        self.assertFalse(codes(j, "leak"), [f.msg for f in codes(j, "leak")])
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_J1_F1_each_lane_of_the_port_belt_is_seeded_with_its_own_item(self):
        from fk.judge import carriers as carriersmod
        from fk.judge import flat as flatmod
        from tests._judgekit import cat
        flat = flatmod.flatten(self.d, self.r.layout, self.t)
        lg = lanesmod.build(carriersmod.graph(flat.layout, cat()), cat(), flat)
        fn = next(f for f in flat.nets if any(c.port.endswith("eg") for c in f.connections))
        drv = next(c for c in fn.connections if c.port.endswith("eg"))
        have = leaksmod.trace_items(lg, flat)
        lane_nodes = [nid for nid in lanesmod.nodes_of(lg, drv) if nid[1] in ("L", "R")]
        self.assertTrue(lane_nodes)
        for nid in lane_nodes:
            want = fn.lanes[nid[1]]
            self.assertEqual(set(have.get(nid, ())) & {"iron-plate", "copper-plate"}, set(want),
                             nid)


if __name__ == "__main__":
    unittest.main()
