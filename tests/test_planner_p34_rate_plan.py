"""The rate planner (SPEC K24, A2, O7), through ``fk.rate_plan.rate_plan``: what each machine
connection of a design as built carries when its outputs take their asks, and the duty= to
write. Small designs written inline, figures worked by hand: an assembling-machine-2 on gears
takes 3 plates/s and makes 1.5 gears/s at full speed; on transport belts (1 gear and 1 plate, 2
belts, 0.5 s) it makes 3 belts/s from 1.5 gears/s.
"""
import os
import tempfile
import unittest

from fk.asks import asks
from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.rate_plan import rate_plan

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def plan(src, **kw):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        design = elaborate(p, None, catalog=cat())
    return design, rate_plan(design, asks(design, catalog=cat()), catalog=cat(), **kw)


def row(p, port):
    got = [r for r in p.rows if r.port == port]
    assert got, f"no row at {port}: {[r.port for r in p.rows]}"
    return got[0]


OVERBUILT = '''
import Chest, Assembler from "machines.fk"
s = Chest @(0, 0)
k = Chest @(20, 0)
a1 = Assembler<recipe=iron-gear-wheel> @(10, 0)
a2 = Assembler<recipe=iron-gear-wheel> @(10, 6)
net p: s.take -> a1.feed, a2.feed
net g: a1.take, a2.take -> k.fill rate=RATE/s
'''


class OverBuilt(unittest.TestCase):
    def test_K24_an_overbuilt_stage_runs_each_machine_at_a_third(self):
        """K24: two gear makers (3 gears/s at full speed) asked 1 gear/s: plates come out 2/s and
        every machine connection runs at duty 1/3."""
        _, p = plan(OVERBUILT.replace("RATE", "1"))
        self.assertAlmostEqual(row(p, "s.take").planned, 2.0)
        self.assertAlmostEqual(row(p, "k.fill").planned, 1.0)
        for port in ("a1.feed", "a2.feed", "a1.take", "a2.take"):
            r = row(p, port)
            self.assertEqual(r.kind, "machine")
            self.assertAlmostEqual(r.duty, 1 / 3)
        self.assertAlmostEqual(row(p, "a1.feed").nominal, 3.0)
        self.assertAlmostEqual(row(p, "a1.feed").planned, 1.0)
        self.assertAlmostEqual(row(p, "a1.take").planned, 0.5)
        self.assertEqual(p.short, ())
        self.assertTrue(p.settled)

    def test_K24_the_duty_words_name_the_connections_as_written(self):
        """K24: the planner says which duty= to write, one word for each connection as written."""
        _, p = plan(OVERBUILT.replace("RATE", "1"))
        self.assertTrue(any("a1.feed duty=0.3333" in w for w in p.duty_words), p.duty_words)
        self.assertTrue(any("a2.take duty=0.3333" in w for w in p.duty_words), p.duty_words)

    def test_K24_a_design_short_by_design_names_its_bottleneck(self):
        """K24: asked 5 gears/s, the two makers give 3 at most: the result says the ask is short
        by design and by how much, the machines run at full speed and are the bottleneck."""
        _, p = plan(OVERBUILT.replace("RATE", "5"))
        self.assertEqual(len(p.short), 1)
        port, asked, made = p.short[0]
        self.assertEqual(port, "k.fill")
        self.assertAlmostEqual(asked, 5.0)
        self.assertAlmostEqual(made, 3.0)
        self.assertTrue(all(m.u > 1 - 1e-9 for m in p.machines))
        self.assertEqual(sorted(p.bottleneck), sorted(m.key for m in p.machines))
        self.assertEqual(len(p.bottleneck), 2)
        self.assertAlmostEqual(row(p, "a1.feed").duty, 1.0)
        self.assertIn("short-by-design", {f.code for f in p.findings})

    def test_K24_outputs_plans_the_design_at_another_rate(self):
        """K24: ``outputs`` plans the design at a rate in place of its ask (the rate it makes)."""
        _, p = plan(OVERBUILT.replace("RATE", "5"), outputs={"k.fill": 1.5})
        self.assertEqual(p.short, ())
        self.assertAlmostEqual(row(p, "a1.feed").duty, 0.5)


CHAIN = '''
import Chest, Assembler from "machines.fk"
s = Chest @(0, 0)
k = Chest @(30, 0)
g = Assembler<recipe=iron-gear-wheel> @(10, 0)
b = Assembler<recipe=transport-belt> @(20, 0)
net p: s.take -> g.feed
net q: g.take -> b.feed
net o: b.take -> k.fill rate=1.5/s
'''


