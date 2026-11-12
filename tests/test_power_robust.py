"""Power robustness (PLAN-POWER P7) and the copper wire cap.

Rory 2026-11-12: "some level of robustness option. ... tier 1,2,3 where that is the number of
power poles that could be removed without depowering a larger number of machines then what that
pole provides. or alternatively ... removing 1 pole never breaks the network into two parts with
the smaller part larger then x% of the whole. ... the power network is seed expandable ... at a
x,y point called the seed, draw boxes with varying r. For each r, the poles within the box of r
must form a connected network". "Wires dont matter, use the distance to consider poles
connected." "a pole cant have more then 6 wires attached ... worth a check and warning".
"""
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace as P

from fkcore import codec, flow, fkp, power, robust
from fkcore.catalog import Catalog
from fkcore.cover import cover_power, wire_cap
from tests.test_power_grid import GridFlowTest, grid_read
from tests.test_terrain_flow import SCRIPT

CAT = Catalog.load()
SMALL, MEDIUM = "small-electric-pole", "medium-electric-pole"
AM = 150000.0                       # assembling-machine-2's draw


def pole(x, y, grid=None):
    return P(x=x, y=y, supply=3.5, reach=9.0, grid=grid)


def load(x, y, w=AM):
    return ((x, x + 3, y, y + 3), w)


def _lay(size, *rows):
    lay = fkp.Layout("factory", "t", size=size)
    for key, name, x, y in rows:
        lay.add(fkp.Entity(key, name, x, y, 0, {}))
    return lay


def net_of(poles, lay):
    """The built network of a cover's result, judged independently of the cover."""
    nodes = [pole(p.x, p.y) for p in poles]
    loads = [((e.x - 1.5, e.x + 1.5, e.y - 1.5, e.y + 1.5), AM) for e in lay.entities.values()
             if e.name.startswith("assembling")]
    return robust.Net(nodes, loads)


class ParseTest(unittest.TestCase):
    def test_words(self):
        self.assertEqual(robust.parse(), robust.Spec())
        self.assertFalse(robust.parse())
        self.assertEqual(robust.parse(True).tier, 1)
        self.assertEqual(robust.parse("2").tier, 2)
        self.assertAlmostEqual(robust.parse("5%").budget, 0.05)
        self.assertEqual(robust.parse(None, "3,4.5").seed, (3.0, 4.5))
        self.assertEqual(robust.parse(None, True).seed, "grid")
        self.assertEqual(robust.parse("1", "3,4").text(), "tier 1, seed 3,4")

    def test_refusals_say_what_is_offered(self):
        for bad, said in (("3", "tiers 1 and 2"), ("x", "a tier (1 or 2)"),
                          ("100%", "under 100%"), ("a%", "percentage")):
            with self.assertRaises(ValueError) as got:
                robust.parse(bad)
            self.assertIn(said, str(got.exception))
        with self.assertRaises(ValueError):
            robust.parse(None, "1,2,3")


