"""Over-delivery costs nothing (A4, P1, J7; the owner, 2026-12-13: "we also want to make sure
player agents are able to make oversized and not get stuck on underdelivered at each stage. There
ideally should not be friction in overdelivering at each point").

Small designs, routed and judged offline (scores pass 32): a driver offering more than its
consumer takes, a module made bigger than its consumers need (its out port unrated, written above
the outer draw, its in port written above the outer supply, a driver inside it written above
it), an extra machine. Each routes complete with no finding.
"""
import os
import tempfile
import unittest

from fk.asks import step as asks_step
from fk.design import elaborate
from fk.facts.catalog import Catalog

_CAT = []

HEAD = 'import Chest, Assembler from "machines.fk"\nmodule Src<item, entity = iron-chest> box (0, 0) (0, 0) {\n  c = Chest<entity=$entity> @(0, 0)\n  port take: out $item @cells (0, 0)\n}\nmodule Dst<item, entity = iron-chest> box (0, 0) (0, 0) {\n  c = Chest<entity=$entity> @(0, 0)\n  port fill: in $item @cells (0, 0)\n}\nmodule EIn<item> box (0, 0) (0, 0) {\n  port out: out $item @(0, 0, e)\n}\nmodule EOut<item> box (0, 0) (0, 0) {\n  port feed: in $item @(0, 0, w)\n}\n'

CASES = {'a1': 's = Src<item=iron-plate> @(0, 0)\na = Assembler<recipe=iron-gear-wheel> @(6, 0)\nk = Dst<item=iron-gear-wheel> @(12, 0)\nnet plates: s.take rate=10/s -> a.feed\nnet gears: a.take -> k.fill\n', 'b1': 'module G box (0, 0) (12, 6) {\n  a1 = Assembler<recipe=iron-gear-wheel> @(2, 2)\n  a2 = Assembler<recipe=iron-gear-wheel> @(6, 2)\n  a3 = Assembler<recipe=iron-gear-wheel> @(10, 2)\n  port i: in iron-plate @(0, 5, w)\n  port o: out iron-gear-wheel @(12, 5, e)\n  net feed: i -> a1.feed, a2.feed, a3.feed\n  net g: a1.take, a2.take, a3.take -> o\n}\nm = G @(4, 0)\ns = Src<item=iron-plate> @(0, 5)\nk = Dst<item=iron-gear-wheel> @(20, 5)\nnet plates: s.take -> m.i\nnet out: m.o -> k.fill rate=1.5/s\n', 'b2': 'module G box (0, 0) (12, 6) {\n  a1 = Assembler<recipe=iron-gear-wheel> @(2, 2)\n  a2 = Assembler<recipe=iron-gear-wheel> @(6, 2)\n  a3 = Assembler<recipe=iron-gear-wheel> @(10, 2)\n  port i: in iron-plate @(0, 5, w)\n  port o: out iron-gear-wheel @(12, 5, e) rate=4.5/s\n  net feed: i -> a1.feed, a2.feed, a3.feed\n  net g: a1.take, a2.take, a3.take -> o\n}\nm = G @(4, 0)\ns = Src<item=iron-plate> @(0, 5)\nk = Dst<item=iron-gear-wheel> @(20, 5)\nnet plates: s.take rate=3/s -> m.i\nnet out: m.o -> k.fill rate=1.5/s\n', 'b4': 'module G box (0, 0) (12, 6) {\n  a1 = Assembler<recipe=iron-gear-wheel> @(2, 2)\n  a2 = Assembler<recipe=iron-gear-wheel> @(6, 2)\n  a3 = Assembler<recipe=iron-gear-wheel> @(10, 2)\n  port i: in iron-plate @(0, 5, w) rate=9/s\n  port o: out iron-gear-wheel @(12, 5, e)\n  net feed: i -> a1.feed, a2.feed, a3.feed\n  net g: a1.take, a2.take, a3.take -> o\n}\nm = G @(4, 0)\ns = Src<item=iron-plate> @(0, 5)\nk = Dst<item=iron-gear-wheel> @(20, 5)\nnet plates: s.take rate=3/s -> m.i\nnet out: m.o -> k.fill rate=1.5/s\n', 'b5': 'module G box (0, 0) (6, 4) {\n  c = Src<item=iron-gear-wheel> @(2, 2)\n  port o: out iron-gear-wheel @(6, 4, e) rate=4.5/s\n  net g: c.take rate=10/s -> o\n}\nm = G @(4, 0)\nk = Dst<item=iron-gear-wheel> @(16, 4)\nnet out: m.o -> k.fill rate=1.5/s\n', 'd1': 's = Src<item=iron-plate> @(0, 0)\na1 = Assembler<recipe=iron-gear-wheel> @(6, 0)\na2 = Assembler<recipe=iron-gear-wheel> @(6, 6)\nt = Assembler<recipe=gun-turret> @(16, 3)\nsi = Src<item=iron-plate> @(16, 9)\nsc = Src<item=copper-plate> @(20, 3)\nk = Dst<item=gun-turret> @(16, -3)\nnet plates: s.take -> a1.feed, a2.feed\nnet gears: a1.take, a2.take -> t.feed\nnet iron2: si.take -> t.feed\nnet copper: sc.take -> t.feed\nnet turrets: t.take -> k.fill\n'}


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def run(name):
    from fk.judge import calls as judge
    from fk.router import Options
    from fk.router import calls as router
    from fk.router.standing import standing_layout
    if not _CAT:
        _CAT.append(Catalog.load())
    cat = _CAT[0]
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, name + ".fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(HEAD + CASES[name])
        design = elaborate(p, catalog=cat)
    t = asks_step.asks(design, catalog=cat)
    r = router.route(design, standing_layout(design), t, catalog=cat)
    return t, judge.judge(design, r.layout, t, routed=r, options=Options(), catalog=cat)


class OverDelivery(unittest.TestCase):
    def check(self, name):
        t, j = run(name)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertEqual([f.text() for f in j.findings if not f.warning], [])
        self.assertTrue(all(r.met for r in j.rows), j.lines)
        return t, j

    def test_A4_P1_a_driver_written_above_its_consumers_need_is_cut_to_it(self):
        t, _j = self.check("a1")
        self.assertAlmostEqual(t.net("plates").total, 3.0)

    def test_A4_a_module_bigger_than_its_consumer_with_its_out_port_unrated(self):
        self.check("b1")

    def test_A4_P1_J7_a_module_port_written_above_the_outer_draw_is_no_short(self):
        self.check("b2")

    def test_A4_P1_J7_a_module_in_port_written_above_the_outer_supply_is_no_short(self):
        self.check("b4")

    def test_A4_a_driver_inside_a_module_written_above_the_outer_draw_is_met(self):
        _t, j = self.check("b5")
        row = next(r for r in j.rows if r.port == "m/c.take")
        self.assertAlmostEqual(row.asked, 4.5)              # its figure stands (A3)

    def test_A4_an_extra_machine_is_no_short(self):
        self.check("d1")


if __name__ == "__main__":
    unittest.main()
