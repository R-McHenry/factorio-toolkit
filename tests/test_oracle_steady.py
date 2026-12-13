"""O4 steadiness (oracle pass 15): a measurement counts only once the design's ends agree over
three windows and the items the layout holds have stopped growing or falling; one that never
settles within its bound says so, and the corpus gives no score on it (C2). Scripted windows, no
game."""
import dataclasses
import unittest

from fk.corpus import score as A
from fk.design.model import DRIVER
from fk.oracle import oracle as O
from tests import _oracle_fakes as F

TICKS = 3600


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def win(end, inner=None, driver=13.0):
    """One window: the design's end ``e`` at ``end``, an interior consumer ``i`` at ``inner``, a
    driver ``s`` at ``driver``."""
    rows = [F.row("e", end), F.row("s", driver, role=DRIVER)]
    if inner is not None:
        rows.append(F.row("i", inner))
    return F.measurement(*rows, ticks=TICKS)


class StockOracle(F.WindowOracle):
    """Scripted windows and a scripted stock, read after each window."""

    def __init__(self, windows, stocks):
        super().__init__(windows)
        self.stocks = list(stocks)

    def stock(self):
        return self.stocks[min(self.taken, len(self.stocks)) - 1]


def run(windows, stocks=None, max_windows=O.MAX_WINDOWS, ends=frozenset({"e"})):
    o = StockOracle(windows, stocks or [])
    m, n = O._windows(o, F.design(name="demo"), F.table(), TICKS, 0.02, max_windows, ends=ends,
                      stock=o.stock if stocks else None, flows={"s"})
    return m, n


class StockSteadyTest(unittest.TestCase):
    def test_O4_a_stock_growing_by_15_percent_of_the_inflow_is_still_filling(self):
        # chain-rfchain at research all: 13/s in, 120 items more held each window
        inflow = [13.0] * 6
        self.assertFalse(O._stock_steady([2700 + 120 * k for k in range(6)], inflow, TICKS))

    def test_O4_a_stock_moving_two_percent_is_steady(self):
        self.assertTrue(O._stock_steady([4216, 4156, 4154, 4123, 4143, 4149], [13.0] * 6, TICKS))

    def test_O4_a_draining_stock_is_not_steady(self):
        self.assertFalse(O._stock_steady([5000 - 150 * k for k in range(6)], [13.0] * 6, TICKS))

    def test_O4_a_small_factory_steps_by_whole_hands(self):
        self.assertTrue(O._stock_steady([10, 30, 12, 35, 11, 31], [0.1] * 6, TICKS))

    def test_O4_too_few_windows_are_never_steady(self):
        self.assertFalse(O._stock_steady([1, 1, 1, 1, 1], [1.0] * 5, TICKS))


class WindowsTest(unittest.TestCase):
    def test_O4_a_plateau_while_the_stock_grows_is_not_taken_for_steady(self):
        # the ends sit at 0.6 for windows whose figures agree while a far branch fills, then
        # rise to 0.85 once the stock stops growing (chain-rfchain, oracle pass 15)
        seq = [win(0.6)] * 16 + [win(0.85)] * 10
        stocks = [2700 + 120 * k for k in range(16)] + [4200, 4180, 4210, 4190, 4200, 4195,
                                                        4205, 4190, 4200, 4210]
        m, n = run(seq, stocks)
        self.assertIs(m.steady, True)
        self.assertAlmostEqual(m.rows[0].got, 0.85)
        self.assertGreater(n, 16)
        # without the stock the plateau is taken
        m2, n2 = run(seq)
        self.assertAlmostEqual(m2.rows[0].got, 0.6)
        self.assertEqual(n2, 3)

    def test_O4_an_interior_consumer_that_never_settles_does_not_hold_the_ends_back(self):
        seq = [win(0.85, inner=(5.0 if k % 2 else 9.0)) for k in range(10)]
        m, n = run(seq)
        self.assertIs(m.steady, True)
        self.assertEqual(n, 3)
        # every consumer read (no ends named): never steady
        m2, _n2 = run(seq, max_windows=10, ends=None)
        self.assertIs(m2.steady, False)

    def test_O4_the_bound_ends_not_steady_with_an_error(self):
        seq = [win(0.5 * 1.05 ** k) for k in range(200)]
        m, n = run(seq, max_windows=40)
        self.assertEqual(n, 40)
        self.assertIs(m.steady, False)
        f = [f for f in m.findings if f.code == "not-steady"]
        self.assertEqual(len(f), 1)
        self.assertFalse(f[0].warning)
        self.assertIn("40 windows", f[0].msg)

    def test_O4_the_default_bound_is_two_hours_of_game_time(self):
        self.assertEqual(O.MAX_WINDOWS * TICKS, 2 * 3600 * 60)


class AdmitTest(unittest.TestCase):
    def test_C2_O4_a_not_steady_measurement_is_refused(self):
        rows = [F.row("c0", 1.0)]
        d = F.design(["c0"])
        m = dataclasses.replace(F.measurement(*rows), steady=False)
        a = A.score(F.entry(own={"c0": 1.0}), d, F.layout_of(d), F.table(F.ask("c0")),
                    own={"c0": 1.0}, measurement=m, judged=F.judged(("n", True)))
        self.assertTrue(a.refused)
        self.assertIsNone(a.least)
        self.assertIn("not-steady", [f.code for f in a.findings])

    def test_C2_O4_a_steady_one_is(self):
        rows = [F.row("c0", 1.0)]
        d = F.design(["c0"])
        m = dataclasses.replace(F.measurement(*rows), steady=True)
        a = A.score(F.entry(own={"c0": 1.0}), d, F.layout_of(d), F.table(F.ask("c0")),
                    own={"c0": 1.0}, measurement=m, judged=F.judged(("n", True)))
        self.assertFalse(a.refused, a.lines)
        self.assertAlmostEqual(a.least, 1.0)


if __name__ == "__main__":
    unittest.main()
