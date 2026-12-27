"""A belt run on to an open `out` port (SPEC P1): owed all it can carry unless written `rate=0/s`; the works'
trunk is written so."""
import os
import tempfile
import unittest

from fk.api import asks, elaborate, force

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BENCH = '''import Assembler from "machines.fk"
module Bench box (0, 0) (9, 6) {
  g = Assembler<entity=assembling-machine-2, recipe=iron-gear-wheel> @(4, 4)
  port i: in iron-plate @(0, 0, w)
  port o: out iron-plate @(9, 0, e)
  net t: i -> o, g.feed rate=3/s
}
module Trunk box (0, 0) (19, 6) {
  b0 = Bench @(0, 0)
  b1 = Bench @(10, 0)
  port i: in iron-plate @(0, 0, w)
  port o: out iron-plate @(19, 0, e)
  net a: i -> b0.i
  net m: b0.o -> b1.i
  net end: b1.o -> o%s
}
box (0, 0) (40, 12)
t = Trunk @(8, 2)
port head: in iron-plate @(0, 2, w) rate=8/s
net a: head -> t.i
'''


def table(source):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.fk")
        with open(path, "w") as f:
            f.write(source)
        force(research="logistics")
        design = elaborate(path)
        return design, asks(design)


def figure(t, net, port):
    return next(r.figure for r in t.rows if r.net == net and r.port == port)


class OpenEnd(unittest.TestCase):
    def test_an_open_out_port_is_owed_what_comes_and_rate_0_owes_joining(self):
        _d, t = table(BENCH % "")
        self.assertEqual(figure(t, "t/end", "t.o"), 8.0)
        _d, t = table(BENCH % " rate=0/s")
        self.assertEqual(figure(t, "t/end", "t.o"), 0.0)

    def test_the_works_trunk_is_open_at_its_east_end(self):
        source = ('import Works from "%s"\nbox (0, 0) (300, 60)\nw = Works @(10, 2)\n'
                  'port fe: in iron-plate @(0, 2, w) rate=30/s\nnet a: fe -> w.i0\n'
                  % os.path.join(ROOT, "keystone", "blocks", "works.fk"))
        _d, t = table(source)
        self.assertEqual([figure(t, "w/n%d_end" % r, "w.o%d" % r) for r in range(7)], [0.0] * 7)


if __name__ == "__main__":
    unittest.main()
