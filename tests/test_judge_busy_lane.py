"""An inserter dropping onto a lane that already carries items (SPEC F1, C5): the items coming
along the lane go first, so it delivers at most the lesser of its rate and the room left past its
drop (``fk.facts.rates.onto_busy_lane``, a bound from the belt alone; the owner, 2026-12-13: no
statistical estimate in the judge). The game's measured figures (often below the bound) are data
in ``tools/measurements/lanes``; these tests hold the bound."""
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

    def test_F1_a_drop_takes_the_lesser_of_its_rate_and_the_room(self):
        self.assertAlmostEqual(rates.onto_busy_lane(2.5, LANE, 4.8), 2.5)
        self.assertAlmostEqual(rates.onto_busy_lane(2.5, LANE, 5.83), 7.5 - 5.83)
        self.assertEqual(rates.onto_busy_lane(2.5, LANE, LANE), 0.0)
        for load in (0.5, 1.5, 3.0, 4.5, 6.0, 7.0):
            self.assertAlmostEqual(rates.onto_busy_lane(2.5, LANE, load), min(2.5, LANE - load))

    def test_F1_P2_the_room_a_drop_needs_is_the_load_and_its_rate(self):
        self.assertEqual(rates.lane_room_for(2.5, 5.0), 7.5)
        self.assertEqual(rates.lane_room_for(2.5, 0.0), 2.5)

    def test_F1_no_fitted_figure_is_left(self):
        for name in ("BUSY_LANE_P", "LOCK_SHARE", "MOVING_LANE_C", "from_moving_lane"):
            self.assertFalse(hasattr(rates, name), name)


class Judged(unittest.TestCase):
    def test_F1_a_drop_onto_a_busy_lane_with_room_is_met_by_the_bound(self):
        # hourglass-uneven's p0: 4.8/s upstream on a 7.5/s lane leaves 2.7/s, more than 2.4 (the
        # game meters 2.2/s there: the bound is not a prediction of the flow, A1)
        d = design(BUSY.replace("PY", "-2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["a.take"].got, 2.0, places=6)
        self.assertAlmostEqual(rows["p.take"].got, 2.4, places=6)
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_a_drop_with_too_little_room_carries_the_room(self):
        # three upstream hands at 2.0, 1.6 and 1.2/s plus p at 2.4: p's room is 7.5 - 4.8 = 2.7;
        # asked 3.0 of a hand that moves 2.5/s it carries 2.5 (the hand), asked of a lane loaded
        # to 6.0 it carries 1.5 (the room)
        d = design(BUSY.replace("PY", "-2").replace("a.take rate=2.0/s", "a.take rate=2.4/s")
                   .replace("b.take rate=1.6/s", "b.take rate=2.4/s")
                   .replace("c.take rate=1.2/s", "c.take rate=1.2/s").replace("7.2/s", "8.4/s"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["p.take"].got, 7.5 - 6.0, places=3)
        self.assertFalse(j.verdict.complete, j.lines)
        # A4 (judge pass 24): p's together figure is the room left past its drop, but a driver's
        # own test is alone; the shortfall is the net's, at the lane: the end can carry 7.5
        self.assertTrue(rows["p.take"].met)
        line = next(x for x in j.lines if x.startswith("net n:"))
        self.assertIn("z.feed asked 8.4 can carry 7.5", line)
        self.assertNotIn(" got ", line)
        short = [f.text() for f in j.findings if f.code == "short"]
        self.assertTrue(short and all("the route can carry" in t for t in short), short)

    def test_F1_the_same_drop_onto_the_empty_lane_is_met(self):
        # p from the south side drops onto the far (north, left) lane, which carries nothing
        d = design(BUSY.replace("PY", "2"))
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP
                         + ["~n/ip fast-inserter 5,1 S net=n"]))
        self.assertAlmostEqual(rows_of(j)["p.take"].got, 2.4, places=6)
        self.assertTrue(j.verdict.complete, j.lines)
        # J5 A1: the net's line states a capacity, not a flow
        self.assertIn("net n: complete, can carry 7.2/s, 7.2/s asked", j.lines)

    def test_F1_behind_hands_of_its_kind_the_drop_takes_the_room(self):
        d = design(LOCKED)
        j = judge(d, lay(standing(d), belts("~n/b", 0, 0, 9, net="n") + UP[:2]
                         + ["~n/ip fast-inserter 5,-1 N net=n"]))
        self.assertAlmostEqual(rows_of(j)["p.take"].got, 2.4, places=6)
        self.assertTrue(j.verdict.complete, j.lines)


if __name__ == "__main__":
    unittest.main()
