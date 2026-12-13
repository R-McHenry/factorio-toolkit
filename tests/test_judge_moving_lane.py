"""A belt its route cannot fill (SPEC F1, C5): how the shortfall is shared among the consumers
that pick from it. First come first served along the belt: each consumer, in the order the items
reach it, is given what the route still carries to it once the ones before it have theirs (what
follows from the belt alone; the fitted share a hand misses of a moving lane is gone, the owner's
word of 2026-12-13; the game's figures are data in ``tools/measurements/lanes``)."""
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


class Judged(unittest.TestCase):
    def test_C5_F1_first_come_first_served_along_the_belt(self):
        d = design(SHORT)
        j = judge(d, lay(standing(d), PIECES))
        rows = rows_of(j)
        carried = rates.inserter_rate("inserter", 1, 1, onto_belt=True)          # 0.857/s
        self.assertAlmostEqual(rows["c0.fill"].got, carried, places=3)
        self.assertAlmostEqual(rows["c1.fill"].got, 0.0, places=3)
        self.assertFalse(j.verdict.complete)
        self.assertFalse(hasattr(rates, "from_moving_lane"))

    def test_C5_a_belt_that_carries_every_ask_gives_each_consumer_its_figure(self):
        d = design(SHORT.replace("rate=2.3/s", "rate=2.3/s"))
        j = judge(d, lay(standing(d), [r.replace("~n/ip inserter", "~n/ip fast-inserter")
                                       for r in PIECES]))
        rows = rows_of(j)
        self.assertAlmostEqual(rows["c0.fill"].got, 1.15, places=6)
        self.assertAlmostEqual(rows["c1.fill"].got, 1.15, places=6)


if __name__ == "__main__":
    unittest.main()
