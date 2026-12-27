"""The judge on small hand-placed layouts (SPEC part 6 J1-J7, part 5 A4-A8, part 4 N3, part 13 F1).

Each design is a few chests (``tests/_judgekit.HEAD``: ``Src`` and ``Dst``, one chest with one
item port on its cell); the route pieces are placed by hand, as the router would place them, so each
test holds one thing the judge must see. Directions: an inserter faces the side it picks from.
"""
import os
import tempfile
import unittest
from unittest import mock

from fk import config
from fk.judge import calls as judgecalls
from fk.judge import flat as flatmod
from fk.judge.table import Verdict, verdict_of, JudgeNet
from fk.layout import text as fkp_text
from fk.report import DESIGN_BOUND, LIMITED, UNRESOLVED
from fk.router import Effort, Options
from fk.router.options import Scoped

from tests._judgekit import (asks, belts, cat, codes, design, judge, lay, rows_of, standing)
from tests._marks import xfail


def setUpModule():
    """F2: every test here reads inserter hands: the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


ONE = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
net n: a.take rate={rate} -> b.fill rate={rate}
'''
#: a basic inserter out of a, belts east, a basic inserter into b
LINE = (["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 7)
        + ["~n/i1 inserter 7,0 W net=n"])

TWO = '''
a = Src<item=iron-plate> @(0, 0)
b1 = Dst<item=iron-plate> @(4, 2)
b2 = Dst<item=iron-plate> @(8, 2)
net n: a.take -> b1.fill {r1}, b2.fill {r2}
'''
#: one basic inserter onto a belt; b1 and b2 each take off it with a basic inserter, b1 first
TWO_LINE = (["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 10)
            + ["~n/i1 inserter 4,1 N net=n", "~n/i2 inserter 8,1 N net=n"])


def one(rate="0.5/s"):
    return design(ONE.format(rate=rate))


FLUID_PAIR = '''
module FIn box (0, 0) (0, 0) {{
  port out: out water @(0, 0, e)
}}
module FOut box (0, 0) (0, 0) {{
  port feed: in water @(0, 0, w)
}}
s = FIn @(0, 0)
t = FOut @({far}, 0)
net w: s.out{asked} -> t.feed{asked}
'''

class Grades(unittest.TestCase):
    """J1: reach, leaks and asks, each failing alone."""

    def test_J1_a_joined_net_with_its_ask_met_is_complete(self):
        d = one()
        j = judge(d, lay(standing(d), LINE))
        self.assertTrue(j.verdict.complete)
        n = j.of("n")
        self.assertTrue(n.routed and n.connected and n.met and not n.leaks)
        for r in j.rows:
            self.assertTrue(r.met)
            self.assertAlmostEqual(r.got, 0.5)

    def test_J1_a_gap_in_the_belt_is_not_connected(self):
        d = one()
        j = judge(d, lay(standing(d), LINE, remove=["~n/b4"]))
        n = j.of("n")
        self.assertTrue(n.routed)                 # it has pieces
        self.assertFalse(n.connected)
        self.assertFalse(j.verdict.complete)
        self.assertTrue(codes(j, "no-route") or codes(j, "partly-connected"))

    def test_J1_a_belt_running_away_from_the_consumer_is_not_connected(self):
        d = one()
        j = judge(d, lay(standing(d), ["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 7, d="W")
                        + ["~n/i1 inserter 7,0 W net=n"]))
        self.assertFalse(j.of("n").connected)

    def test_J1_A4_joined_but_short_of_the_ask_is_short(self):
        d = one("2/s")
        j = judge(d, lay(standing(d), LINE))
        n = j.of("n")
        self.assertTrue(n.connected and not n.leaks)
        self.assertFalse(n.met)
        self.assertFalse(j.verdict.complete)
        for r in j.rows:
            self.assertFalse(r.met)
            self.assertLess(r.got, 1.0)           # one basic inserter at hand 1
        self.assertEqual(len(codes(j, "short")), 2)

    def test_J1_items_dropped_onto_another_nets_belt_leak(self):
        d = design('''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
''')
        m = (["~m/i0 inserter 1,4 W net=m"] + belts("~m/b", 4, 2, 7, net="m")
             + ["~m/i1 inserter 7,4 W net=m"])
        clean = judge(d, lay(standing(d), LINE + m))
        self.assertTrue(clean.verdict.complete, clean.lines)
        # an inserter of n takes iron off n's belt and drops it onto m's belt
        bad = judge(d, lay(standing(d), LINE + m + ["~n/x long-handed-inserter 5,2 N net=n"]))
        self.assertFalse(bad.verdict.complete)
        self.assertEqual(bad.verdict.leaking, 1)
        self.assertTrue(any(n.leaks for n in bad.nets))
        self.assertTrue(codes(bad, "leak"))

    def test_J1_a_belt_side_loading_another_nets_belt_leaks(self):
        d = design('''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
''')
        m = (["~m/i0 inserter 1,4 W net=m"] + belts("~m/b", 4, 2, 7, net="m")
             + ["~m/i1 inserter 7,4 W net=m"])
        # n's belt branches off a splitter-free tee: a second inserter of n feeds a belt that
        # runs south into the side of m's belt
        side = ["~n/x inserter 3,1 N net=n", "~n/y0 transport-belt 3,2 S net=n",
                "~n/y1 transport-belt 3,3 S net=n"]
        j = judge(d, lay(standing(d), LINE + m + side))
        self.assertIn("leak", [f.code for f in j.findings])
        texts = " ".join(t for n in j.nets for t in n.leaks)
        self.assertIn("n", texts)
        self.assertGreaterEqual(j.verdict.leaking, 1)

    def test_J1_an_inserter_dropping_into_another_nets_chest_leaks(self):
        d = design('''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(6, 2)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
''')
        m = (["~m/i0 inserter 1,4 W net=m"] + belts("~m/b", 4, 2, 7, net="m")
             + ["~m/i1 inserter 6,3 S net=m"])
        # an iron chest takes anything: n's inserter puts iron plates into the copper chest
        j = judge(d, lay(standing(d), LINE + m + ["~n/x inserter 6,1 N net=n"]))
        self.assertTrue(codes(j, "leak"), j.lines)

    def test_J2_J6_a_net_with_nothing_placed_is_a_row_and_a_finding_never_raised(self):
        d = one()
        j = judge(d, standing(d))
        n = j.of("n")
        self.assertFalse(n.routed)
        self.assertTrue(n.reason)
        self.assertEqual(j.verdict.unrouted, 1)
        self.assertTrue(codes(j, "unrouted"))
        self.assertEqual({r.port for r in j.rows}, {"a.take", "b.fill"})


class Asks(unittest.TestCase):
    """A4, A6, A7 and first come first served on a full lane (C5)."""

    def test_A4_each_alone_met_but_not_together_is_short(self):
        # one basic inserter (0.857/s) feeds two consumers asking 0.5/s each
        d = design(TWO.format(r1="rate=0.5/s", r2="rate=0.5/s"))
        j = judge(d, lay(standing(d), TWO_LINE))
        rows = rows_of(j)
        for p in ("b1.fill", "b2.fill"):
            self.assertGreaterEqual(rows[p].alone, 0.5 * config.ASK)
        self.assertFalse(rows["b2.fill"].met)
        self.assertFalse(j.of("n").met)
        self.assertLess(j.of("n").got, 1.0 * config.ASK)

    def test_A4_C5_first_come_first_served_on_a_full_belt(self):
        # NOTES "Router pass 6": consumers in the order items reach them, each given what the
        # route still carries once those before it have theirs
        d = design(TWO.format(r1="rate=0.5/s", r2="rate=0.5/s"))
        rows = rows_of(judge(d, lay(standing(d), TWO_LINE)))
        self.assertAlmostEqual(rows["b1.fill"].together, 0.5, places=3)
        self.assertTrue(rows["b1.fill"].met)
        self.assertAlmostEqual(rows["b2.fill"].together, 60 / 70 - 0.5, places=2)

    def test_A6_an_intermittent_connection_is_tested_alone_and_left_out(self):
        # b2 alone at 0.8/s fits the 0.857/s inserter; with b1 it would not
        src = TWO.replace("a.take ->", "a.take rate=1/s ->")
        plain = design(src.format(r1="rate=0.5/s", r2="rate=0.8/s"))
        j = judge(plain, lay(standing(plain), TWO_LINE))
        self.assertFalse(j.of("n").met)
        inter = design(src.format(r1="rate=0.5/s", r2="rate=0.8/s intermittent"))
        j = judge(inter, lay(standing(inter), TWO_LINE))
        rows = rows_of(j)
        self.assertTrue(rows["b2.fill"].intermittent)
        self.assertTrue(rows["b2.fill"].met)
        self.assertTrue(rows["b1.fill"].met)
        self.assertTrue(j.of("n").met, j.lines)
        self.assertAlmostEqual(j.of("n").asked, 0.5)          # left out of the net's total

    def test_A6_J3_an_intermittent_connection_is_owed_its_rate_from_an_unrated_driver(self):
        d = design(TWO.format(r1="rate=0.5/s", r2="rate=0.8/s intermittent"))
        j = judge(d, lay(standing(d), TWO_LINE))
        self.assertNotEqual(j.of("n").cls, DESIGN_BOUND, j.lines)
        self.assertTrue(rows_of(j)["b2.fill"].met, j.lines)

    def test_A6_an_intermittent_connection_is_left_out_of_the_total_and_the_others_test(self):
        d = design(TWO.format(r1="rate=0.5/s", r2="rate=0.8/s intermittent"))
        j = judge(d, lay(standing(d), TWO_LINE))
        rows = rows_of(j)
        self.assertAlmostEqual(j.of("n").asked, 0.5)
        self.assertTrue(rows["b2.fill"].intermittent)
        self.assertIsNone(rows["b2.fill"].together)          # graded on alone only
        self.assertTrue(rows["b1.fill"].met)
        self.assertAlmostEqual(rows["b1.fill"].together, 0.5)

    def test_A6_rate_0_owes_joining_only(self):
        d = design(TWO.format(r1="rate=0.5/s", r2="rate=0"))
        j = judge(d, lay(standing(d), TWO_LINE))
        self.assertTrue(rows_of(j)["b2.fill"].met)
        self.assertTrue(j.verdict.complete, j.lines)
        cut = judge(d, lay(standing(d), TWO_LINE, remove=["~n/i2"]))
        self.assertFalse(cut.of("n").connected)             # joining is still owed

    def test_A7_an_ask_is_met_within_the_one_tolerance(self):
        got = 60 / 70                                        # one basic inserter, chest to belt
        for asked, met in ((got, True), (got / config.ASK * 0.9999, True),
                           (got / config.ASK * 1.01, False)):
            d = one(f"{asked:.6f}/s")
            j = judge(d, lay(standing(d), LINE))
            self.assertEqual(j.of("n").met, met, (asked, j.lines))

    def test_A7_the_judge_compares_through_config_met(self):
        d = one("1.6/s")                                     # 0.857 of 1.6: short at 0.99
        layout = lay(standing(d), LINE)
        self.assertFalse(judge(d, layout).of("n").met)
        with mock.patch.object(config, "ASK", 0.5):
            self.assertTrue(judge(d, layout).of("n").met)
        calls = []
        real = config.met
        with mock.patch.object(config, "met", lambda a, g: calls.append((a, g)) or real(a, g)):
            judge(d, layout)
        self.assertTrue(calls)


class Classes(unittest.TestCase):
    """J3 (the classes of a shortfall) and J4."""

    def test_A5_J3_supply_below_the_ask_is_design_bound(self):
        d = design('''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
net n: a.take rate=0.3/s -> b.fill rate=0.6/s
''')
        j = judge(d, lay(standing(d), LINE))
        n = j.of("n")
        self.assertEqual(n.cls, DESIGN_BOUND, j.lines)
        self.assertIn("supply", n.bound)
        self.assertEqual(j.verdict.design_bound, 1)

    def test_J3_a_port_narrower_than_the_ask_is_design_bound(self):
        # an edge port crossed by the player's yellow belt (15/s) asked 20/s
        d = design('''
module Edge box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = Src<item=iron-plate> @(0, 0)
b = Edge @(8, 0)
net n: a.take -> b.feed rate=20/s
''')
        # the belt at the port is the player's own (a seed): the toolkit may not change its tier
        j = judge(d, lay(standing(d), LINE[:1] + belts("~n/b", 0, 2, 7)
                         + ["~n/s7 transport-belt 7,0 E net=n own=player seed=1"]))
        n = j.of("n")
        self.assertEqual(n.cls, DESIGN_BOUND, j.lines)
        self.assertIn("narrower", n.bound)

    WALLED = '''
module Wall box (0, 0) (0, 0) {
  c = Chest @(0, 0)
}
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
w1 = Wall @(1, 0)
w2 = Wall @(-1, 0)
w3 = Wall @(0, 1)
w4 = Wall @(0, -1)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
'''
    DEEPER = """
