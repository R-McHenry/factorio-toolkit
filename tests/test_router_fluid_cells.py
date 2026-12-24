"""Pipes in narrow cells: two fluids into one side of a machine, and a net held to its module's box (M14, N5, P2)."""
import os
import tempfile
import unittest

from fk import force
from fk.asks import step as asks_step
from fk.design import elaborate
from fk.judge import calls as judge
from fk.api import Effort, Options, Scoped
from fk.router import calls, standing

CELL = '''
module Plant box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=chemical-plant, recipe=sulfur> @(0, 0)
  port take: out @cells box (-1, -1) (1, 1)
  port water: in water @cells box (-1, -1) (1, 1)
  port gas: in petroleum-gas @cells box (-1, -1) (1, 1)
}
module Cell box (-1, -5) (1, 3) {
  m = Plant @(0, 0)
  port gas_in: in petroleum-gas @(-1, -5, w)
  port gas_out: out petroleum-gas @(1, -5, e)
  port water_in: in water @(-1, -3, w)
  port water_out: out water @(1, -3, e)
  port s_in: in sulfur @(-1, 3, w)
  port s_out: out sulfur @(1, 3, e)
  net gas: gas_in -> gas_out, m.gas
  net water: water_in -> water_out, m.water
  net s: s_in, m.take -> s_out
}
module Row<n = 2> box (0, 0) (3 * $n, 8) {
  port gas: in petroleum-gas @(0, 0, w)
  port water: in water @(0, 2, w)
  port s: out sulfur @(3 * $n, 8, e)
  row = Stack<cell=Cell, n=$n> @(1, 5)
  net gas: gas -> row[0].gas_in
  net water: water -> row[0].water_in
  net s: row[-1].s_out -> s
}
'''


#: a module whose box a wall parts in two: the only way round the wall is outside the box
WALL = '''
import Chest from "machines.fk"
module Walled box (0, 0) (4, 2) {
  c0 = Chest @(2, 0)
  c1 = Chest @(2, 1)
  c2 = Chest @(2, 2)
  port i: in water @(0, 1, w)
  port o: out water @(4, 1, e)
  net through: i -> o
}
box (-4, -4) (8, 6)
port near: in water @(-4, 1, w) rate=10/s
port far: out water @(8, 1, e) rate=10/s
a = Walled @(0, 0)
net in: near -> a.i
net out: a.o -> far
'''


def compiled(effort, text=CELL, module="Row"):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "row.fk")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        d = elaborate(path, module=module) if module else elaborate(path)
    t = asks_step.asks(d)
    r = calls.route(d, standing.standing_layout(d), t, options=Options(effort=Scoped(effort)))
    return d, r, judge.judge(d, r.layout, t, routed=r)


class FluidCells(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        force.force("all")
        cls.d, cls.r, cls.j = compiled(Effort(ground=True, lanes=True))

    @classmethod
    def tearDownClass(cls):
        force.clear()

    def test_P2_the_second_fluid_goes_under_the_first_ones_pipe(self):
        # in a cell three wide: a pipe passes the back of another fluid's pipe-to-ground
        self.assertTrue(self.j.verdict.complete, [f.msg for f in self.j.findings if not f.warning])

    def test_M14_the_pipes_of_a_cell_stand_inside_its_box(self):
        pipes = {self.r.layout.xy(e) for e in self.r.layout.entities.values() if e.name.startswith("pipe")}
        self.assertTrue(pipes)
        self.assertEqual({p for p in pipes if not (0 <= p[0] < 6 and 0 <= p[1] < 9)}, set())

    def test_M14_a_net_with_no_way_inside_its_box_does_not_go_round_outside(self):
        d, r, j = compiled(Effort(), WALL, None)
        self.assertFalse(j.verdict.complete)
        self.assertEqual([r.layout.xy(e) for e in r.layout.entities.values()
                          if e.name == "pipe" and 0 <= r.layout.xy(e)[0] <= 4], [])
        d, r, j = compiled(Effort(ground=True), WALL, None)     # and under the wall it goes
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings if not f.warning])


if __name__ == "__main__":
    unittest.main()
