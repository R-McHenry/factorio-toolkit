"""Two nets driven from one edge port's two lanes each start on their own lane (J1, F1).

The judge's trace once seeded every node of a driver's end with every item of the end, so a lane
pair driven from one edge port read both items on both lanes: four lane leaks on a route that
keeps each item on its lane (corpus pass 10, repro_hand_o). The pair is now two ports, ``fe_eg,
cu_eg: in iron-plate | copper-plate``, and two nets; each port stands on its own lane, so each
net's label starts there alone.
"""
import unittest

from fk.judge import lanes as lanesmod
from fk.judge import leaks as leaksmod
from tests._judgekit import asks, codes, design, judge, lay, route, standing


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
  port fill: in iron-plate, copper-plate @cells (0, 0)
}
port fe_eg, cu_eg: in iron-plate | copper-plate @(4, 6, s)
t = Two @(4, 1)
net fe: fe_eg rate=0.5/s -> t.fill
net cu: cu_eg rate=0.5/s -> t.fill
'''

#: by hand: the port's belt runs north from the edge cell (4, 6) to (4, 3), iron on its left (west)
#: lane and copper on its right; one hand at (4, 2) takes both into the chest at (4, 1)
HAND = ([f"~fe/b{y} transport-belt 4,{y} N net=fe|cu" for y in range(6, 2, -1)]
        + ["~fe/i inserter 4,2 S net=fe+cu"])


class PairSeed(unittest.TestCase):

    def setUp(self):
        self.d = design(SRC)
        self.t = asks(self.d)
        self.r = route(self.d, table=self.t)

    def test_J1_F1_two_nets_from_one_edge_ports_lanes_read_no_leak(self):
        j = judge(self.d, self.r.layout, self.t)
        self.assertFalse(codes(j, "leak"), [f.msg for f in codes(j, "leak")])
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])

    def test_J1_F1_each_lane_of_the_port_belt_is_seeded_with_its_own_net(self):
        from fk.judge import carriers as carriersmod
        from fk.judge import flat as flatmod
        from tests._judgekit import cat
        layout = lay(standing(self.d), HAND)
        self.assertTrue(judge(self.d, layout, self.t).verdict.complete)
        flat = flatmod.flatten(self.d, layout, self.t)
        lg = lanesmod.build(carriersmod.graph(flat.layout, cat()), cat(), flat)
        have = leaksmod.trace(lg, flat)[0]
        for net, port, lane in (("fe", ".fe_eg", "L"), ("cu", ".cu_eg", "R")):
            fn = flat.net(net)
            drv = next(c for c in fn.connections if c.port == port)
            self.assertEqual(drv.lane, lane)
            nodes = lanesmod.nodes_of(lg, drv)
            self.assertTrue(nodes, port)
            for nid in nodes:
                self.assertEqual(nid[1], lane, nid)
                self.assertEqual(set(have.get(nid, ())) & {"fe", "cu"}, {fn.net}, nid)


if __name__ == "__main__":
    unittest.main()
