"""Tests for explicit router Obstacles: surface blocked, no_underground, and ug_ends."""
import unittest

from fk import api, force
from fk.router.options import Effort, Obstacles, Options, Scoped
from tests._judgekit import design, asks, route


SRC = """
module Src box (0, 0) (0, 0) {
  a = Literal<file="c.ent"> @(0, 0)
  port out: out iron-plate @cells (0, 0)
}
module Dst box (0, 0) (0, 0) {
  a = Literal<file="c.ent"> @(0, 0)
  port feed: in iron-plate @cells (0, 0)
}
s = Src @(0, 0)
t = Dst @(6, 0)
net n: s.out rate=0.5/s -> t.feed rate=0.5/s
"""
FILES = {"c.ent": "wooden-chest 0,0\n"}


def setUpModule():
    force.force(research="all")


def tearDownModule():
    force.clear()


class RouterObstacles(unittest.TestCase):

    def test_blocked_allows_underground_tunnel(self):
        d = design(SRC, files=FILES)
        t = asks(d)
        opts = Options(
            effort=Scoped(Effort(ground=True)),
            obstacles=Obstacles(blocked=frozenset({(3, 0)})),
        )
        r = route(d, d.layout, t, options=opts)
        self.assertEqual(r.of("n").state, "routed", r.lines)
        cells = {r.layout.xy(e) for e in r.layout.route_of("n")}
        self.assertNotIn((3, 0), cells)

    def test_no_underground_blocks_tunnel_through_tile(self):
        d = design(SRC, files=FILES)
        t = asks(d)
        # Wall at x=3 blocking surface; also forbid undergrounds through (3, 0)
        opts = Options(
            effort=Scoped(Effort(ground=True)),
            obstacles=Obstacles(
                blocked=frozenset({(3, 0)}),
                no_underground=frozenset({(3, 0)}),
            ),
        )
        r = route(d, d.layout, t, options=opts)
        self.assertEqual(r.of("n").state, "routed", r.lines)
        # No underground pair may span across (3, 0) on y=0
        ugs_on_y0 = [e for e in r.layout.route_of("n")
                     if "underground" in e.name and r.layout.xy(e)[1] == 0]
        xs = sorted(r.layout.xy(e)[0] for e in ugs_on_y0)
        self.assertFalse(any(a < 3 < b for a, b in zip(xs, xs[1:])), xs)

    def test_ug_ends_avoids_combining_with_existing_underground(self):
        d = design(SRC, files=FILES)
        t = asks(d)
        opts = Options(
            effort=Scoped(Effort(ground=True)),
            obstacles=Obstacles(
                blocked=frozenset({(3, 0)}),
                ug_ends=(((3, 0), "underground-belt", 1, "in"),),
            ),
        )
        r = route(d, d.layout, t, options=opts)
        self.assertEqual(r.of("n").state, "routed", r.lines)
        ugs_on_y0 = [e for e in r.layout.route_of("n")
                     if "underground" in e.name and r.layout.xy(e)[1] == 0]
        xs = sorted(r.layout.xy(e)[0] for e in ugs_on_y0)
        self.assertFalse(any(a < 3 < b for a, b in zip(xs, xs[1:])), xs)


if __name__ == "__main__":
    unittest.main()