class StrandedDrawTest(unittest.TestCase):
    """A corridor: the grid pole, then three poles in a line, a machine under each of the last
    two. Each pole but the last is a cut pole."""
    CHAIN = [pole(0.5, 0.5, grid=7), pole(8.5, 0.5), pole(16.5, 0.5), pole(24.5, 0.5)]
    LOADS = [load(15, -1), load(23, -1)]

    def test_each_pole_on_the_way_strands_what_lies_past_it(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        got = {(f.pole, tuple(f.loads)) for f in net.faults(robust.Spec(tier=1))}
        # pole 1 strands both machines; pole 2 strands the last one (its own machine is its own)
        self.assertEqual(got, {(1, (0, 1)), (2, (1,))})
        worst = net.worst()
        self.assertEqual((worst.pole, worst.watts, worst.cut), (1, 2 * AM, [2, 3]))
        self.assertIn("100% of 300 kW", net.share(worst))

    def test_the_world_grids_pole_is_never_lost(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        self.assertIn(0, net.cut_poles())
        self.assertNotIn(0, [f.pole for f in net.faults(robust.Spec(tier=1))])

    def test_a_budget_weighs_draw_not_poles(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        self.assertEqual([f.pole for f in net.faults(robust.Spec(budget=0.6))], [1])
        self.assertEqual([f.pole for f in net.faults(robust.Spec(budget=0.4))], [1, 2])
        # the same poles, the last machine ten times the draw: pole 2 strands 91% now
        heavy = robust.Net(self.CHAIN, [load(15, -1), load(23, -1, 10 * AM)])
        self.assertEqual([f.pole for f in heavy.faults(robust.Spec(budget=0.6))], [1, 2])

    def test_a_pole_on_a_generator_is_a_root(self):
        chain = [pole(0.5, 0.5)] + self.CHAIN[1:]
        net = robust.Net(chain, self.LOADS, sources=[(-1, 2, -1, 2)])
        self.assertEqual({f.pole for f in net.faults(robust.Spec(tier=1))}, {0, 1, 2})

    def test_with_no_root_the_heaviest_part_is_fed(self):
        # pole 16.5 goes: its own machine is its own, and the part past it is the heavier
        net = robust.Net(self.CHAIN[1:], self.LOADS)
        self.assertEqual(net.faults(robust.Spec(tier=1)), [])
        net = robust.Net(self.CHAIN[1:], [load(15, -1), load(23, -1), load(6, -1, 10 * AM)])
        f = net.faults(robust.Spec(tier=1))
        self.assertEqual([(x.pole, x.loads) for x in f], [(1, [1])])

    def test_a_dnp_pole_does_not_stand(self):
        # two poles bypass the pole at 16.5; the one at 8.5 is still the only way in
        bypass = self.CHAIN + [pole(12.5, 6.5), pole(20.5, 6.5)]
        net = robust.Net(bypass, self.LOADS)
        self.assertEqual([f.pole for f in net.faults(robust.Spec(tier=1))], [1])
        net = robust.Net(bypass, self.LOADS, absent=[5])
        self.assertEqual([f.pole for f in net.faults(robust.Spec(tier=1))], [1, 2])


class TierTwoTest(unittest.TestCase):
    def test_a_ladder_holds_tier_1_and_not_tier_2(self):
        # two rows 6 apart, rungs every 8: any one pole goes, the other row carries on
        rows = [pole(0.5, 0.5, grid=7), pole(0.5, 6.5, grid=7)] + \
            [pole(8 * i + 0.5, y) for i in range(1, 5) for y in (0.5, 6.5)]
        loads = [load(31, 2)]
        net = robust.Net(rows, loads)
        self.assertEqual(net.faults(robust.Spec(tier=1)), [])
        two = net.faults(robust.Spec(tier=2))
        self.assertTrue(two)
        self.assertTrue(all(f.also is not None for f in two))
        # both poles of one rung gone cuts what lies past it
        pairs = {frozenset((f.pole, f.also)) for f in two}
        self.assertIn(frozenset((4, 5)), pairs)


class SeedTest(unittest.TestCase):
    # a U from the seed: down the left, along the bottom, up the right. At r=16 the right
    # column's top is inside the box, but its way to the seed is through the bottom (r=24)
    U = [pole(0.5, 0.5), pole(0.5, 8.5), pole(0.5, 16.5), pole(0.5, 24.5), pole(8.5, 24.5),
         pole(16.5, 24.5), pole(16.5, 16.5), pole(16.5, 8.5), pole(16.5, 0.5)]

    def test_a_u_from_the_seed_is_two_networks_in_a_box(self):
        sp = robust.Net(self.U, []).seed_split((0.5, 0.5))
        self.assertEqual(sp.r, 16.0)
        self.assertEqual(sp.apart, [6, 7, 8])
        self.assertEqual(sp.main, [0, 1, 2])

    def test_closing_the_u_or_seeding_from_its_middle_holds(self):
        closed = self.U + [pole(8.5, 0.5)]
        self.assertIsNone(robust.Net(closed, []).seed_split((0.5, 0.5)))
        # from the bottom's middle every box is one network
        self.assertIsNone(robust.Net(self.U, []).seed_split((8.5, 24.5)))

    def test_one_grid_id_counts_as_joined(self):
        apart = [pole(0.5, 0.5, grid=7), pole(40.5, 0.5, grid=7)]
        self.assertIsNone(robust.Net(apart, []).seed_split((0.5, 0.5)))


class CoverRobustTest(unittest.TestCase):
    ROOT = power.Root("grid#7/p0", MEDIUM, -2.5, 3.5, 7)

    def row(self, n=6, size=(60, 12)):
        return _lay(size, *[(f"a/m{i}", "assembling-machine-2", 4.5 + 9 * i, 5.5)
                            for i in range(n)])

    def test_no_option_changes_nothing(self):
        lay = self.row()
        a, ra = cover_power(lay, CAT, roots=[self.ROOT])
        b, rb = cover_power(lay, CAT, roots=[self.ROOT], robust=robust.Spec())
        self.assertEqual([(p.key, p.name, p.x, p.y) for p in a],
                         [(p.key, p.name, p.x, p.y) for p in b])
        self.assertEqual(ra.summary(), rb.summary())
        self.assertEqual(rb.robust_lines, [])

    def test_tier_1_lays_the_poles_a_row_of_machines_needs(self):
        lay = self.row()
        plain, _rep = cover_power(lay, CAT, roots=[self.ROOT])
        before = robust.Net([self.ROOT_NODE()] + [pole(p.x, p.y) for p in plain],
                            [((e.x - 1.5, e.x + 1.5, e.y - 1.5, e.y + 1.5), AM)
                             for e in lay.entities.values()])
        self.assertTrue(before.faults(robust.Spec(tier=1)))        # today's cover: a chain
        poles, rep = cover_power(lay, CAT, roots=[self.ROOT], robust=robust.Spec(tier=1))
        self.assertGreater(rep.robust_added, 0)
        self.assertEqual(len(poles), len(plain) + rep.robust_added)
        self.assertFalse([c for c in rep.checks if c.code == "power-fragile"],
                         [str(c) for c in rep.checks])
        after = robust.Net([self.ROOT_NODE()] + [pole(p.x, p.y) for p in poles],
                           [((e.x - 1.5, e.x + 1.5, e.y - 1.5, e.y + 1.5), AM)
                            for e in lay.entities.values()])
        self.assertEqual(after.faults(robust.Spec(tier=1)), [])
        self.assertIn("robust tier 1: holds", rep.robust_lines[0])
        self.assertIn(f"robust: {rep.robust_added} pole", rep.robust_lines[-1])
        # the first poles are today's, where today's cover put them
        self.assertEqual({(p.x, p.y) for p in plain} - {(p.x, p.y) for p in poles}, set())

    def ROOT_NODE(self):
        return pole(self.ROOT.x, self.ROOT.y, grid=7)

    def test_a_cut_no_free_spot_can_bypass_is_a_power_fragile_check(self):
        # a wall 12 tiles thick between two machines, one free tile through it
        lay = _lay((40, 9), ("a/m0", "assembling-machine-2", 4.5, 4.5),
                   ("a/m1", "assembling-machine-2", 35.5, 4.5))
        wall = {(x, y) for x in range(12, 26) for y in range(9)} - {(18, 4)}
        poles, rep = cover_power(lay, CAT, keep_out=wall, roots=[self.ROOT],
                                 robust=robust.Spec(tier=1))
        self.assertEqual(rep.components, 1)
        bad = [c for c in rep.checks if c.code == "power-fragile"]
        self.assertTrue(bad, rep.robust_lines)
        self.assertIn("at 18.5,4.5", bad[0].where)
        self.assertIn("darkens 1 load (150 kW, 50% of 300 kW) beyond its own supply area",
                      bad[0].msg)
        self.assertIn("`stop_on power-fragile`", bad[0].msg)
        self.assertRegex(rep.robust_lines[0], r"robust tier 1: \d+ poles? break it; worst the "
                                              r"medium-electric-pole at ")

    def test_a_budget_lets_a_small_loss_stand(self):
        lay = self.row()
        poles, rep = cover_power(lay, CAT, roots=[self.ROOT], robust=robust.Spec(budget=0.9))
        self.assertEqual(rep.robust_added, 0)
        self.assertIn("robust budget 90%: holds; worst ", rep.robust_lines[0])
        poles, rep = cover_power(lay, CAT, roots=[self.ROOT], robust=robust.Spec(budget=0.2))
        self.assertGreater(rep.robust_added, 0)
        self.assertFalse([c for c in rep.checks if c.code == "power-fragile"])

    def test_dnp_poles_are_built_before_new_ones_are_laid(self):
        lay = self.row(n=4, size=(40, 12))
        for i in (1, 2):
            lay.entities[f"a/m{i}"].attrs["dnp"] = 1
        poles, rep = cover_power(lay, CAT, roots=[self.ROOT], robust=robust.Spec(tier=1))
        self.assertFalse([c for c in rep.checks if c.code == "power-fragile"],
                         [str(c) for c in rep.checks])
        built = [p for p in poles if not p.attrs.get("dnp")]
        net = robust.Net([self.ROOT_NODE()] + [pole(p.x, p.y) for p in built],
                         [((e.x - 1.5, e.x + 1.5, e.y - 1.5, e.y + 1.5), AM)
                          for e in lay.entities.values() if not e.attrs.get("dnp")])
        self.assertEqual(net.faults(robust.Spec(tier=1)), [])

    def test_a_seed_the_ground_splits_is_said(self):
        # a U round a 12-wide block: the right column's top is in the box round the seed before
        # the bottom that joins it is
        block = {(x, y) for x in range(6, 18) for y in range(0, 44)}
        lay = _lay((24, 50), ("a/m0", "assembling-machine-2", 2.5, 2.5),
                   ("a/m1", "assembling-machine-2", 21.5, 2.5),
                   ("a/m2", "assembling-machine-2", 11.5, 47.5))
        poles, rep = cover_power(lay, CAT, keep_out=block, robust=robust.Spec(seed=(2.5, 2.5)))
        self.assertEqual(rep.components, 1)
        bad = [c for c in rep.checks if c.code == "power-fragile"]
        self.assertEqual(len(bad), 1, rep.robust_lines)
        self.assertIn("seed 2.5,2.5", bad[0].where)
        self.assertIn("stand apart from the seed's network", bad[0].msg)
        # seeded from the bottom, every box is one network
        poles, rep = cover_power(lay, CAT, keep_out=block, robust=robust.Spec(seed=(11.5, 47.5)))
        self.assertEqual(rep.robust_lines, ["seed 11.5,47.5: every box round it is one network"])


class WireCapTest(unittest.TestCase):
    def hub(self, spokes=6):
        """A medium pole with ``spokes`` poles round it, small ones at 7.4 and medium ones at 9
        in turn, 60 degrees apart: each in reach of the hub only."""
        import math
        rows = [("p/hub", MEDIUM, 20.5, 20.5)]
        for k in range(spokes):
            a = math.radians(60 * k)
            r, name = (7.4, SMALL) if k % 2 == 0 else (9.0, MEDIUM)
            rows.append((f"p/s{k}", name, round(20.5 + r * math.cos(a), 3),
                         round(20.5 + r * math.sin(a), 3)))
        return _lay((41, 41), *rows)

    def test_spokes_reach_only_the_hub(self):
        rows = codec.rows_of(self.hub())
        _poles, edges = codec.pole_reach_edges(rows, CAT)
        self.assertEqual(len(edges), 6)

    def test_a_hub_past_the_cap_is_said(self):
        lines, checks = wire_cap(self.hub(), CAT)
        self.assertEqual(len(checks), 1, lines)
        c = checks[0]
        self.assertEqual(c.code, "wire-cap")
        self.assertEqual(c.where, "pole p/hub")
        self.assertIn(f"has {codec.MAX_POLE_WIRES} copper wires, the cap", c.msg)
        self.assertIn("`stop_on wire-cap`", c.msg)
        self.assertIn("2 wire networks where 1 reach network stand", lines[0])

    def test_under_the_cap_nothing_is_said(self):
        self.assertEqual(wire_cap(self.hub(5), CAT), ([], []))

    def test_reach_edges_are_the_all_pairs_ones(self):
        import random
        rnd = random.Random(5)
        rows = [{"src": f"p/{i}", "name": rnd.choice([SMALL, MEDIUM, "big-electric-pole"]),
                 "x": rnd.randrange(0, 120) + 0.5, "y": rnd.randrange(0, 120) + 0.5, "attrs": {}}
                for i in range(150)]
        _p, edges = codec.pole_reach_edges(rows, CAT)
        want = []
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                d2 = (rows[i]["x"] - rows[j]["x"]) ** 2 + (rows[i]["y"] - rows[j]["y"]) ** 2
                r = min(CAT.pole_reach(rows[i]["name"]), CAT.pole_reach(rows[j]["name"]))
                if d2 <= r * r + 1e-9:
                    want.append((d2, i, j))
        self.assertEqual(edges, sorted(want))


class RobustFlowTest(unittest.TestCase):
    """``cover power --robust/--seed`` in a build script (test_power_grid's fixture)."""

    def setUp(self):
        self.g = GridFlowTest()
        self.g.dir = tempfile.mkdtemp(prefix="fkrobustflow-")

    def tearDown(self):
        shutil.rmtree(self.g.dir, ignore_errors=True)

    def build(self, opts):
        script = SCRIPT.replace("--pole medium-electric-pole", "--pole medium-electric-pole "
                                + opts)
        return self.g.build(grid_read([[MEDIUM, -3.5, 10.5], [MEDIUM, -3.5, 1.5]],
                                      capacity=1.8e6), script)

    def test_robust_and_seed_from_the_grid(self):
        ctx = self.build("--robust 1 --seed")
        txt = self.g.read("cover_power.txt")
        self.assertRegex(txt, r"iron: robust tier 1: ")
        self.assertIn("iron: seed -3.5,10.5: ", txt)

    def test_a_bad_word_stops_the_script(self):
        script = SCRIPT.replace("--pole medium-electric-pole",
                                "--pole medium-electric-pole --robust 3")
        with self.assertRaises(flow.FlowError) as got:
            self.g.build(None, script)
        self.assertIn("tiers 1 and 2", str(got.exception))


if __name__ == "__main__":
    unittest.main()
