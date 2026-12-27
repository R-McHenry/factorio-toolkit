"""Cells to stay off where a net's own end is (Z5), and the port cells of nets a call leaves
alone (S6).

A search leaves a net's own end cells open to it, so a kept-off cell just outside an edge port
was built on and the design judged complete. A net not in a call held none of its port cells,
and another net's route ran through them.
"""
import unittest

from fk.router import Options, plan_routes
from fk.router.options import Obstacles
from fk.router.result import FAILED, ROUTED
from tests._judgekit import asks, cat, design, judge, piece, route, standing
from tests.test_router_calls import EDGES


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


FLUID = '''
module FIn box (0, 0) (0, 0) {
  port out: out water @(0, 0, e)
}
module FOut box (0, 0) (0, 0) {
  port feed: in water @(0, 0, w)
}
a = FIn @(0, 0)
b = FOut @(8, 0)
net n: a.out rate=10/s -> b.feed rate=10/s
'''

TWO = '''
box (0, 0) (10, 8)
port s: in steel-plate @(0, 0, n) rate=1/s
port t: out steel-plate @(0, 8, s) rate=1/s
port c: in coal @(0, 4, w) rate=1/s
port d: out coal @(10, 4, e) rate=1/s
net steel: s -> t
net coal: c -> d
'''

PORTS = '''
box (0, 0) (10, 4)
port s: in iron-plate @(0, 1, w) rate=1/s
port o: out iron-plate @(10, 1, e) rate=1/s
net n: s -> o
'''


def built_on(layout, cells):
    return sorted(k for k, e in layout.entities.items() if set(layout.cells(cat(), e)) & set(cells))


class KeptOffEnds(unittest.TestCase):
    def refused(self, src, options, cell, port, net="n"):
        d = design(src)
        r = route(d, options=options)
        self.assertEqual(built_on(r.layout, {cell}), [])
        self.assertEqual(r.of(net).state, FAILED)
        said = r.of(net).reason
        self.assertIn(f"end at {port} ", said)
        self.assertIn(f"{cell[0]},{cell[1]}", said)
        self.assertFalse(judge(d, r.layout, routed=r, options=options).verdict.complete)

    def test_Z5_the_cell_outside_a_modules_port_is_not_built_on(self):
        src = EDGES.replace("RATE", "1/s")
        self.refused(src, Options(keep_off=frozenset({(1, 0)})), (1, 0), "a.out")
        self.refused(src, Options(keep_off=frozenset({(7, 0)})), (7, 0), "b.feed")

    def test_Z5_blocked_ground_is_the_same(self):
        o = Options(obstacles=Obstacles(blocked=frozenset({(7, 0)})))
        self.refused(EDGES.replace("RATE", "1/s"), o, (7, 0), "b.feed")

    def test_Z5_a_port_of_the_design(self):
        self.refused(PORTS, Options(keep_off=frozenset({(10, 1)})), (10, 1), "o")

    def test_Z5_a_pipe_port(self):
        from fk import force
        force.force("all")
        self.addCleanup(force.force, "none")
        self.refused(FLUID, Options(keep_off=frozenset({(7, 0)})), (7, 0), "b.feed")

    def test_Z5_a_cell_away_from_the_ends_is_routed_round(self):
        d = design(EDGES.replace("RATE", "1/s"))
        o = Options(keep_off=frozenset({(4, 0)}))
        r = route(d, options=o)
        self.assertEqual(built_on(r.layout, {(4, 0)}), [])
        self.assertTrue(judge(d, r.layout, routed=r, options=o).verdict.complete)

    def test_Z5_the_players_own_belt_on_the_cell_is_no_new_piece(self):
        d = design(EDGES.replace("RATE", "1/s"))
        start = standing(d)
        start = start.with_entities(add=[piece(start, "mine transport-belt 1,0 E own=player net=n")])
        o = Options(keep_off=frozenset({(1, 0)}))
        r = route(d, start, options=o)
        self.assertEqual(r.of("n").state, ROUTED, r.of("n").reason)

    def test_Z5_a_standing_route_on_a_newly_kept_off_cell_is_not_kept(self):
        d = design(EDGES.replace("RATE", "1/s"))
        t = asks(d)
        first = route(d, table=t)
        o = Options(keep_off=frozenset({(4, 0)}))
        p = plan_routes(d, first.layout, t, options=o)
        r = route(d, p.layout, t, options=o, plan=p)
        self.assertEqual(built_on(r.layout, {(4, 0)}), [])
        self.assertTrue(judge(d, r.layout, t, routed=r, options=o).verdict.complete)


class PortsOfNetsLeftAlone(unittest.TestCase):
    def test_S6_a_route_keeps_off_the_port_cells_of_a_net_not_in_the_call(self):
        for options in (Options(only=("steel",)), Options(skip=("coal",))):
            d = design(TWO)
            r = route(d, options=options)
            self.assertEqual(r.of("steel").state, ROUTED)
            self.assertEqual(built_on(r.layout, {(0, 4), (9, 4)}), [], options)
            after = route(d, r.layout, options=Options(only=("coal",)))
            self.assertTrue(judge(d, after.layout, routed=after).verdict.complete,
                            after.of("coal").reason)


if __name__ == "__main__":
    unittest.main()