w5 = Wall @(2, 0)
w6 = Wall @(-2, 0)
w7 = Wall @(0, 2)
w8 = Wall @(0, -2)
"""

    def test_J3_placements_that_shut_a_connection_in_are_design_bound(self):
        # walled in two deep: no inserter, short or long-handed, can stand where it reaches
        d = design(self.WALLED + self.DEEPER)
        j = judge(d, standing(d))
        n = j.of("n")
        self.assertEqual(n.cls, DESIGN_BOUND, j.lines)
        # the port then can take nothing, which is also a stated bound
        self.assertTrue("shut in" in n.bound or "narrower" in n.bound, n.bound)

    def test_J3_one_ring_of_walls_does_not_prove_a_connection_shut_in(self):
        d = design(self.WALLED)
        j = judge(d, standing(d))
        self.assertNotEqual(j.of("n").cls, DESIGN_BOUND, j.lines)

    def test_J3_a_seed_in_the_way_is_design_bound(self):
        # the player's own seeded inserter (own=player) is what holds the net back: the toolkit
        # may not change it (S3)
        d = one("2/s")
        layout = lay(standing(d), ["~n/i0 inserter 1,0 W net=n own=player seed=1"] + LINE[1:])
        j = judge(d, layout)
        n = j.of("n")
        self.assertTrue(n.connected)
        self.assertEqual(n.cls, DESIGN_BOUND, j.lines)
        self.assertIn("seed", n.bound)

    def test_J3_a_long_pipe_run_needs_a_pump_and_is_design_bound(self):
        d = design('''
module FIn box (0, 0) (0, 0) {
  port out: out water @(0, 0, e)
}
module FOut box (0, 0) (0, 0) {
  port feed: in water @(0, 0, w)
}
s = FIn @(0, 0)
t = FOut @(400, 0)
net w: s.out rate=100/s -> t.feed rate=100/s
''')
        pipes = [f"~w/p{x} pipe {x},0 net=w" for x in range(1, 400)]
        j = judge(d, lay(standing(d), pipes))
        n = j.of("w")
        self.assertEqual(n.cls, DESIGN_BOUND, j.lines)
        self.assertIn("pump", n.bound)
        near = design('''
module FIn box (0, 0) (0, 0) {
  port out: out water @(0, 0, e)
}
module FOut box (0, 0) (0, 0) {
  port feed: in water @(0, 0, w)
}
s = FIn @(0, 0)
t = FOut @(40, 0)
net w: s.out rate=100/s -> t.feed rate=100/s
''')
        short = judge(near, lay(standing(near), [f"~w/p{x} pipe {x},0 net=w" for x in range(1, 40)]))
        self.assertTrue(short.verdict.complete, short.lines)

    def test_N5_a_long_run_of_pipes_that_name_no_net_needs_a_pump(self):
        # a Literal's or a player's pipes carry no net name; the run is the net's by its ends
        def run(far, asked="", pump=False):
            d = design(FLUID_PAIR.format(far=far, asked=asked))
            pipes = [f"p{x} pipe {x},0" for x in range(1, far) if not (pump and x in (200, 201))]
            return judge(d, lay(standing(d), pipes + (["pu pump 200,0 E"] if pump else [])))
        for asked in (" rate=100/s", ""):
            n = run(322, asked).of("w")                                    # pipes 1..321
            self.assertEqual(n.cls, DESIGN_BOUND)
            self.assertIn("pump", n.bound)
        self.assertTrue(run(321, " rate=100/s").verdict.complete)         # pipes 1..320
        pumped = run(402, "", pump=True)
        self.assertTrue(pumped.verdict.complete, pumped.lines)

    def test_N5_a_boiler_passes_its_water_on_and_the_run_with_it(self):
        d = design(FLUID_PAIR.format(far=404, asked=""))
        pipes = [f"p{x} pipe {x},0" for x in range(1, 404) if not 200 <= x <= 202]
        j = judge(d, lay(standing(d), pipes + ["b boiler 201,0"]))
        self.assertEqual(j.of("w").cls, DESIGN_BOUND, j.lines)

    def test_J3_short_on_its_own_hands_is_unresolved_and_says_the_hands_that_fit(self):
        d = one("2/s")
        j = judge(d, lay(standing(d), LINE), options=Options())
        n = j.of("n")
        self.assertEqual(n.cls, UNRESOLVED, j.lines)
        self.assertIn("limited by the hands that fit", n.where)
        self.assertEqual(j.verdict.unresolved, 1)

    def test_J3_slower_inserters_asked_by_the_script_are_limited_by_setting(self):
        d = one("2/s")
        opts = Options(effort=Scoped(Effort(inserters=("inserter",))))
        j = judge(d, lay(standing(d), LINE), options=opts)
        n = j.of("n")
        self.assertEqual(n.cls, LIMITED, j.lines)
        self.assertIn("effort.inserters", n.bound)
        self.assertEqual(j.verdict.limited, 1)

    def test_J3_without_options_the_judge_classes_on_the_design_alone(self):
        d = one("2/s")
        self.assertEqual(judge(d, lay(standing(d), LINE)).of("n").cls, UNRESOLVED)

    def test_J4_no_setting_turns_a_shortfall_into_design_bound(self):
        d = one("2/s")
        layout = lay(standing(d), LINE)
        for eff in (Effort(), Effort(inserters=("burner-inserter",)),
                    Effort(lanes=True, ground=True, width=True, tier="fast-transport-belt"),
                    Effort(inserters=("inserter",), tier="")):
            j = judge(d, layout, options=Options(effort=Scoped(eff), work=1))
            self.assertNotEqual(j.of("n").cls, DESIGN_BOUND, (eff, j.lines))
        # a design bound stays design-bound whatever the setting
        b = design(ONE.format(rate="2/s"))
        seeded = lay(standing(b), ["~n/i0 inserter 1,0 W net=n own=player seed=1"] + LINE[1:])
        for eff in (Effort(), Effort(inserters=("inserter",))):
            j = judge(b, seeded, options=Options(effort=Scoped(eff)))
            self.assertEqual(j.of("n").cls, DESIGN_BOUND, j.lines)


class Verdicts(unittest.TestCase):
    """J5: one verdict line, complete or short with five counts."""

    def test_J5_the_verdict_line(self):
        self.assertEqual(Verdict(True).line(), "verdict: complete")
        line = Verdict(False, 1, 2, 3, 4, 5).line()
        self.assertTrue(line.startswith("verdict: short"))
        for n, word in ((1, "not routed"), (2, "leaking"), (3, "design-bound"),
                        (4, "limited by setting"), (5, "unresolved")):
            self.assertIn(f"{n} {word}", line)

    def test_J5_a_judged_compile_ends_with_its_verdict_line(self):
        d = one("2/s")
        j = judge(d, lay(standing(d), LINE))
        self.assertEqual(j.lines[-1], j.verdict.line())
        self.assertEqual(j.lines[-1], "verdict: short (0 not routed, 0 leaking, 0 design-bound, "
                                      "0 limited by setting, 1 unresolved)")
        ok = one()
        j = judge(ok, lay(standing(ok), LINE))
        self.assertEqual(j.lines[-1], "verdict: complete")

    def test_J5_complete_only_when_every_net_is_connected_leak_free_and_met(self):
        good = JudgeNet("a", True, True)
        self.assertTrue(verdict_of([good]).complete)
        for bad in (JudgeNet("b", False, False, cls=UNRESOLVED),
                    JudgeNet("b", True, False, cls=UNRESOLVED),
                    JudgeNet("b", True, True, leaks=("x",)),
                    JudgeNet("b", True, True, met=False, cls=DESIGN_BOUND)):
            self.assertFalse(verdict_of([good, bad]).complete, bad)


class Flat(unittest.TestCase):
    """J7: the judge is handed the flat design; module boundaries change nothing it finds."""

    def test_J7_ports_are_resolved_to_cells_and_edges(self):
        d = design('''
module Edge box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = Src<item=iron-plate> @(3, 2)
b = Edge @(8, 0)
net n: a.take rate=1/s -> b.feed rate=1/s
''')
        f = flatmod.flatten(d, standing(d), asks(d))
        conns = {c.port: c for c in f.net("n").connections}
        self.assertEqual(conns["a.take"].cells, ((3, 2),))
        self.assertIsNone(conns["a.take"].edge)
        self.assertEqual(tuple(conns["b.feed"].edge), ((8, 0), "w"))
        self.assertEqual(flatmod.across(conns["b.feed"].edge), (7, 0))
        self.assertEqual(conns["a.take"].figure, 1.0)

    def test_J7_a_module_tree_judges_as_the_same_entities_without_it(self):
        flat_src = ONE.format(rate="0.5/s")
        nested = '''
module Top box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.5/s -> b.fill rate=0.5/s
}
t = Top @(0, 0)
'''
        d1 = design(flat_src)
        j1 = judge(d1, lay(standing(d1), LINE))
        d2 = design(nested)
        j2 = judge(d2, lay(standing(d2), [r.replace("~n/", "~t/n/").replace("net=n", "net=t/n")
                                          for r in LINE]))
        strip = lambda j: sorted((r.port.split("/")[-1], r.role, r.asked, round(r.alone, 6),
                                  round(r.together, 6), r.met) for r in j.rows)
        self.assertEqual(strip(j1), strip(j2))
        self.assertEqual(j1.verdict, j2.verdict)

    def test_J7_nets_joined_at_a_port_are_one_net(self):
        # a module's port where its inner net meets the net outside: one net to the judge
        d = design('''
module Box box (0, 0) (4, 0) {
  b = Dst<item=iron-plate> @(4, 0)
  port in: in iron-plate @(0, 0, w)
  net inner: in -> b.fill rate=0.5/s
}
a = Src<item=iron-plate> @(0, 0)
x = Box @(4, 0)
net n: a.take rate=0.5/s -> x.in
''')
        f = flatmod.flatten(d, standing(d), asks(d))
        self.assertEqual(len(f.nets), 1)
        joined = f.nets[0]
        self.assertEqual(set(joined.parts), {"n", "x/inner"})
        self.assertEqual({c.port for c in joined.connections}, {"a.take", "x/b.fill"})
        layout = lay(standing(d), LINE)
        j = judge(d, layout)
        self.assertEqual(len(j.nets), 1)
        self.assertTrue(j.verdict.complete, j.lines)


class Alone(unittest.TestCase):
    """A8: a unit judged alone and in place, on the same basis."""

    SRC = '''
module U box (0, 0) (8, 0) {
  a = Src<item=iron-plate> @(0, 0)
  b = Dst<item=iron-plate> @(8, 0)
  net n: a.take rate=0.6/s -> b.fill rate=0.6/s
}
u = U @(0, 0)
c = Src<item=copper-plate> @(0, 4)
e = Dst<item=copper-plate> @(8, 4)
net m: c.take rate=0.5/s -> e.fill rate=0.5/s
'''

    def test_A8_B9_a_unit_judged_alone_gets_the_figures_it_gets_in_place(self):
        d = design(self.SRC)
        layout = lay(standing(d), [r.replace("~n/", "~u/n/").replace("net=n", "net=u/n")
                                   for r in LINE])
        t = asks(d)
        whole = judge(d, layout, t)
        alone = judgecalls.judge_unit(d, layout, t, "u", catalog=cat())
        self.assertEqual([n.net for n in alone.nets], ["u/n"])
        self.assertEqual(rows_of(alone), rows_of(whole, "u/n"))
        self.assertEqual(alone.of("u/n"), whole.of("u/n"))

    def test_B9_one_net_judged_alone_is_its_row_in_the_whole(self):
        d = design(self.SRC)
        layout = lay(standing(d), [r.replace("~n/", "~u/n/").replace("net=n", "net=u/n")
                                   for r in LINE])
        t = asks(d)
        whole = judge(d, layout, t)
        one_net = judgecalls.judge_net(d, layout, t, "m", catalog=cat())
        self.assertEqual([n.net for n in one_net.nets], ["m"])
        self.assertEqual(one_net.of("m"), whole.of("m"))


class FromAFile(unittest.TestCase):
    """B3, L3: a layout written to a file and read back judges as the layout itself."""

    def test_B3_a_layout_read_from_a_file_judges_the_same(self):
        d = one("2/s")
        layout = lay(standing(d), LINE)
        t = asks(d)
        before = judge(d, layout, t)
        with tempfile.TemporaryDirectory() as folder:
            p = os.path.join(folder, "t.fkp")
            fkp_text.save(layout, p, cat())
            back = fkp_text.load(p, design=d)
        after = judge(d, back, t)
        self.assertEqual(after.lines, before.lines)
        self.assertEqual(after.rows, before.rows)

    def test_B3_the_api_reads_a_layout_for_the_judge(self):
        from fk import api
        d = one()
        layout = lay(standing(d), LINE)
        with tempfile.TemporaryDirectory() as folder:
            p = os.path.join(folder, "t.fkp")
            fkp_text.save(layout, p, cat())
            back = api.read_layout(p, design=d)
        self.assertTrue(judge(d, back).verdict.complete)


class Reach(unittest.TestCase):
    """N3: the reach modes, and the default (every driver reaches every consumer)."""

    SRC = '''
a1 = Src<item=iron-plate> @(0, 0)
a2 = Src<item=iron-plate> @(0, 4)
b1 = Dst<item=iron-plate> @(8, 0)
b2 = Dst<item=iron-plate> @(8, 4)
net n{words}: a1.take, a2.take -> b1.fill rate=0, b2.fill rate=0
'''
    #: two separate lines: a1 -> b1 and a2 -> b2, nothing between them
    APART = (LINE + ["~n/j0 inserter 1,4 W net=n"] + belts("~n/c", 4, 2, 7)
             + ["~n/j1 inserter 7,4 W net=n"])

    def test_N3_by_default_every_driver_reaches_every_consumer(self):
        d = design(self.SRC.format(words=""))
        j = judge(d, lay(standing(d), self.APART))
        self.assertFalse(j.of("n").connected)

    def test_N3_any_wants_each_reached_by_some(self):
        d = design(self.SRC.format(words=" any"))
        j = judge(d, lay(standing(d), self.APART))
        self.assertTrue(j.of("n").connected, j.lines)
        # with b2's line cut, b2 is reached by no driver
        cut = judge(d, lay(standing(d), self.APART, remove=["~n/j1"]))
        self.assertFalse(cut.of("n").connected)


if __name__ == "__main__":
    unittest.main()
