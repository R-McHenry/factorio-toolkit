"""Asks at the two lanes of one belt (A1, P1): a port of two lanes is two ports, ``fe_in, cu_in:
in iron-plate | copper-cable``, and each lane is its own net. Each net asks its lane's port for its
own item's need, and nothing of the other lane's; a machine fed from both lanes is asked by each
net for its own item, the two together its whole need. A Stack's mates are one lane each."""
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


def compile(src):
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
  port fe_in, cu_in: in iron-plate | copper-cable @(4, 0, e)
  net fe: fe_in -> a.feed
  net cu: cu_in -> a.feed
}
c = Cell @(10, 0)
fe = Source<item=iron-plate> @(0, 0)
cu = Source<item=copper-cable> @(0, 3)
net fen: fe.take -> c.fe_in
net cun: cu.take -> c.cu_in
'''

STACK_IN = '''
import Assembler, Chest from "machines.fk"
module Source<item> box (0, 0) (0, 0) {
  k = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Cell box (0, 0) (4, 3) {
  a = Assembler<recipe=electronic-circuit> @(1, 1)
  port fe_in, cu_in: in iron-plate | copper-cable @(4, 3, s)
  port fe_out, cu_out: out iron-plate | copper-cable @(4, 0, n)
  net fe: fe_in -> fe_out, a.feed
  net cu: cu_in -> cu_out, a.feed
}
s = Stack<cell=Cell, n=3> @(10, 10)
fe = Source<item=iron-plate> @(0, 0)
cu = Source<item=copper-cable> @(0, 3)
net fen: fe.take -> s[0].fe_in
net cun: cu.take -> s[0].cu_in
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
  port go, wo: out iron-gear-wheel | copper-cable @(8, 0, e)
  net g: g.take -> go
  net w: w.take -> wo
}
t = Two @(10, 0)
kg = Sink<item=iron-gear-wheel> @(30, 0)
kw = Sink<item=copper-cable> @(30, 3)
net gn: t.go -> kg.fill
net wn: t.wo -> kw.fill
'''


def mate(t, port):
    """The figure of the Stack mate net that names ``port``."""
    got = [r for r in t.rows if r.port == port and r.net.startswith("s/mate")]
    assert len(got) == 1, (port, [(x.net, x.port) for x in t.rows])
    return got[0].figure


class PairInTest(unittest.TestCase):
    def setUp(self):
        self.t = asks(compile(CELL_IN), catalog=cat())
        self.iron, self.cable = 1.5, 4.5        # assembling-machine-2: 0.75 speed, 0.5 s, 1 + 3

    def test_P1_each_net_asks_its_lanes_port_for_its_own_item(self):
        self.assertAlmostEqual(fig(self.t, "fen", "c.fe_in"), self.iron)
        self.assertAlmostEqual(fig(self.t, "cun", "c.cu_in"), self.cable)
        self.assertIsNone(self.t.of("fen", "c.cu_in"))
        self.assertIsNone(self.t.of("cun", "c.fe_in"))

    def test_P1_the_two_nets_at_the_machine_are_its_whole_need(self):
        self.assertAlmostEqual(fig(self.t, "c/fe", "c/a.feed"), self.iron)
        self.assertAlmostEqual(fig(self.t, "c/cu", "c/a.feed"), self.cable)

    def test_P1_each_source_supplies_its_own_item_only(self):
        self.assertAlmostEqual(fig(self.t, "fen", "fe.take"), self.iron)
        self.assertAlmostEqual(fig(self.t, "cun", "cu.take"), self.cable)
        self.assertAlmostEqual(self.t.net("fen").total, self.iron)
        self.assertAlmostEqual(self.t.net("cun").total, self.cable)


class PairStackTest(unittest.TestCase):
    """A Stack fed by its first cell: each lane's net asks for its item over every cell; each mate
    carries one lane."""

    def setUp(self):
        self.t = asks(compile(STACK_IN), catalog=cat())

    def test_P1_each_lane_net_asks_every_cells_need_of_its_item(self):
        self.assertAlmostEqual(fig(self.t, "fen", "s/0.fe_in"), 3 * 1.5)
        self.assertAlmostEqual(fig(self.t, "cun", "s/0.cu_in"), 3 * 4.5)
        self.assertAlmostEqual(fig(self.t, "fen", "fe.take"), 3 * 1.5)

    def test_P1_each_mate_asks_for_its_own_lane(self):
        self.assertAlmostEqual(mate(self.t, "s/1.fe_in"), 2 * 1.5)
        self.assertAlmostEqual(mate(self.t, "s/2.fe_in"), 1.5)
        self.assertAlmostEqual(mate(self.t, "s/1.cu_in"), 2 * 4.5)
        self.assertAlmostEqual(mate(self.t, "s/2.cu_in"), 4.5)


class PairOutTest(unittest.TestCase):
    def test_P1_each_net_takes_from_its_lanes_driver_its_own_output(self):
        t = asks(compile(PAIR_OUT), catalog=cat())
        gear, cable = 1.5, 3.0          # assembling-machine-2: 0.75 speed; 0.5 s: 1 gear, 2 cables
        self.assertAlmostEqual(fig(t, "gn", "t.go"), gear)
        self.assertAlmostEqual(fig(t, "wn", "t.wo"), cable)
        self.assertAlmostEqual(fig(t, "gn", "kg.fill"), gear)
        self.assertAlmostEqual(fig(t, "wn", "kw.fill"), cable)


if __name__ == "__main__":
    unittest.main()
