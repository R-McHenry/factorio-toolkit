"""Power robustness (PLAN-POWER P7) and the copper wire cap.

Rory 2026-11-12: "some level of robustness option. ... tier 1,2,3 where that is the number of
power poles that could be removed without depowering a larger number of machines then what that
pole provides. or alternatively ... removing 1 pole never breaks the network into two parts with
the smaller part larger then x% of the whole. ... the power network is seed expandable ... at a
x,y point called the seed, draw boxes with varying r. For each r, the poles within the box of r
must form a connected network". "Wires dont matter, use the distance to consider poles
connected." "a pole cant have more then 6 wires attached ... worth a check and warning".
Then: "it did exactly what you expected and simply doubled up all the poles. ... change our
definition of 'remove a pole' to include removing any other pole within reach of it too" and
"the area we block out might have to be quite large, like 30 to 50 tiles" (``--area``).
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
        self.assertAlmostEqual(robust.parse("5%").budget, 0.05)
        self.assertEqual(robust.parse(None, "3,4.5").seed, (3.0, 4.5))
        self.assertEqual(robust.parse(None, True).seed, "grid")
        self.assertEqual(robust.parse("1", "3,4").text(), "tier 1, seed 3,4")
        # --area alone asks for tier 1
        self.assertEqual(robust.parse(None, None, "40"), robust.Spec(tier=1, area=40.0))
        self.assertEqual(robust.parse("5%", None, 32).text(), "budget 5%, area 32")

    def test_refusals_say_what_is_offered(self):
        for bad, said in (("2", "tier 1 is offered"), ("x", "tier 1 or a budget"),
                          ("100%", "under 100%"), ("a%", "percentage")):
            with self.assertRaises(ValueError) as got:
                robust.parse(bad)
            self.assertIn(said, str(got.exception))
        with self.assertRaises(ValueError):
            robust.parse(None, "1,2,3")
        for bad in ("0", "-4", "wide"):
            with self.assertRaises(ValueError):
                robust.parse("1", None, bad)


class StrandedDrawTest(unittest.TestCase):
    """A corridor: the grid pole, then three poles in a line 8 apart, a machine under each of the
    last two. A loss takes the poles in reach of the lost one with it."""
    CHAIN = [pole(0.5, 0.5, grid=7), pole(8.5, 0.5), pole(16.5, 0.5), pole(24.5, 0.5)]
    LOADS = [load(15, -1), load(23, -1)]

    def test_a_loss_takes_the_poles_in_reach(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        self.assertEqual(net.area(1), {1, 2})            # the grid pole stays
        self.assertEqual(net.area(2), {1, 2, 3})
        got = {(f.pole, tuple(f.loads)) for f in net.faults(robust.Spec(tier=1))}
        # pole 1 goes with pole 2: the machine under 2 is theirs, the one past them is stranded;
        # pole 2 takes 1 and 3, and both machines are the lost poles' own
        self.assertEqual(got, {(1, (1,))})
        worst = net.worst()
        self.assertEqual((worst.pole, worst.gone, worst.watts, worst.cut), (1, [1, 2], AM, [3]))
        self.assertIn("50% of 300 kW", net.share(worst))

    def test_the_world_grids_pole_is_never_lost(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        self.assertNotIn(0, [f.pole for f in net.faults(robust.Spec(tier=1))])
        self.assertNotIn(0, net.area(1))

    def test_a_budget_weighs_draw_not_poles(self):
        net = robust.Net(self.CHAIN, self.LOADS)
        self.assertEqual(net.faults(robust.Spec(budget=0.6)), [])
        self.assertEqual([f.pole for f in net.faults(robust.Spec(budget=0.4))], [1])
        light = robust.Net(self.CHAIN, [load(15, -1, 10 * AM), load(23, -1)])
        self.assertEqual(light.faults(robust.Spec(budget=0.2)), [])      # 9% stranded

    def test_a_pole_on_a_generator_is_a_root(self):
        chain = [pole(0.5, 0.5)] + self.CHAIN[1:]
        net = robust.Net(chain, self.LOADS, sources=[(-1, 2, -1, 2)])
        self.assertEqual({f.pole for f in net.faults(robust.Spec(tier=1))}, {0, 1})

    def test_with_no_root_the_heaviest_part_is_fed(self):
        net = robust.Net(self.CHAIN[1:], self.LOADS)
        self.assertEqual(net.faults(robust.Spec(tier=1)), [])

    def test_the_area_box(self):
        # a chain of four 8 apart from the grid pole, a machine under the last
        chain = self.CHAIN + [pole(32.5, 0.5)]
        net = robust.Net(chain, [load(31, -1)])
        self.assertEqual([f.pole for f in net.faults(robust.Spec(tier=1))], [1, 2])
        # a 4-tile box is the pole alone: each but the last strands the machine
        self.assertEqual(net.area(2, 4), {2})
        self.assertEqual(sorted(f.pole for f in net.faults(robust.Spec(tier=1, area=4))),
                         [1, 2, 3])
        # a 40-tile box round 8.5 takes the poles to 24.5, and round 16.5 every pole: the
        # machine is the lost poles' own
        self.assertEqual(net.area(1, 40), {1, 2, 3})
        f = net.faults(robust.Spec(tier=1, area=40))
        self.assertEqual([(x.pole, x.cut) for x in f], [(1, [4])])

    def test_a_dnp_pole_does_not_stand(self):
        # a second route round pole 1: it holds, and with that route not built it fails
        bypass = self.CHAIN + [pole(4.5, 12.5, grid=7), pole(12.5, 12.5), pole(20.5, 12.5),
                               pole(24.5, 6.5)]
        net = robust.Net(bypass, self.LOADS)
        self.assertEqual(net.faults(robust.Spec(tier=1)), [])
        net = robust.Net(bypass, self.LOADS, absent=[6])
        self.assertEqual([f.pole for f in net.faults(robust.Spec(tier=1))], [1])


class LocalJudgeTest(unittest.TestCase):
    """The judge looks near a loss first and at the whole network only when that does not
    settle it: the same faults as looking at the whole network for every pole."""

    def test_the_same_faults_as_the_whole_network(self):
        import random
        for seed in range(12):
            rnd = random.Random(seed)
            poles = [pole(0.5, 0.5, grid=7)] + [
                pole(rnd.randrange(0, 70) + 0.5, rnd.randrange(0, 70) + 0.5)
                for _ in range(rnd.randrange(30, 90))]
            loads = [load(rnd.randrange(0, 68), rnd.randrange(0, 68),
                          AM * rnd.choice((1, 2, 5))) for _ in range(40)]
            net = robust.Net(poles, loads)
            for width in (None, 16, 40):
                want = []
                for v in sorted(net._live0):
                    if not net.can_go(v):
                        continue
                    ls, _live = net.lost(net.area(v, width))
                    if ls:
                        want.append(v)
                got = sorted(f.pole for f in net.faults(robust.Spec(tier=1, area=width)))
                self.assertEqual(got, want, (seed, width))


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

    def row(self, n=6, size=(60, 32)):
        # 32 tall: a bypass stands out of reach of the lost pole (a 12-tall strip has no room)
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
        self.assertIn("darkens 1 load (150 kW, 50% of 300 kW) beyond their own supply areas",
                      bad[0].msg)
        self.assertIn("with the poles in its reach (", bad[0].msg)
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
        lay = self.row(n=4, size=(40, 32))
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

    def test_the_game_has_no_cap(self):
        # 4.0.11, measured on 2.1.24: a pole holds every wire that reaches it (40 tried)
        self.assertIsNone(codec.MAX_POLE_WIRES)
        rows = codec.rows_of(self.hub())
        self.assertEqual(len(codec.pole_wires(rows, CAT)), 6)
        self.assertEqual(wire_cap(self.hub(), CAT), ([], []))

    def test_a_hub_past_the_cap_is_said(self):
        # a pack whose game has a cap
        saved, codec.MAX_POLE_WIRES = codec.MAX_POLE_WIRES, 5
        self.addCleanup(setattr, codec, "MAX_POLE_WIRES", saved)
        lines, checks = wire_cap(self.hub(), CAT)
        self.assertEqual(len(checks), 1, lines)
        c = checks[0]
        self.assertEqual(c.code, "wire-cap")
        self.assertEqual(c.where, "pole p/hub")
        self.assertIn(f"has {codec.MAX_POLE_WIRES} copper wires, the cap", c.msg)
        self.assertIn("`stop_on wire-cap`", c.msg)
        self.assertIn("2 wire networks where 1 reach network stand", lines[0])

    def test_under_the_cap_nothing_is_said(self):
        saved, codec.MAX_POLE_WIRES = codec.MAX_POLE_WIRES, 5
        self.addCleanup(setattr, codec, "MAX_POLE_WIRES", saved)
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
        self.assertIn("tier 1 is offered", str(got.exception))


if __name__ == "__main__":
    unittest.main()
