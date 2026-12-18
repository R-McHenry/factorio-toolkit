"""The lane physics (SPEC F1, F2): the table in ``fk.physics.lanephys``, the rates of belts and
inserters in ``fk.facts.rates``, and the lane graph's edges on small hand-placed layouts
(``fk.judge.lanes``). Directions in the table are 0 N, 4 E, 8 S, 12 W; L and R look along the flow.
"""
import unittest

from fk.facts import rates
from fk.physics import lanephys as phys
from tests._lanekit import CAT, belt_row, edges, graph

N, E, S, W = 0, 4, 8, 12
A, B = frozenset({"A"}), frozenset({"B"})
AB = A | B


def setUpModule():
    """F2: these tests read inserter hands, so the force is stated (research none)."""
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class LaneTable(unittest.TestCase):
    """The rows of the F1 table, as ``fk.physics.lanephys`` holds them."""

    def test_F1_every_rule_has_its_row(self):
        for via in phys.KEEP + ("side", "ug_side", "drop", "turn_drop", "mine", "pickup"):
            self.assertIn(via, phys.RULES)

    def test_F1_straight_turn_tunnel_splitter_keep_lanes(self):
        for via in phys.KEEP:
            moved, blocked = phys.moves(via)
            self.assertEqual({(a, b) for a, b, _r in moved}, {("L", "L"), ("R", "R")})
            self.assertIsNone(blocked)
            self.assertEqual(phys.carry(via, {"L": A, "R": B}), {"L": A, "R": B})

    def test_F1_side_load_puts_both_lanes_on_the_near_lane(self):
        # from the west (moving east): the belt's left side, so its left lane
        self.assertEqual(phys.carry("side", {"L": A, "R": B}, E, N), {"L": AB})
        # from the east (moving west): its right lane
        self.assertEqual(phys.carry("side", {"L": A, "R": B}, W, N), {"R": AB})
        # the lane entering further upstream (the south side, the source's right) goes first
        moved, blocked = phys.moves("side", E, N)
        self.assertEqual(moved, (("R", "L", 1), ("L", "L", 2)))
        self.assertIsNone(blocked)
        # in line is not a side-load: no lane reached
        self.assertEqual(phys.moves("side", N, N), ((), None))
        self.assertEqual(phys.moves("side", S, N), ((), None))

    def test_F1_two_side_loads_make_a_pair(self):
        """A from the left side, B from the right, nothing behind: A on the left lane, B on the
        right."""
        held = {}
        for src, nets in ((E, A), (W, B)):
            for lane, got in phys.carry("side", {"L": nets, "R": nets}, src, N).items():
                held[lane] = held.get(lane, frozenset()) | got
        self.assertEqual(held, {"L": A, "R": B})

    def test_F1_underground_side_load_passes_only_the_open_side(self):
        # an entrance is open upstream (south): from the west, the source's right lane
        moved, blocked = phys.moves("ug_side", E, N, "in")
        self.assertEqual(moved, (("R", "L", 1),))
        self.assertEqual(blocked, "L")
        self.assertEqual(phys.carry("ug_side", {"L": A, "R": B}, E, N, "in"), {"L": B})
        # an exit is open downstream (north): the source's left lane goes through
        moved, blocked = phys.moves("ug_side", E, N, "out")
        self.assertEqual(moved, (("L", "L", 1),))
        self.assertEqual(blocked, "R")
        # a net on the closed lane is lost
        self.assertEqual(phys.carry("ug_side", {"L": A, "R": frozenset()}, E, N, "in"),
                         {"L": frozenset()})

    def test_F1_a_pair_joined_on_an_underground_entrance_keeps_one_lane_of_each(self):
        held = {}
        for src, nets in ((E, A), (W, B)):
            for lane, got in phys.carry("ug_side", {"L": nets, "R": nets}, src, N, "in").items():
                held[lane] = held.get(lane, frozenset()) | got
        self.assertEqual(held, {"L": A, "R": B})

    def test_F1_inserter_drop_across_is_the_far_lane_in_line_the_right(self):
        self.assertEqual(phys.drop_lane(W, N), "L")   # on the belt's right, dropping west
        self.assertEqual(phys.drop_lane(E, N), "R")   # on its left, dropping east
        self.assertEqual(phys.drop_lane(N, N), "R")   # in line, either way
        self.assertEqual(phys.drop_lane(S, N), "R")

    def test_F1_drop_onto_a_turn(self):
        """Measured (2.1.25): onto a turning belt, the inside lane from an outer side, the
        outside lane from an inner side (where the belt comes in or goes out)."""
        come, go = N, W                               # a left turn: inside is the left lane
        self.assertEqual(phys.turn_drop_lane(come, go, N), "L")
        self.assertEqual(phys.turn_drop_lane(come, go, E), "L")
        self.assertEqual(phys.turn_drop_lane(come, go, S), "R")
        self.assertEqual(phys.turn_drop_lane(come, go, W), "R")

    def test_F1_drill_drop_is_the_near_lane(self):
        self.assertEqual(phys.mine_lane(E, N), "L")    # a drill west of the belt, facing east
        self.assertEqual(phys.mine_lane(W, N), "R")
        self.assertEqual(phys.mine_lane(N, N), "R")

    def test_F1_an_unknown_move_is_refused(self):
        with self.assertRaises(ValueError):
            phys.moves("teleport", E, N)

    def test_F1_the_table_as_data_is_the_table(self):
        """``table()`` (the router kernel's rows): every row agrees with the function it lists."""
        t = phys.table()
        self.assertEqual(len(t["moves"]), len(phys.VIAS) * 4 * 4 * 2)
        for via, s, d, ug, moved, blocked in t["moves"]:
            self.assertEqual((moved, blocked), phys.moves(via, s, d, ug))
        for a, b, lane in t["drop_lane"]:
            self.assertEqual(lane, phys.drop_lane(a, b))
        for a, b, lane in t["mine_lane"]:
            self.assertEqual(lane, phys.mine_lane(a, b))
        for a, b, side, lane in t["turn_drop_lane"]:
            self.assertEqual(lane, phys.turn_drop_lane(a, b, side))

    def test_F1_a_belt_fed_from_one_side_with_nothing_behind_is_a_turn(self):
        self.assertEqual(phys.entry("belt", N, E, [(E,)]), "turn")
        self.assertEqual(phys.entry("belt", N, E, [(E,), (N,)]), "side")      # something behind
        self.assertEqual(phys.entry("belt", N, E, [(E,), (W,)]), "side")      # two sides
        self.assertEqual(phys.entry("ug_in", N, E, [(E,)]), "ug_side")
        self.assertIsNone(phys.entry("ug_out", N, N, [(N,)]))                 # an exit's back
        self.assertIsNone(phys.entry("belt", N, S, [(S,)]))                   # head on
        self.assertIsNone(phys.entry("splitter", N, E, [(E,)]))               # a splitter's side

    def test_F1_what_a_fed_tile_holds_and_which_carriers_hold_it(self):
        both = {"L": A, "R": A}
        # one feed from the side, nothing behind: a turn, A on both lanes
        out, lost = phys.fed("belt", N, [(E, both)])
        self.assertEqual((out, lost), ({"L": A, "R": A}, frozenset()))
        # A from the left side, B from the right: a pair
        feeds = [(E, both), (W, {"L": B, "R": B})]
        out, lost = phys.fed("belt", N, feeds)
        self.assertEqual((out, lost), ({"L": A, "R": B}, frozenset()))
        mask = phys.tile_mask({"L": A, "R": B}, feeds)
        self.assertTrue(mask & (1 << phys.mask_bit("belt", 0)))               # a belt heading north
        self.assertFalse(mask & (1 << phys.mask_bit("splitter", 0)))          # a splitter takes none
        # on an underground entrance the closed lane's net is lost
        _out, lost = phys.fed("ug_in", N, [(E, {"L": A, "R": B})])
        self.assertEqual(lost, A)


