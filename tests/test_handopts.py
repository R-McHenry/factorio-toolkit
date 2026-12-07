"""fkcore.handopts: the inserter options of a machine end (5.0 step 2.3), arithmetic only."""
import math
import unittest

from fkcore import handopts as ho
from fkcore.catalog import Catalog

CAT = Catalog.load()
ALL = ["inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter"]
PRICES = {"inserter": 2.0, "fast-inserter": 2.0, "bulk-inserter": 2.0, "long-handed-inserter": 2.5}
ASM = ho.room_of(3, 3)          # 12 near tiles, 12 far tiles


def rates(names, hand=1, bulk=1):
    return ho.rates_of(CAT, names, hand, bulk)


def sets(opts):
    return [o.as_dict() for o in opts]


class ArithmeticTest(unittest.TestCase):
    def test_minimal_sets_only(self):
        for names in (ALL, ["inserter", "long-handed-inserter"], ["inserter"]):
            for hand in (1, 2):
                r = rates(names, hand, hand)
                for flow in (0.5, 2.0, 7.5, 10.0, 15.0):
                    for o in ho.options(flow, r, PRICES, ASM, most=10 ** 6):
                        self.assertGreaterEqual(o.rate + 1e-9, flow)
                        for t, _n in o.hands:      # one hand fewer no longer carries it
                            self.assertLess(o.rate - r[t], flow - 1e-9)
                        self.assertLessEqual(o.near(), ASM[1])
                        self.assertLessEqual(o.far(), ASM[2])

    def test_unknown_flow_is_one_hand(self):
        r = rates(["inserter", "fast-inserter"])
        # a fast hand moves more than a plain one for the same price: one fast hand
        self.assertEqual(sets(ho.options(None, r, PRICES)), [{"fast-inserter": 1}])
        both = rates(["inserter", "long-handed-inserter"])
        self.assertEqual(sorted(map(str, sets(ho.options(None, both, PRICES)))),
                         sorted(map(str, [{"inserter": 1}, {"long-handed-inserter": 1}])))

    def test_cheapest_first(self):
        opts = ho.options(10.0, rates(ALL), PRICES, ASM)
        self.assertEqual([o.price for o in opts], sorted(o.price for o in opts))
        self.assertEqual(opts[0].as_dict(), {"fast-inserter": 4})       # 4 x 2.5/s at hand 1


class AssemblerExtremesTest(unittest.TestCase):
    """Rory 12-06: a 3x3 assembler takes 12 plain inserters in a ring at one extreme, near and
    long-handed rows on each side at the other; which, the inserters the force has decide."""

    def test_twelve_near_hands_in_a_ring(self):
        # hand 1, plain inserters only: 10/s takes 12 at 0.857/s, the whole near ring
        opts = ho.options(10.0, rates(["inserter"]), PRICES, ASM)
        self.assertEqual(sets(opts), [{"inserter": 12}])

    def test_near_and_far_rows(self):
        # hand 1, plain and long-handed: 20/s is more than the near ring (10.3/s) or the far ring
        # (14.4/s) carries alone, so every option stands hands in both
        opts = ho.options(20.0, rates(["inserter", "long-handed-inserter"]), PRICES, ASM)
        self.assertTrue(opts)
        for o in opts:
            self.assertGreater(o.near(), 0)
            self.assertGreater(o.far(), 0)

    def test_nothing_meets_the_flow(self):
        # both rings full of the slow hands carry 24.7/s: 30/s has no option (lay the best
        # partial set and report it)
        self.assertEqual(ho.options(30.0, rates(["inserter", "long-handed-inserter"]), PRICES,
                                    ASM), [])

    def test_fast_hands_make_it_four(self):
        opts = ho.options(10.0, rates(["inserter", "long-handed-inserter", "fast-inserter"]),
                          PRICES, ASM)
        self.assertEqual(opts[0].as_dict(), {"fast-inserter": 4})

    def test_more_hand_halves_the_ring(self):
        # hand 2 (the capacity research): a plain inserter moves 1.71/s, so 6 carry 10/s
        opts = ho.options(10.0, rates(["inserter"], 2, 2), PRICES, ASM)
        self.assertEqual(sets(opts), [{"inserter": 6}])

    def test_one_bulk_hand(self):
        # hand 3, bulk hand 4: one bulk inserter moves 10/s
        opts = ho.options(10.0, rates(ALL, 3, 4), PRICES, ASM)
        self.assertIn({"bulk-inserter": 1}, sets(opts))
        self.assertEqual(opts[0].count, 1)


class SettingsTest(unittest.TestCase):
    def test_far_row_off(self):
        s = ho.Settings(far=ho.Choice("off"))
        opts = ho.options(8.0, rates(["inserter", "long-handed-inserter"]), PRICES, ASM, s)
        self.assertTrue(opts)
        self.assertTrue(all(o.far() == 0 for o in opts))

    def test_a_fixed_type(self):
        s = ho.Settings(types={"inserter": ho.Choice("fixed")})
        opts = ho.options(4.0, rates(ALL), PRICES, ASM, s)
        self.assertEqual(sets(opts), [{"inserter": 5}])

    def test_a_tie_keeps_the_lower_rung(self):
        # hand 1: a bulk inserter moves what a fast one does, so the options name fast only
        opts = ho.options(10.0, rates(ALL), PRICES, ASM)
        self.assertFalse(any("bulk-inserter" in o.as_dict() for o in opts))

    def test_a_type_off(self):
        s = ho.Settings(types={"fast-inserter": ho.Choice("off")})
        opts = ho.options(4.0, rates(["inserter", "fast-inserter"]), PRICES, ASM, s)
        self.assertEqual(sets(opts), [{"inserter": 5}])

    def test_a_fixed_count(self):
        s = ho.Settings(count=ho.Choice(2))
        opts = ho.options(4.0, rates(["inserter", "fast-inserter"]), PRICES, ASM, s)
        self.assertEqual(sets(opts), [{"fast-inserter": 2}])

    def test_weight_reprices(self):
        r = rates(["inserter", "long-handed-inserter"])
        plain = ho.options(2.0, r, PRICES, ASM)[0]
        s = ho.Settings(far=ho.Choice(weight=10.0))
        dear = ho.options(2.0, r, PRICES, ASM, s)[0]
        self.assertEqual(dear.far(), 0)
        self.assertNotEqual(plain.as_dict(), dear.as_dict())

    def test_defaults_accept_nothing(self):
        s = ho.Settings()
        self.assertFalse(s.far.accept or s.count.accept or s.type_choice("inserter").accept)
        self.assertEqual(s.far.mode, "auto")


class RoomTest(unittest.TestCase):
    def test_rings(self):
        self.assertEqual(ho.room_of(3, 3), {1: 12, 2: 12})
        self.assertEqual(ho.room_of(1, 1), {1: 4, 2: 4})

    def test_infinite_flow_is_one_hand(self):
        self.assertEqual(len(ho.options(math.inf, rates(["inserter"]), PRICES)), 1)


if __name__ == "__main__":
    unittest.main()
