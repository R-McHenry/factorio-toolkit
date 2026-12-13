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

#: three fast inserters (hand 1, 2.5/s each) from chests north of a belt running east, each
#: dropping onto its far (south, right) lane; the belt ends at an edge port. p is downstream of
#: a and b, so it drops onto a lane already carrying their 4.8/s.
BUSY = '''
module EOut box (0, 0) (0, 0) {
  port feed: in iron-plate @(0, 0, w)
}
a = Src<item=iron-plate> @(1, -2)
b = Src<item=iron-plate> @(2, -2)
p = Src<item=iron-plate> @(5, PY)
z = EOut @(9, 0)
net n: a.take rate=2.4/s, b.take rate=2.4/s, p.take rate=2.4/s -> z.feed rate=7.2/s
'''
UP = ["~n/ia fast-inserter 1,-1 N net=n", "~n/ib fast-inserter 2,-1 N net=n"]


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


class Judged(unittest.TestCase):
    def test_F1_C5_a_drop_onto_a_busy_lane_reads_short_where_the_game_does(self):
        d = design(BUSY.replace("PY", "-2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["a.take"].got, 2.4, places=6)       # onto an empty lane
        self.assertAlmostEqual(rows["b.take"].got, 2.4, places=6)       # 2.4/s on it: room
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