class Rates(unittest.TestCase):
    """F2: belts, inserters and pumps from the game's data; hands from the stated force."""

    def test_F2_belt_lane_rates_come_from_belt_speed(self):
        self.assertAlmostEqual(rates.belt_lane_rate("transport-belt", CAT), 7.5)
        self.assertAlmostEqual(rates.belt_lane_rate("fast-transport-belt", CAT), 15.0)
        self.assertAlmostEqual(rates.belt_lane_rate("turbo-transport-belt", CAT), 30.0)

    def test_F2_inserter_rates_chest_to_chest_as_measured(self):
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter"), 2.5)
        self.assertAlmostEqual(rates.inserter_rate("inserter"), 60 / 70)
        self.assertAlmostEqual(rates.inserter_rate("long-handed-inserter"), 1.2)
        self.assertAlmostEqual(rates.inserter_rate("burner-inserter"), 60 / 76)
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter", hand=3), 7.5)
        self.assertAlmostEqual(rates.inserter_rate("bulk-inserter", bulk_hand=4), 10.0)
        self.assertAlmostEqual(rates.inserter_rate("stack-inserter"), 12.5)

    def test_F2_a_pickup_from_a_moving_belt_is_quicker(self):
        """Measured in the oracle (2.1.27, hand 1): basic belt to chest 0.917/s against 0.857
        chest to chest; fast 2.717 against 2.5."""
        for name, measured in (("inserter", 0.917), ("fast-inserter", 2.717)):
            got = rates.inserter_rate(name, from_belt=True)
            self.assertLess(abs(got - measured) / measured, 0.02, (name, got))
        self.assertGreater(rates.inserter_rate("fast-inserter", from_belt=True),
                           rates.inserter_rate("fast-inserter"))

    def test_F2_a_drop_onto_a_belt_costs_each_item_past_two_a_quarter_tile(self):
        self.assertAlmostEqual(rates.inserter_rate("fast-inserter", hand=3, onto_belt=True),
                               7.5 * 0.75)
        # measured in the oracle: 3.733, 4.667, 6.917 and 16.367
        for name, hands, belt, got in (
                ("long-handed-inserter", (4, 1), "transport-belt", 3.733),
                ("long-handed-inserter", (4, 1), "turbo-transport-belt", 4.667),
                ("bulk-inserter", (1, 12), "transport-belt", 6.917),
                ("bulk-inserter", (1, 12), "turbo-transport-belt", 16.367)):
            rate = rates.inserter_rate(name, hands[0], hands[1], onto_belt=belt, cat=CAT)
            self.assertLess(abs(rate - got) / got, 0.05, (name, belt, rate))

    def test_F2_an_inserter_of_unknown_speed_has_no_rate(self):
        self.assertIsNone(rates.inserter_rate("modded-inserter"))

    def test_F2_pumps_give_twelve_hundred_a_second(self):
        self.assertAlmostEqual(rates.pump_rate("offshore-pump"), 1200.0)
        self.assertAlmostEqual(rates.pump_rate("pump"), 1200.0)
        with self.assertRaises(NotImplementedError):
            rates.pump_rate("transport-belt")

    def test_F2_hands_come_from_the_stated_force_and_none_stated_is_an_error(self):
        from fk import force
        none = rates.inserter_rate("fast-inserter")
        self.assertAlmostEqual(none, 2.5)
        force.clear()
        try:
            with self.assertRaises(force.NoForce):
                rates.inserter_rate("fast-inserter")
            force.force("all")
            self.assertGreater(rates.inserter_rate("fast-inserter"), none)
            # an explicit hand needs no force: the caller has stated it
            force.clear()
            self.assertAlmostEqual(rates.inserter_rate("fast-inserter", hand=1, bulk_hand=1), 2.5)
        finally:
            force.force("none")

    def test_F2_the_lane_graph_reads_the_stated_force(self):
        from fk import force
        rows = belt_row("a/b", 0, 0, 3) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/c0 wooden-chest 1,-2"]
        one = graph(rows).nodes[("a/i0", "")].cap
        try:
            force.force("all")
            self.assertGreater(graph(rows).nodes[("a/i0", "")].cap, one)
            force.clear()
            with self.assertRaises(force.NoForce):
                graph(rows)
        finally:
            force.force("none")

    def test_F2_lane_graph_capacities_are_the_rates(self):
        rows = belt_row("a/b", 0, 0, 2) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/c0 wooden-chest 1,-2"]
        lg = graph(rows)
        self.assertAlmostEqual(lg.nodes[("a/b0", "L")].cap, 7.5)
        # an inserter that picks from a moving belt is the quicker figure
        self.assertAlmostEqual(lg.nodes[("a/i0", "")].cap,
                               rates.inserter_rate("fast-inserter", from_belt=True))
        self.assertLess(abs(lg.nodes[("a/i0", "")].cap - 2.717) / 2.717, 0.02)


