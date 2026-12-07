"""Two nets that block each other end, and one of them is laid.

2.1.33: pmbay's green2|redc and cu5 each failed when the other went first, and the unit swung
between the two orders for every pass it had. 3.0 gave the failed net a group try that never
laid one order twice.

5.0 (the finish, W10 and W12): there are no passes over a unit and no group try. The unit's
nets negotiate (``unitroute.negotiate``): a round takes each net once, the rounds are counted
(``NEG_ROUNDS``, no clock), and the nets that still clash are settled on hard ground, where
the first laid stands and the other fails with its search's reason. So what this file holds is
that: two nets with one way each, the same one, cost a bounded number of searches whatever the
order, and exactly one of the two is laid.
"""
import itertools
import unittest

from fkcore import unitroute
from tests.test_unitroute import CAT, Made, rows_of


class CycleTest(unittest.TestCase):
    def negotiated(self, order):
        # a and b have one row, the same; c has its own and is in nobody's way
        search = Made({"a": [0], "b": [0], "c": [5]})
        seen = []

        def progress(rnd, k, todo, net, which):
            seen.append((which, rnd, net))

        st = unitroute.negotiate(unitroute.UnitState(CAT), list(order), search, lambda n: (),
                                 progress=progress)
        return st, search, seen

    def test_two_nets_that_block_each_other_end_with_one_of_them_laid(self):
        for order in itertools.permutations("abc"):
            with self.subTest(order=order):
                st, search, seen = self.negotiated(order)
                first = next(n for n in order if n in "ab")
                other = "b" if first == "a" else "a"
                # the earlier of the two keeps the row, the other fails with the reason
                self.assertEqual(rows_of(st), {first: 0, "c": 5})
                self.assertEqual(st.failed, {other: "no row left"})
                self.assertEqual(unitroute.clashes(st, lambda n: ())[0], set())
                # the rounds are counted, and a round takes a net once
                self.assertLessEqual(st.rounds, unitroute.NEG_ROUNDS)
                turns = [(rnd, net) for which, rnd, net in seen if which == "negotiate"]
                self.assertEqual(len(turns), len(set(turns)), seen)
                # the net out of their way is searched once in the rounds
                self.assertEqual([t for t in turns if t[1] == "c"], [(0, "c")])

    def test_the_searches_do_not_grow_with_the_order(self):
        counts = {order: len(self.negotiated(order)[1].calls)
                  for order in itertools.permutations("abc")}
        # a turn is two searches at most (over the soft ground, and on the others' routes)
        cap = 2 * 2 * unitroute.NEG_ROUNDS + 3 * 6
        self.assertLessEqual(max(counts.values()), cap, counts)


if __name__ == "__main__":
    unittest.main()
