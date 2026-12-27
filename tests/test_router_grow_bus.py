"""Growing beside what stands (SPEC S2, N6): a base of a bus and three blocks, grown by a lane on the bus and a cell
in each block, compiled on the standing layout: every standing entity and wire stays as it is."""
import os
import tempfile
import unittest

from fk.api import (Effort, Options, Scoped, asks, elaborate, force, judge, plan_routes, route,
                    standing_layout, write_layout)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANES = os.path.join(ROOT, "keystone", "blocks", "lanes.fk")
OPTIONS = Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))


def src(cells, lanes):
    k = "%d" % lanes
    s = ['import Assembler from "machines.fk"',
         'import Join2to1, Join2to2, TapE1, TapE2 from "%s"' % LANES,
         '''module Gears<n = 1> box (0, 0) (11, 5) {
  g0 = Assembler<entity=assembling-machine-2, recipe=iron-gear-wheel> @(2, 3)
  g1 = Assembler<entity=assembling-machine-2, recipe=iron-gear-wheel> @(6, 3)%s
  port iron: in iron-plate @(0, 0, w)
  net a: iron -> g0.feed, g1.feed%s
}''']
    s[-1] = s[-1] % ('\n  g2 = Assembler<entity=assembling-machine-2, recipe=iron-gear-wheel> @(10, 3)' if cells else '', ', g2.feed' if cells else '')
    s += ['box (0, 0) (60, 100)', 'j = Join2to%s<item=iron-plate> @(0, 0)' % k]
    for i, y in enumerate((28, 48, 68)):
        s.append('t%d = TapE%s<item=iron-plate> @(4, %d)' % (i, k, y))
    s += ['a = Gears @(24, 30)', 'b = Gears @(24, 50)', 'c = Gears @(24, 70)',
          'port fe0: in iron-plate @(0, 1, w) rate=30/s', 'port fe1: in iron-plate @(0, 4, w) rate=30/s',
          'port end0: out iron-plate @(4, 100, s) rate=0/s']
    if lanes == 2: s.append('port end1: out iron-plate @(5, 100, s) rate=0/s')
    s += ['net m0: fe0 -> j.a0', 'net m1: fe1 -> j.a1']
    prev = 'j.p'
    for i in range(3):
        for l in range(lanes):
            s.append('net l%d_%d: %s%d -> t%d.i%d' % (i, l, prev, l, i, l))
        s.append('net u%d: t%d.tap -> %s.iron' % (i, i, "abc"[i]))
        prev = 't%d.o' % i
    for l in range(lanes): s.append('net e%d: %s%d -> end%d' % (l, prev, l, l))
    return "\n".join(s) + "\n"


def compiled(folder, name, cells, lanes, standing=None):
    path = os.path.join(folder, name + ".fk")
    with open(path, "w") as f:
        f.write(src(cells, lanes))
    design = elaborate(path)
    table = asks(design)
    start, plan = standing_layout(design), None
    if standing:
        plan = plan_routes(design, standing_layout(design, standing), table, options=OPTIONS)
        start = plan.layout
    routed = route(design, start, table, options=OPTIONS, plan=plan)
    out = os.path.join(folder, name + ".fkp")
    write_layout(routed.layout, out)
    with open(out) as f:
        lines = {line for line in f.read().split("\n") if line.startswith(("e ", "w "))}
    return out, lines, judge(design, routed.layout, table, routed=routed)


class GrowBus(unittest.TestCase):
    def test_a_lane_and_a_cell_more_leave_what_stands_and_are_judged_whole(self):
        force(research="logistics")
        with tempfile.TemporaryDirectory() as d:
            base, before, judged = compiled(d, "base", False, 1)
            self.assertTrue(judged.verdict.complete)
            _out, after, judged = compiled(d, "grown", True, 2, standing=base)
        self.assertTrue(judged.verdict.complete,
                        [f.msg for f in judged.findings if not f.warning][:3])
        self.assertEqual(sorted(before - after), [])


if __name__ == "__main__":
    unittest.main()