class LaneRules(unittest.TestCase):
    """The edges of the lane graph, one measured rule each (F1)."""

    def test_F1_drop_across_fills_the_far_lane(self):
        rows = ["e a/b0 transport-belt 0,0 E net=a",
                "e a/i0 fast-inserter 0,-1 N net=a",       # on the belt's left, drops south
                "e a/i1 fast-inserter 1,1 S net=a",        # a second belt, from its right
                "e a/b1 transport-belt 1,0 E net=a"]
        drops = edges(graph(rows), "drop")
        self.assertIn((("a/i0", ""), ("a/b0", "R")), drops)
        self.assertIn((("a/i1", ""), ("a/b1", "L")), drops)

    def test_F1_drop_in_line_fills_the_right_lane(self):
        rows = ["e a/b0 transport-belt 1,0 E net=a",
                "e a/i0 fast-inserter 0,0 W net=a",        # behind it: the belt flows away
                "e a/b1 transport-belt 3,0 E net=a",
                "e a/i1 fast-inserter 4,0 E net=a"]        # ahead of it: the belt flows toward
        drops = edges(graph(rows), "drop")
        self.assertIn((("a/i0", ""), ("a/b0", "R")), drops)
        self.assertIn((("a/i1", ""), ("a/b1", "R")), drops)

    def test_F1_drop_onto_a_turn_fills_the_inside_lane_from_an_outer_side(self):
        # 2.1.25, measured on 2.0.77: from either outer side of a turn, the inside lane
        left = ["e a/b0 transport-belt 0,-1 S net=a",       # south, then east: a left turn
                "e a/b1 transport-belt 0,0 E net=a",
                "e a/b2 transport-belt 1,0 E net=a",
                "e a/i0 fast-inserter -1,0 W net=a",        # behind the turn's way out
                "e a/i1 fast-inserter 0,1 S net=a"]         # below it
        drops = edges(graph(left), "drop")
        self.assertIn((("a/i0", ""), ("a/b1", "L")), drops)
        self.assertIn((("a/i1", ""), ("a/b1", "L")), drops)
        right = ["e a/b0 transport-belt 0,-1 S net=a",      # south, then west: a right turn
                 "e a/b1 transport-belt 0,0 W net=a",
                 "e a/b2 transport-belt -1,0 W net=a",
                 "e a/i0 fast-inserter 1,0 E net=a",
                 "e a/i1 fast-inserter 0,1 S net=a"]
        drops = edges(graph(right), "drop")
        self.assertIn((("a/i0", ""), ("a/b1", "R")), drops)
        self.assertIn((("a/i1", ""), ("a/b1", "R")), drops)

    def test_F1_drop_onto_a_turn_fills_the_outside_lane_from_an_inner_side(self):
        # over the belt coming in or going out: the outside lane
        inner = ["e a/b0 transport-belt -1,0 E net=a",      # east, then south: a right turn
                 "e a/b1 transport-belt 0,0 S net=a",
                 "e a/b2 transport-belt 0,1 S net=a",
                 "e a/i0 long-handed-inserter -2,0 W net=a",
                 "e a/i1 long-handed-inserter 0,2 S net=a"]
        drops = edges(graph(inner), "drop")
        self.assertIn((("a/i0", ""), ("a/b1", "L")), drops)
        self.assertIn((("a/i1", ""), ("a/b1", "L")), drops)

    def test_F1_an_underground_exit_takes_a_drop(self):
        rows = ["e a/u0 underground-belt 0,0 E net=a ug=in",
                "e a/u1 underground-belt 3,0 E net=a ug=out",
                "e a/i0 fast-inserter 3,-1 N net=a"]
        self.assertIn((("a/i0", ""), ("a/u1", "R")), edges(graph(rows), "drop"))

    def test_F1_an_underground_exit_takes_drops_from_every_side(self):
        rows = ["e a/u0 underground-belt 0,0 E net=a ug=in",
                "e a/u1 underground-belt 3,0 E net=a ug=out",
                "e a/i0 fast-inserter 3,-1 N net=a",
                "e a/i1 fast-inserter 3,1 S net=a"]
        drops = edges(graph(rows), "drop")
        self.assertIn((("a/i0", ""), ("a/u1", "R")), drops)
        self.assertIn((("a/i1", ""), ("a/u1", "L")), drops)

    def test_F1_drill_drops_on_its_near_lane(self):
        rows = belt_row("a/b", 3, 0, 4) + ["e d/m0 electric-mining-drill 1,1 S",
                                           "e d/m1 electric-mining-drill 1,5 N"]
        mines = edges(graph(rows), "mine")
        self.assertIn((("d/m0", ""), ("a/b1", "L")), mines)
        self.assertIn((("d/m1", ""), ("a/b1", "R")), mines)

    def test_F1_side_load_is_two_to_one_upstream_lane_first(self):
        rows = belt_row("a/b", 0, 0, 4) + [f"e s/b{j} transport-belt 2,{-j - 1} S net=s"
                                            for j in range(2)]
        side = {(e.src, e.dst): e.rank for e in graph(rows).edges() if e.via == "side"}
        # the source flows south onto an east belt: both its lanes onto L; its R lane (the west
        # half) enters further upstream, so it goes first (measured: 14 to 2)
        self.assertEqual(side, {(("s/b0", "R"), ("a/b2", "L")): 1,
                                (("s/b0", "L"), ("a/b2", "L")): 2})

    def test_F1_underground_side_load_passes_the_open_side_only(self):
        src = [f"e s/b{j} transport-belt 2,{-j - 1} S net=s" for j in range(2)]
        entrance = ["e a/u0 underground-belt 2,0 E net=a ug=in",
                    "e a/u1 underground-belt 5,0 E net=a ug=out"]
        lg = graph(entrance + src)
        self.assertEqual(edges(lg, "ug_side"), {(("s/b0", "R"), ("a/u0", "L"))})
        self.assertEqual(lg.closed, [(("s/b0", "L"), "a/u0")])
        exit_ = ["e a/u0 underground-belt -1,0 E net=a ug=in",
                 "e a/u1 underground-belt 2,0 E net=a ug=out"]
        lg = graph(exit_ + src)
        self.assertEqual(edges(lg, "ug_side"), {(("s/b0", "L"), ("a/u1", "L"))})
        self.assertEqual(lg.closed, [(("s/b0", "R"), "a/u1")])

    def test_F1_a_belt_fed_from_one_side_with_nothing_behind_is_a_turn(self):
        rows = ["e a/b0 transport-belt 5,5 E net=a", "e a/b1 transport-belt 6,5 E net=a",
                "e s/b0 transport-belt 5,4 S net=s"]
        lg = graph(rows)
        self.assertEqual(edges(lg, "turn"), {(("s/b0", "L"), ("a/b0", "L")),
                                             (("s/b0", "R"), ("a/b0", "R"))})
        self.assertEqual(edges(lg, "side"), set())

    def test_F1_straight_underground_and_splitter_keep_their_lanes(self):
        rows = ["e a/b0 transport-belt 0,0 E net=a",
                "e a/u0 underground-belt 1,0 E net=a ug=in",
                "e a/u1 underground-belt 4,0 E net=a ug=out",
                "e a/s0 splitter 5,1 E net=a",
                "e a/b1 transport-belt 6,0 E net=a"]
        lg = graph(rows)
        self.assertEqual(edges(lg, "straight") | edges(lg, "tunnel"),
                         {(("a/b0", ln), ("a/u0", ln)) for ln in "LR"}
                         | {(("a/u0", ln), ("a/u1", ln)) for ln in "LR"}
                         | {(("a/u1", ln), ("a/s0", ln)) for ln in "LR"}
                         | {(("a/s0", ln), ("a/b1", ln)) for ln in "LR"})
        self.assertEqual({e.via for e in lg.edges() if e.src == ("a/u0", "L")}, {"tunnel"})

    def test_F1_a_pickup_takes_both_lanes_of_a_belt(self):
        rows = belt_row("a/b", 0, 0, 3) + ["e a/i0 fast-inserter 1,-1 S net=a",
                                           "e c/c0 wooden-chest 1,-2"]
        lg = graph(rows)
        self.assertEqual(edges(lg, "pickup"), {(("a/b1", "L"), ("a/i0", "")),
                                               (("a/b1", "R"), ("a/i0", ""))})

    def test_F1_a_pipe_has_no_lanes(self):
        lg = graph(["e p/p0 pipe 0,0 N net=w", "e p/p1 pipe 1,0 N net=w"])
        self.assertFalse([n for n in lg.nodes.values() if n.lane])
        self.assertEqual(list(lg.edges()), [])

    def test_F1_a_splitter_lane_stands_for_both_halves(self):
        lg = graph(["e a/s0 splitter 0,1 E net=a"])
        self.assertAlmostEqual(lg.nodes[("a/s0", "L")].cap, 15.0)


if __name__ == "__main__":
    unittest.main()
