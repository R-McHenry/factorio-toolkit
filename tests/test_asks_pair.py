"""Asks at a lane-pair port (A1, P1): a port ``in a | b`` that net ``a`` and net ``b`` both
reach is asked by each net for its own item's need, not the port's whole figure. A net that
carries both lanes (a Stack's mate, the net inside the cell) still asks for both."""
import os
import tempfile
import unittest

from fk.asks import asks
from fk.design import elaborate
from fk.facts.catalog import Catalog

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def build(src):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return elaborate(p, catalog=cat())


def fig(t, net, port):
    r = t.of(net, port)
    assert r is not None, (net, port, [(x.net, x.port) for x in t.rows])
    return r.figure


CELL_IN = '''
import Assembler, Chest from "machines.fk"
module Source<item> box (0, 0) (0, 0) {
  k = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Cell box (0, 0) (4, 3) {
  a = Assembler<recipe=electronic-circuit> @(1, 1)
  port ab: in iron-plate | copper-cable @(4, 0, e)
  net x: ab -> a.feed
}
c = Cell @(10, 0)
fe = Source<item=iron-plate> @(0, 0)
cu = Source<item=copper-cable> @(0, 3)
net fen: fe.take -> c.ab
net cun: cu.take -> c.ab
'''

STACK_IN = '''
import Assembler, Chest from "machines.fk"
module Source<item> box (0, 0) (0, 0) {
  k = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Cell box (0, 0) (4, 3) {
  a = Assembler<recipe=electronic-circuit> @(1, 1)
  port ab_in: in iron-plate | copper-cable @(4, 3, s)
  port ab_out: out iron-plate | copper-cable @(4, 0, n)
  net x: ab_in -> ab_out, a.feed
}
s = Stack<cell=Cell, n=3> @(10, 10)
fe = Source<item=iron-plate> @(0, 0)
cu = Source<item=copper-cable> @(0, 3)
net fen: fe.take -> s[0].ab_in
net cun: cu.take -> s[0].ab_in
'''

PAIR_OUT = '''
import Assembler, Chest from "machines.fk"
module Sink<item> box (0, 0) (0, 0) {
  k = Chest @(0, 0)
  port fill: in $item @cells (0, 0)
}
module Two box (0, 0) (8, 3) {
  g = Assembler<recipe=iron-gear-wheel> @(1, 1)
  w = Assembler<recipe=copper-cable> @(5, 1)
  port o: out iron-gear-wheel | copper-cable @(8, 0, e)
  net m: g.take, w.take -> o
}
t = Two @(10, 0)
kg = Sink<item=iron-gear-wheel> @(30, 0)
kw = Sink<item=copper-cable> @(30, 3)
net gn: t.o -> kg.fill
net wn: t.o -> kw.fill
'''


class PairInTest(unittest.TestCase):
    def setUp(self):
        self.t = asks(build(CELL_IN), catalog=cat())
        self.whole = fig(self.t, "c/x", "c.ab")
        self.iron, self.cable = 1.5, 4.5        # assembling-machine-2: 0.75 speed, 0.5 s, 1 + 3

    def test_P1_each_net_asks_the_pair_port_for_its_own_lane(self):
        self.assertAlmostEqual(fig(self.t, "fen", "c.ab"), self.iron)
        self.assertAlmostEqual(fig(self.t, "cun", "c.ab"), self.cable)

    def test_P1_the_two_lanes_together_are_the_ports_whole_need(self):
        self.assertAlmostEqual(fig(self.t, "fen", "c.ab") + fig(self.t, "cun", "c.ab"),
                               self.whole)

    def test_P1_each_source_supplies_its_own_item_only(self):
        self.assertAlmostEqual(fig(self.t, "fen", "fe.take"), self.iron)
        self.assertAlmostEqual(fig(self.t, "cun", "cu.take"), self.cable)
        self.assertAlmostEqual(self.t.net("fen").total, self.iron)

    def test_A1_the_net_inside_still_asks_both_lanes(self):
        self.assertAlmostEqual(self.whole, self.iron + self.cable)


class PairStackTest(unittest.TestCase):
    """A Stack fed by its first cell: each lane's net asks for its item over every cell; the mates
    carry both lanes."""

    def setUp(self):
        self.t = asks(build(STACK_IN), catalog=cat())

    def test_P1_each_lane_net_asks_every_cells_need_of_its_item(self):
        self.assertAlmostEqual(fig(self.t, "fen", "s/0.ab_in"), 3 * 1.5)
        self.assertAlmostEqual(fig(self.t, "cun", "s/0.ab_in"), 3 * 4.5)
        self.assertAlmostEqual(fig(self.t, "fen", "fe.take"), 3 * 1.5)

    def test_P1_a_mate_carrying_both_lanes_asks_for_both(self):
        self.assertAlmostEqual(fig(self.t, "s/mate0.0", "s/1.ab_in"), 2 * 6.0)
        self.assertAlmostEqual(fig(self.t, "s/mate0.1", "s/2.ab_in"), 6.0)


class PairOutTest(unittest.TestCase):
    def test_P1_each_net_takes_from_a_pair_driver_its_own_lanes_output(self):
        t = asks(build(PAIR_OUT), catalog=cat())
        gear, cable = 1.5, 3.0          # assembling-machine-2: 0.75 speed; 0.5 s: 1 gear, 2 cables
        self.assertAlmostEqual(fig(t, "gn", "t.o"), gear)
        self.assertAlmostEqual(fig(t, "wn", "t.o"), cable)
        self.assertAlmostEqual(fig(t, "gn", "kg.fill"), gear)
        self.assertAlmostEqual(fig(t, "wn", "kw.fill"), cable)


if __name__ == "__main__":
    unittest.main()
