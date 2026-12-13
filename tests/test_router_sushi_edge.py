"""A sushi net whose driver is an edge port of the design (N7, N10, J7).

A sushi net's rows are all asked 0 (N10). The crossing dropped an end of the module's own
boundary owed joining only, so the design's own edge port, the net's only driver, was dropped and
the router said "no driver end of the net could be placed" (corpus pass, repro_sushi_edge; the
same net from two chests routed). An end owed joining only is kept where the net has no other
end of its role.
"""
import unittest

from fk.router.result import FAILED
from tests._judgekit import asks, design, judge, route, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


SRC = '''
import Assembler from "machines.fk"
import Buffer from "buffer.fk"

box (0, 0) (15, 15)

port mix_in: in copper-plate, iron-gear-wheel @(3, 15, s)
port red: out automation-science-pack @(15, 8, e)

a1 = Assembler<recipe=automation-science-pack> @(8, 5)
a2 = Assembler<recipe=automation-science-pack> @(8, 10)
end = Buffer @(4, 1)

net mix limited "the hands onto the belt stop while end.read holds 100 of either item": mix_in -> a1.feed, a2.feed, end.fill
net packs: a1.take, a2.take -> red
'''


class SushiFromAnEdge(unittest.TestCase):

    def test_N10_J7_a_sushi_net_driven_from_the_designs_edge_port_is_routed(self):
        d = design(SRC, head=False)
        t = asks(d)
        r = route(d, standing(d), t)
        rec = {x.net: x for x in r.routes}["mix"]
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        j = judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)
        # the belt starts at the edge port's inside cell
        node = r.layout.node
        cells = {e.piece.xy(node) for e in r.layout.route_of("mix")}
        self.assertIn((3, 15), cells)


if __name__ == "__main__":
    unittest.main()
