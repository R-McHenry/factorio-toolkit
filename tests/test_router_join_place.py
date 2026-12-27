"""A join's place for a maker that comes later (SPEC N6): the empty `in` port states a rate, brings
nothing while the other maker feeds the net, and the join routes as it stands."""
import os
import tempfile
import unittest

from fk.api import (Effort, Options, Scoped, asks, elaborate, force, judge, route,
                    standing_layout)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE = '''import Assembler from "machines.fk"
import JoinE2to1 from "%s"
box (0, 0) (60, 50)
j = JoinE2to1<item=iron-plate> @(4, 3)
g = Assembler<entity=assembling-machine-2, recipe=iron-gear-wheel> @(8, 32)
port made: in iron-plate @(60, 4, e) rate=%%s
net m: made -> j.a0
net a: j.p0 -> g.feed
''' % os.path.join(ROOT, "keystone", "blocks", "lanes.fk")


def compiled(rate):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.fk")
        with open(path, "w") as f:
            f.write(SOURCE % rate)
        force(research="logistics")
        design = elaborate(path)
        table = asks(design)
        effort = Effort(lanes=True, ground=True, tier="fast-transport-belt")
        routed = route(design, standing_layout(design), table,
                       options=Options(effort=Scoped(default=effort)))
        return table, judge(design, routed.layout, table, routed=routed)


class JoinPlace(unittest.TestCase):
    def test_one_maker_of_two_places_routes_and_the_empty_place_brings_nothing(self):
        table, judged = compiled("30/s")
        self.assertEqual({r.port: r.figure for r in table.rows if r.port in ("j.a0", "j.a1")},
                         {"j.a0": 30.0, "j.a1": 0.0})
        self.assertTrue(judged.verdict.complete, [f.msg for f in judged.findings])
        _table, judged = compiled("1/s")        # the gears take 3 a second
        self.assertFalse(judged.verdict.complete)


if __name__ == "__main__":
    unittest.main()
