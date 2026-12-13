"""An inserter dropping onto a lane that already carries items (SPEC F1, C5): it waits for gaps,
so what it delivers depends on the lane's load upstream of its drop (``fk.facts.rates
.onto_busy_lane``, measured in the oracle; NOTES "An inserter dropping onto a busy lane")."""
import unittest

from fk.facts import rates

from tests._judgekit import belts, design, judge, lay, rows_of, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


LANE = rates.belt_lane_rate("transport-belt")        # 7.5/s

#: four fast inserters (hand 1, 2.5/s each) from chests north of a belt running east, each
#: dropping onto its far (south, right) lane; the belt ends at an edge port. p is downstream of
#: a, b and c, metered at 2.0, 1.6 and 1.2/s (hourglass-uneven's p1-p3), so it drops onto a lane
#: already carrying 4.8/s of irregular traffic.
BUSY = '''
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = Src<item=iron-plate> @(1, -2)
b = Src<item=iron-plate> @(2, -2)
c = Src<item=iron-plate> @(3, -2)
p = Src<item=iron-plate> @(5, PY)
z = EOut @(9, 0)
net n: a.take rate=2.0/s, b.take rate=1.6/s, c.take rate=1.2/s, p.take rate=2.4/s -> z.feed rate=7.2/s
'''
UP = ["~n/ia fast-inserter 1,-1 N net=n", "~n/ib fast-inserter 2,-1 N net=n",
      "~n/ic fast-inserter 3,-1 N net=n"]
#: the same with two upstream hands at nearly their full rate (2.4 of 2.5/s): locked traffic
LOCKED = '''
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = Src<item=iron-plate> @(1, -2)
b = Src<item=iron-plate> @(2, -2)
p = Src<item=iron-plate> @(5, -2)
z = EOut @(9, 0)
net n: a.take rate=2.4/s, b.take rate=2.4/s, p.take rate=2.4/s -> z.feed rate=7.2/s
'''


class Rule(unittest.TestCase):
    def test_F1_an_empty_lane_takes_the_inserters_full_rate(self):
        self.assertEqual(rates.onto_busy_lane(2.5, LANE, 0.0), 2.5)

    def test_F1_C5_a_fast_inserter_onto_a_lane_at_4_8_delivers_what_the_game_measured(self):
        # hourglass-uneven, p0: a fast inserter (hand 1) onto a basic lane carrying 4.8/s from
        # upstream: the game meters 2.2/s
        got = rates.onto_busy_lane(2.5, LANE, 4.8)
        self.assertLess(abs(got - 2.2), 0.05 * 2.2, got)

    def test_F1_the_rate_falls_as_the_lane_fills_and_is_never_above_the_room_or_the_hand(self):
        last = 2.5
        for load in (0.5, 1.5, 3.0, 4.5, 6.0, 7.0):
            got = rates.onto_busy_lane(2.5, LANE, load)
            self.assertLessEqual(got, min(2.5, LANE - load) + 1e-9)
            self.assertLess(got, last + 1e-9)
            last = got
        self.assertEqual(rates.onto_busy_lane(2.5, LANE, LANE), 0.0)

    def test_F1_locked_traffic_takes_the_plain_minimum(self):
        self.assertEqual(rates.onto_busy_lane(2.5, LANE, 5.0, locked=True), 2.5)
        self.assertAlmostEqual(rates.onto_busy_lane(2.5, LANE, 5.83, locked=True), 1.67)
        self.assertLess(rates.onto_busy_lane(2.5, LANE, 5.0), 2.2)

    def test_F1_P2_the_room_a_drop_needs_is_the_rule_solved(self):
        self.assertEqual(rates.lane_room_for(2.5, 5.0, locked=True), 7.5)
        cap = rates.lane_room_for(2.5, 5.0)
        self.assertAlmostEqual(rates.onto_busy_lane(2.5, cap, 5.0), 0.99 * 2.5)


class Judged(unittest.TestCase):
    def test_F1_C5_a_drop_onto_a_busy_lane_reads_short_where_the_game_does(self):
        d = design(BUSY.replace("PY", "-2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["a.take"].got, 2.0, places=6)       # onto an empty lane
        self.assertAlmostEqual(rows["b.take"].got, 1.6, places=6)       # 2.0/s on it: room
        self.assertLess(abs(rows["p.take"].got - 2.2), 0.05 * 2.2, rows["p.take"])
        self.assertFalse(j.verdict.complete, j.lines)

    def test_F1_the_same_drop_onto_the_empty_lane_is_met(self):
        # p from the south side drops onto the far (north, left) lane, which carries nothing
        d = design(BUSY.replace("PY", "2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,1 S net=n"]))
        self.assertAlmostEqual(rows_of(j)["p.take"].got, 2.4, places=6)
        self.assertTrue(j.verdict.complete, j.lines)
        # J5 A1: the net's line states a capacity, not a flow
        self.assertIn("net n: complete, can carry 7.2/s, 7.2/s asked", j.lines)

    def test_F1_C5_behind_hands_of_its_kind_at_full_pace_the_drop_takes_the_room(self):
        # j16 f3: a fast inserter behind two fast ones metered at 2.4/s (96% of their rate)
        # delivered 2.4/s in the game; the smooth minimum would say 2.18
        d = design(LOCKED)
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP[:2]
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        self.assertAlmostEqual(rows_of(j)["p.take"].got, 2.4, places=6)
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_a_hand_of_another_kind_upstream_leaves_the_traffic_unlocked(self):
        d = design(LOCKED.replace("a.take rate=2.4/s", "a.take rate=0.8/s")
                   .replace("p.take rate=2.4/s", "p.take rate=2.4/s").replace("7.2/s", "5.6/s"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n")
                         + ["~n/ia inserter 1,-1 N net=n", UP[1],
                            "~n/ip fast-inserter 5,-1 N net=n"]))
        from fk.facts import rates
        want = rates.onto_busy_lane(2.5, LANE, 0.8 + 2.4)
        self.assertAlmostEqual(rows_of(j)["p.take"].got, min(2.4, want), places=3)


class Wording(unittest.TestCase):
    def test_J5_A1_a_short_row_and_its_finding_say_what_the_route_can_carry(self):
        d = design(BUSY.replace("PY", "-2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        line = next(x for x in j.lines if x.startswith("net n:"))
        self.assertIn("p.take asked 2.4 can carry 2.18", line)
        self.assertNotIn(" got ", line)
        short = [f.text() for f in j.findings if f.code == "short"]
        self.assertTrue(short and all("the route can carry" in t for t in short), short)


if __name__ == "__main__":
    unittest.main()
