"""The lane graph at work (SPEC F1, A4, C5): what the flow solver carries over hand-placed belts
(``fk.judge.flow``), and what items reach which lane (``lanes.contents``, ``lanes.reach``). The
layouts are small rows of layout text, each entity at its origin cell.

The prototype's item-aware solver (supplies and demands by item, machines with recipes, a sink
served last) has no counterpart: ``flow.solve`` is a max-flow of rates. Where a test there told
items apart by lane, ``lanes.contents`` tells them apart here.
"""
import unittest

from fk.facts import rates
from fk.judge import lanes
from tests._lanekit import (COAL, COPPER, INF, IRON, ORE, Conn, belt_row, graph, maxflow,
                            netflow)


def setUpModule():
    """F2: the lane graph reads inserter hands, so the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def one(lg, a, b, rate=INF):
    """The flow from one node to another."""
    return maxflow(lg, [([a], rate)], [([b], INF)])


class Solver(unittest.TestCase):
    def test_F1_a_lane_caps_its_source(self):
        lg = graph(belt_row("a/b", 0, 0, 5))
        f = one(lg, ("a/b0", "L"), ("a/b4", "L"), 10)
        self.assertAlmostEqual(f.value, 7.5)
        self.assertTrue(any(c.kind == "lane" and abs(c.rate - 7.5) < 1e-9 for c in f.cut))
        self.assertAlmostEqual(f.through[("a/b2", "L")], 7.5)

    def test_F1_a_lane_never_changes_lane(self):
        lg = graph(belt_row("a/b", 0, 0, 5))
        self.assertEqual(one(lg, ("a/b0", "L"), ("a/b4", "R")).value, 0.0)
        self.assertAlmostEqual(one(lg, ("a/b0", "R"), ("a/b4", "R"), 3).value, 3.0)

    def test_F2_a_faster_belt_carries_more(self):
        lg = graph(belt_row("a/b", 0, 0, 5, name="fast-transport-belt"))
        self.assertAlmostEqual(one(lg, ("a/b0", "L"), ("a/b4", "L"), 20).value, 15.0)

    def test_F2_the_inserter_rate_binds(self):
        # one fast inserter feeds a chest that would take 4/s; it picks from a moving belt
        rows = belt_row("a/b", 0, 0, 3) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/c0 wooden-chest 1,-2"]
        lg = graph(rows)
        f = maxflow(lg, [([("a/b0", "L")], 7)], [([("c/c0", "")], 4)])
        self.assertAlmostEqual(f.value, rates.inserter_rate("fast-inserter", from_belt=True))
        self.assertLess(abs(f.value - 2.717) / 2.717, 0.02)
        self.assertEqual([c.kind for c in f.cut], ["hand"])
        self.assertEqual(f.cut[0].key, "a/i0")

    def test_F1_a_splitter_sends_what_one_side_refuses_to_the_other(self):
        rows = belt_row("a/b", 0, 0, 3) + ["e a/s0 splitter 3,1 E net=a"]     # cells 3,0 and 3,1
        rows += belt_row("a/t", 0, 4, 8) + belt_row("a/u", 1, 4, 8)
        rows += ["e a/i0 fast-inserter 7,-1 S net=a", "e c/c0 wooden-chest 7,-2"]
        lg = graph(rows)
        # the chest takes 1/s of the 6/s: the rest all goes out of the splitter's other side
        both = maxflow(lg, [([("a/b0", "L")], 6)],
                       [([("c/c0", "")], 1), ([("a/u7", "L")], INF)])
        self.assertAlmostEqual(both.value, 6.0)
        self.assertAlmostEqual(one(lg, ("a/b0", "L"), ("a/u7", "L"), 6).value, 6.0)
        self.assertAlmostEqual(one(lg, ("a/b0", "L"), ("a/t7", "L"), 6).value, 6.0)
        # a splitter's lane is two lanes wide, but a half passes one lane's rate
        self.assertAlmostEqual(one(lg, ("a/b0", "L"), ("a/u7", "L"), 15).value, 7.5)

    def test_F1_side_load_squeezes_two_lanes_into_one(self):
        rows = belt_row("a/b", 0, 0, 6) + [f"e s/b{j} transport-belt 2,{-j - 1} S net=s"
                                            for j in range(4)]
        lg = graph(rows)
        # both lanes of the source, 5/s each, land on the near lane: one lane's 7.5 comes out
        f = maxflow(lg, [([("s/b3", "L"), ("s/b3", "R")], 10)], [([("a/b5", "L")], INF)])
        self.assertAlmostEqual(f.value, 7.5)
        self.assertEqual(one(lg, ("s/b3", "L"), ("a/b5", "R")).value, 0.0)
        self.assertEqual(one(lg, ("s/b3", "R"), ("a/b5", "R")).value, 0.0)

    def test_F1_side_load_puts_the_upstream_lane_ahead_in_what_lands(self):
        rows = belt_row("a/b", 0, 0, 6) + [f"e s/b{j} transport-belt 2,{-j - 1} S net=s"
                                            for j in range(4)]
        lg = graph(rows)
        have = lanes.contents(lg, [(("s/b3", "L"), IRON), (("s/b3", "R"), COPPER)])
        self.assertEqual(have[("a/b5", "L")], {IRON, COPPER})
        self.assertNotIn(("a/b5", "R"), have)
        # the source's right lane (the west half, upstream) is rank 1: it is served first
        ranks = {(e.src, e.rank) for e in lg.edges() if e.via == "side"}
        self.assertEqual(ranks, {(("s/b0", "R"), 1), (("s/b0", "L"), 2)})

    def test_F1_underground_side_load_blocks_the_closed_side(self):
        rows = ["e a/u0 underground-belt 2,0 E net=a ug=in",
                "e a/u1 underground-belt 5,0 E net=a ug=out"] + belt_row("a/b", 0, 6, 9)
        rows += [f"e s/b{j} transport-belt 2,{-j - 1} S net=s" for j in range(4)]
        lg = graph(rows)
        # the entrance is open on its upstream side: the source's right lane gets through
        self.assertAlmostEqual(one(lg, ("s/b3", "R"), ("a/b8", "L"), 5).value, 5.0)
        self.assertEqual(one(lg, ("s/b3", "L"), ("a/b8", "L"), 5).value, 0.0)
        have = lanes.contents(lg, [(("s/b3", "L"), IRON), (("s/b3", "R"), COPPER)])
        self.assertEqual(have[("a/b8", "L")], {COPPER})
        self.assertEqual(lg.closed, [(("s/b0", "L"), "a/u0")])

    def test_F1_a_machine_is_an_end_never_a_way_through(self):
        # a chest's hand takes items in; a second inserter beyond it picks from the chest, but
        # items come to it only if the chest is a hold: a plain machine passes none on
        rows = belt_row("a/b", 0, 0, 3) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/f0 stone-furnace 1,-2"]
        lg = graph(rows)
        have = lanes.contents(lg, [(("a/b0", "L"), IRON)])
        self.assertEqual(have[("c/f0", "")], {IRON})
        self.assertFalse([e for e in lg.out.get(("c/f0", ""), ())
                          if e.via != "pickup"])

    def test_F1_reach_follows_every_edge_and_stops_at_a_machine(self):
        rows = belt_row("a/b", 0, 0, 4) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/f0 stone-furnace 1,-2"]
        lg = graph(rows)
        got = lanes.reach(lg, [("a/b0", "L")])
        self.assertTrue({("a/b3", "L"), ("a/i0", ""), ("c/f0", "")} <= got)
        self.assertNotIn(("a/b3", "R"), got)
        # ok limits what may be entered
        got = lanes.reach(lg, [("a/b0", "L")], ok={("a/b1", "L")})
        self.assertEqual(got, {("a/b0", "L"), ("a/b1", "L")})


class FirstCome(unittest.TestCase):
    """A4 (alone and together) and C5 (first come first served along the belt)."""

    def chests(self, n, asks, supply, belt=None):
        rows = belt_row("a/b", 0, 0, 2 * n + 2)
        for k in range(n):
            x = 2 * k + 1
            rows += [f"e a/i{k} fast-inserter {x},-1 S net=a", f"e c{k}/c0 wooden-chest {x},-2"]
        lg = graph(rows)
        conns = [Conn("src", "driver", supply, [("a/b0", "L")])]
        conns += [Conn(f"c{k}", "consumer", asks[k], [(f"c{k}/c0", "")]) for k in range(n)]
        return lg, conns

    def test_C5_belt_order_serves_the_first_machines_first(self):
        lg, conns = self.chests(3, [2, 2, 2], 5)
        alone, together, _total = netflow(lg, "a", conns)
        # each hand alone can carry its 2/s (alone is what it can carry, not capped at the ask)
        self.assertTrue(all(alone[f"c{k}"] >= 2.0 for k in range(3)))
        # but 6/s are not on the belt: the nearest chests get their figures, the last what is left
        self.assertEqual([round(together[f"c{k}"], 6) for k in range(3)], [2.0, 2.0, 1.0])

    def test_A4_both_conditions_are_tested(self):
        # alone each connection is carried, together they are not (6 > 5): not met
        lg, conns = self.chests(3, [2, 2, 2], 5)
        alone, together, total = netflow(lg, "a", conns)
        self.assertTrue(all(alone[f"c{k}"] >= 2 - 1e-9 for k in range(3)))
        self.assertLess(together["c2"], 2.0)
        self.assertAlmostEqual(total, 5.0)
        # supplied enough, both hold
        lg, conns = self.chests(3, [2, 2, 2], 6)
        alone, together, total = netflow(lg, "a", conns)
        self.assertEqual([round(together[f"c{k}"], 6) for k in range(3)], [2.0, 2.0, 2.0])
        self.assertAlmostEqual(total, 6.0)

    def test_A4_a_hand_too_slow_for_its_figure_fails_alone(self):
        lg, conns = self.chests(1, [4], 7)
        alone, together, _total = netflow(lg, "a", conns)
        self.assertLess(alone["c0"], 4.0)
        self.assertAlmostEqual(alone["c0"], rates.inserter_rate("fast-inserter", from_belt=True))
        self.assertLess(together["c0"], 4.0)

    def test_A6_an_intermittent_connection_is_tested_alone_and_left_out_of_the_rest(self):
        lg, conns = self.chests(2, [2, 2], 5)
        conns[2].intermittent = True
        alone, together, total = netflow(lg, "a", conns)
        self.assertIsNone(together["c1"])
        self.assertGreaterEqual(alone["c1"], 2.0)
        self.assertEqual(round(together["c0"], 6), 2.0)

    def test_C5_a_lane_asked_more_than_it_carries_serves_the_nearest_first(self):
        # one lane carries 7.5/s; two ends on it ask 5/s each: the near one gets its 5, the far
        # one what is left, though alone each is carried
        lg = graph(belt_row("a/b", 0, 0, 8))
        conns = [Conn("src", "driver", 10, [("a/b0", "L")]),
                 Conn("far", "consumer", 5, [("a/b6", "L")]),
                 Conn("near", "consumer", 5, [("a/b2", "L")])]
        alone, together, total = netflow(lg, "a", conns)
        self.assertGreaterEqual(min(alone["near"], alone["far"]), 5.0)
        self.assertAlmostEqual(together["near"], 5.0)
        self.assertAlmostEqual(together["far"], 2.5)
        self.assertAlmostEqual(total, 7.5)


class MinerLine(unittest.TestCase):
    """Rory's router case: at most X red belts on a line of miners into smelters. 18 drills (0.5
    ore/s each) above an east belt, then 29 furnaces below it (0.3125 ore/s each), fed by fast
    inserters: 9 ore/s made, 9.06 asked. The flow rises along the drills, peaks between the last
    drill and the first furnace, and falls along the furnaces: red in the middle carries it, red
    at the ends does not."""

    def line(self, red):
        rows = []
        for k in range(18):
            rows.append(f"e d/m{k} electric-mining-drill {3 * k + 1},1 S")
        start = 3 * 18
        for k in range(29):
            x = start + 2 * k
            rows += [f"e f/i{k} fast-inserter {x},4 N net=ore",
                     f"e f/m{k} stone-furnace {x + 1},6"]
        for x in range(0, start + 2 * 29):
            name = "fast-transport-belt" if x in red else "transport-belt"
            rows.append(f"e a/b{x} {name} {x},3 E net=ore")
        lg = graph(rows)
        src = [([(f"d/m{k}", "")], 0.5) for k in range(18)]
        snk = [([(f"f/m{k}", "")], 0.3125) for k in range(29)]
        return lg, maxflow(lg, src, snk)

    def test_F1_F2_red_in_the_middle(self):
        lg, yellow = self.line(())
        self.assertEqual(lg.problems, [])
        self.assertAlmostEqual(yellow.value, 7.5, places=6)
        # over a yellow lane: from the 16th drill's tile to the 5th furnace's
        _lg, full = self.line(set(range(112)))
        over = [x for x in range(112) if full.through.get((f"a/b{x}", "L"), 0.0) > 7.5 + 1e-9]
        self.assertEqual((over[0], over[-1], len(over)), (46, 62, 17))
        self.assertAlmostEqual(full.value, 9.0, places=6)         # every drill's ore gets through
        self.assertAlmostEqual(self.line(set(over))[1].value, 9.0, places=6)
        ends = set(range(9)) | set(range(104, 112))                # 17 red as well
        self.assertAlmostEqual(self.line(ends)[1].value, 7.5, places=6)


class Contents(unittest.TestCase):
    """``lanes.contents``: what items reach which lane, traced along the lane physics. A trunk
    heads east along y=5 (t0, t1, t2); feeds from the north side-load its left lane, from the
    south its right."""

    def belts(self, *rows):
        return graph([f"e {k} transport-belt {x},{y} {d} net=a" for k, x, y, d in rows])

    def traced(self, lg, seeds, key):
        got = lanes.contents(lg, [((k, ln), item) for k, (li, ri) in seeds.items()
                                  for ln, items in (("L", li), ("R", ri)) for item in items])
        return {ln: set(got.get((key, ln), ())) for ln in "LR"}

    def test_F1_two_side_loads_make_the_pair(self):
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"), ("t/a", 5, 4, "S"),
                        ("t/b", 5, 6, "N"))
        got = self.traced(lg, {"t/a": ([IRON], [IRON]), "t/b": ([COAL], [COAL])}, "t/t1")
        self.assertEqual(got, {"L": {IRON}, "R": {COAL}})

    def test_F1_one_side_feed_with_nothing_behind_turns_and_keeps_both_lanes(self):
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"), ("t/a", 5, 4, "S"))
        got = self.traced(lg, {"t/a": ([IRON], [COAL])}, "t/t1")
        self.assertEqual(got, {"L": {IRON}, "R": {COAL}})

    def test_F1_an_empty_root_belt_is_the_stub(self):
        """A into the second belt, the empty root behind it: a side-load, A on the left lane."""
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"), ("t/t2", 7, 5, "E"),
                        ("t/a", 6, 4, "S"))
        got = self.traced(lg, {"t/a": ([IRON], [IRON])}, "t/t2")
        self.assertEqual(got, {"L": {IRON}, "R": set()})

    def test_F1_side_loads_apart_on_the_stem(self):
        """A at t1 and B at t2: still A left, B right downstream."""
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"), ("t/t2", 7, 5, "E"),
                        ("t/t3", 8, 5, "E"), ("t/a", 6, 4, "S"), ("t/b", 7, 6, "N"))
        got = self.traced(lg, {"t/a": ([IRON], [IRON]), "t/b": ([COAL], [COAL])}, "t/t3")
        self.assertEqual(got, {"L": {IRON}, "R": {COAL}})

    def test_F1_a_feed_that_carries_two_items_puts_both_on_one_lane(self):
        """The leak: B's belt still carries its pair's leftover iron on one lane."""
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"), ("t/a", 5, 4, "S"),
                        ("t/b", 5, 6, "N"))
        got = self.traced(lg, {"t/a": ([COPPER], [COPPER]), "t/b": ([IRON], [COAL])}, "t/t1")
        self.assertEqual(got, {"L": {COPPER}, "R": {IRON, COAL}})

    def test_F1_items_ride_on_past_where_nothing_picks_them(self):
        lg = self.belts(*[(f"t/t{i}", 5 + i, 5, "E") for i in range(6)])
        got = self.traced(lg, {"t/t0": ([IRON], [COPPER])}, "t/t5")
        self.assertEqual(got, {"L": {IRON}, "R": {COPPER}})

    def test_F1_a_turn_keeps_its_lanes(self):
        lg = self.belts(("t/a0", 5, 5, "E"), ("t/a1", 6, 5, "S"), ("t/a2", 6, 6, "S"))
        got = self.traced(lg, {"t/a0": ([IRON], [COAL])}, "t/a2")
        self.assertEqual(got, {"L": {IRON}, "R": {COAL}})

    def test_F1_a_machine_passes_on_only_what_it_was_seeded_with(self):
        rows = belt_row("a/b", 0, 0, 3) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/f0 stone-furnace 1,-2",
                                           "e a/i1 fast-inserter 2,-3 N net=a",
                                           "e a/b9 transport-belt 2,-4 E net=a"]
        lg = graph(rows)
        have = lanes.contents(lg, [(("a/b0", "L"), ORE)])
        self.assertEqual(have[("c/f0", "")], {ORE})
        self.assertNotIn(("a/b9", "L"), have)             # the furnace hands nothing on

    def test_F1_a_filtered_move_can_be_refused(self):
        lg = self.belts(("t/t0", 5, 5, "E"), ("t/t1", 6, 5, "E"))
        got = lanes.contents(lg, [(("t/t0", "L"), IRON), (("t/t0", "L"), COAL)],
                             passes=lambda e, label: label == IRON)
        self.assertEqual(got[("t/t1", "L")], {IRON})


if __name__ == "__main__":
    unittest.main()
