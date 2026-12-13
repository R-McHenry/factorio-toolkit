"""A belt its route cannot fill (SPEC F1, C5): how the shortfall is shared among the consumers
that pick from it. A hand whose lane carries items on to another consumer takes what comes by
while it is ready (``fk.facts.rates.from_moving_lane``, measured in the oracle; NOTES "judge
pass 16"); the last consumer, where the items stop, takes what reaches it."""
import unittest

from fk.facts import rates

from tests._judgekit import belts, design, judge, lay, rows_of, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


#: one basic inserter (0.857/s) puts plates on a belt running east that ends at x=7; two chests
#: asked 1.15/s each take from it by long-handed inserters, c0 at x=3, c1 at x=6 (the last)
SHORT = '''
p = Src<item=iron-plate> @(0, -2)
c0 = Dst<item=iron-plate> @(3, 4)
c1 = Dst<item=iron-plate> @(6, 4)
net n: p.take rate=2.3/s -> c0.fill rate=1.15/s, c1.fill rate=1.15/s
'''
PIECES = (belts("~n/b", 0, 0, 8, net="n")
          + ["~n/ip inserter 0,-1 N net=n",
             "~n/i0 long-handed-inserter 3,2 N net=n",
             "~n/i1 long-handed-inserter 6,2 N net=n"])


class Rule(unittest.TestCase):
    def test_F1_C5_a_long_hand_with_2_1_per_second_passing_takes_about_1_0(self):
        # hourglass-uneven's c6: 2.1/s passed it, the game metered 1.0/s
        got = rates.from_moving_lane(rates.inserter_rate("long-handed-inserter", 1, 1,
                                                         from_belt=True), 2.1)
        self.assertLess(abs(got - 1.0), 0.05 * 1.0, got)

    def test_F1_it_rises_toward_the_hands_rate_as_more_passes(self):
        last = 0.0
        for lam in (0.5, 1.0, 2.0, 4.0, 9.0):
            got = rates.from_moving_lane(1.3, lam)
            self.assertGreater(got, last)
            self.assertLessEqual(got, min(1.3, lam))
            last = got
        self.assertEqual(rates.from_moving_lane(1.3, 0.0), 0.0)


class Judged(unittest.TestCase):
    def test_C5_F1_the_nearer_consumer_takes_what_comes_by_and_the_last_the_rest(self):
        d = design(SHORT)
        j = judge(d, lay(standing(d), PIECES))
        rows = rows_of(j)
        carried = rates.inserter_rate("inserter", 1, 1, onto_belt=True)          # 0.857/s
        hand = rates.inserter_rate("long-handed-inserter", 1, 1, from_belt=True)
        self.assertAlmostEqual(rows["c0.fill"].got, rates.from_moving_lane(hand, carried),
                               places=3)
        # first come first served would give c0 all 0.857/s and c1 nothing
        self.assertLess(rows["c0.fill"].got, carried - 0.03)
        self.assertAlmostEqual(rows["c0.fill"].got + rows["c1.fill"].got, carried, places=3)
        self.assertFalse(j.verdict.complete)

    def test_C5_a_belt_that_carries_every_ask_gives_each_consumer_its_figure(self):
        d = design(SHORT.replace("rate=2.3/s", "rate=2.3/s"))
        j = judge(d, lay(standing(d), [r.replace("~n/ip inserter", "~n/ip fast-inserter")
                                       for r in PIECES]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["c0.fill"].got, 1.15, places=6)
        self.assertAlmostEqual(rows["c1.fill"].got, 1.15, places=6)


if __name__ == "__main__":
    unittest.main()