class Chain(unittest.TestCase):
    def test_K24_a_straight_chain_works_back_from_the_output(self):
        """K24: belts asked 1.5/s of a maker that gives 3: it runs at half, so it draws 0.75
        gears/s, the gear maker runs at half and the plates come out 1.5/s (the belt maker's
        plates come in freely: no net brings them, O2)."""
        _, p = plan(CHAIN)
        self.assertAlmostEqual(row(p, "b.take").planned, 1.5)
        self.assertAlmostEqual(row(p, "b.take").duty, 0.5)
        self.assertAlmostEqual(row(p, "b.feed").planned, 0.75)
        self.assertAlmostEqual(row(p, "g.take").planned, 0.75)
        self.assertAlmostEqual(row(p, "g.take").duty, 0.5)
        self.assertAlmostEqual(row(p, "g.feed").planned, 1.5)
        self.assertAlmostEqual(row(p, "s.take").planned, 1.5)
        made = p.made("transport-belt")
        self.assertAlmostEqual(made["transport-belt"], 1.5)

    def test_K24_a_written_duty_is_shown_beside_the_planned_one(self):
        """K24: where duty= is written the nominal is still full speed and the written duty is
        shown on the row."""
        _, p = plan(CHAIN.replace("net q: g.take ->", "net q: g.take duty=0.5 ->"))
        r = row(p, "g.take")
        self.assertAlmostEqual(r.nominal, 1.5)
        self.assertAlmostEqual(r.written_duty, 0.5)
        self.assertAlmostEqual(r.duty, 0.5)


MODULE = '''
import Chest, Assembler from "machines.fk"
module Gears box (0, 0) (4, 2) {
  a = Assembler<recipe=iron-gear-wheel> @(2, 1)
  port i: in iron-plate @(0, 1, w)
  port o: out iron-gear-wheel @(4, 1, e)
  net f: i -> a.feed
  net t: a.take -> o
}
s = Chest @(0, 0)
k = Chest @(20, 0)
m = Gears @(8, 0)
net p: s.take -> m.i
net g: m.o -> k.fill rate=0.75/s
'''


class ModuleBoundary(unittest.TestCase):
    def test_K24_a_net_joined_across_a_module_port_is_planned_as_one(self):
        """K24, J7: the nets that meet at a module's ports are one group: the gear chest asks
        0.75/s, so the machine inside runs at half and the plate chest outside gives 1.5/s."""
        _, p = plan(MODULE)
        self.assertAlmostEqual(row(p, "m/a.take").duty, 0.5)
        self.assertAlmostEqual(row(p, "m/a.feed").planned, 1.5)
        self.assertAlmostEqual(row(p, "s.take").planned, 1.5)
        self.assertAlmostEqual(row(p, "k.fill").planned, 0.75)
        self.assertNotIn("m.i", {r.port for r in p.rows})       # where nets meet: no end


class Corpus(unittest.TestCase):
    def test_K24_O7_chain_redchain_end_to_end(self):
        """K24, O7: the red science chain planned as built: the packs end takes its ask, the
        iron furnaces make what the ore end supplies (9.678 ore/s with 12% productivity), the
        gear makers are throttled to about a seventh, and the figures match the stored Lua-mode
        measurement (red 8.328/s, corpus pass 22) within 2%."""
        from fk import api
        from fk import force as F
        from fk.corpus import entry as E
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "corpus", "chain-redchain")
        e = E.load(folder)
        api.force(research=e.research)
        try:
            d = api.elaborate(e.source)
            p = rate_plan(d, api.asks(d))
        finally:
            F.clear()
        red = row(p, ".red").planned
        self.assertAlmostEqual(red, 8.3333, places=3)
        self.assertLess(abs(red - 8.3278) / 8.3278, 0.02)
        self.assertAlmostEqual(p.made("iron-plate")["iron-plate"], 9.678 * 1.12, places=3)
        gears = [r for r in p.rows if r.kind == "machine" and r.port.endswith("/g.take")]
        self.assertEqual(len(gears), 6)
        self.assertTrue(all(0.1 < r.duty < 0.2 for r in gears))
        self.assertTrue(all(r.duty <= 1 + 1e-9 for r in p.rows if r.kind == "machine"))
        self.assertEqual(p.short, ())
        self.assertEqual(p.not_planned, ())


if __name__ == "__main__":
    unittest.main()
