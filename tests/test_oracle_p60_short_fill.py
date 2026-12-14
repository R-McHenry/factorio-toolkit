"""O4, a slow fill behind a short end (pass 60): while a consumer end gets less than its ask and
the items of it the layout holds grow by a good part of what it lacks, the layout is still
filling and the measurement does not count. The figures are hourglass-32to32's (routed at round 3),
read window by window from the game (2.1.27, research none): 64.0/s went in and 63.5/s came out
for twenty windows whose ends agreed (c23.fill 1.62, c11.fill 1.87, the judge 2.0 at both), the
plates held growing by the 0.5/s they lacked; the side-loaded branch above c23 then backed up and
every end read 2.000 from window 34 on. No game."""
import unittest

from fk.design.model import DRIVER
from fk.oracle import oracle as O
from tests import _oracle_fakes as F

TICKS = 3600

#: the plates the layout held at the end of each window, and what its consumer ends lacked
#: (items/s, c23.fill and c11.fill together; window 1 is the first fill)
STOCK = [3226, 3258, 3285, 3317, 3345, 3377, 3400, 3432, 3460, 3492, 3520, 3552, 3580, 3612,
         3640, 3672, 3700, 3715, 3736, 3760, 3780, 3804, 3824, 3848, 3867, 3882, 3894, 3908,
         3917, 3927, 3932, 3937, 3940, 3941, 3941, 3942]
LACK = [23.9] + [0.5] * 16 + [0.367, 0.383, 0.4, 0.383, 0.4, 0.383, 0.4, 0.3, 0.25, 0.2, 0.233,
                              0.15, 0.183, 0.083, 0.083, 0.05, 0, 0, 0]


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def win(lack):
    """One window: c23.fill short by ``lack``, the other 31 ends as one at their 62.0/s, the 32
    drivers as one at 64.0/s (the scale of the whole stock's test)."""
    return F.measurement(F.row("c23.fill", 2.0 - lack, asked=2.0),
                         F.row("c0.fill", 62.0, asked=62.0),
                         F.row("p0.take", 64.0, role=DRIVER, asked=64.0), ticks=TICKS)


class StockOracle(F.WindowOracle):
    def __init__(self, windows, stocks):
        super().__init__(windows)
        self.stocks = list(stocks)

    def stock(self):
        return self.stocks[min(self.taken, len(self.stocks)) - 1]


def run(lacks, stocks, takes=True, max_windows=O.MAX_WINDOWS):
    o = StockOracle([win(x) for x in lacks], [{"iron-plate": s} for s in stocks])
    return O._windows(o, F.design(name="hourglass-32to32"), F.table(), TICKS, 0.02, max_windows,
                      ends={"c23.fill", "c0.fill"}, stock=o.stock,
                      flows={"c23.fill", "c0.fill", "p0.take"},
                      takes={"c23.fill": ("iron-plate",), "c0.fill": ("iron-plate",)}
                      if takes else None)


class LacksTest(unittest.TestCase):
    def test_O4_an_end_short_past_the_noise_lacks_its_item(self):
        got = O._lacks(win(0.5), {"c23.fill": ("iron-plate",)}, 0.02, TICKS)
        self.assertAlmostEqual(got["iron-plate"], 0.5)

    def test_O4_an_end_within_the_noise_lacks_nothing(self):
        # 2% of 2.0/s is 0.04/s: c23 at 1.97 is the measurement's own noise
        self.assertEqual(O._lacks(win(0.03), {"c23.fill": ("iron-plate",)}, 0.02, TICKS), {})


class ShortFillingTest(unittest.TestCase):
    def test_O4_plates_growing_by_what_c23_lacks_are_still_filling(self):
        stocks = [{"iron-plate": s} for s in STOCK[:10]]
        lacks = [{"iron-plate": x} for x in LACK[:10]]
        got = O._short_filling(stocks, lacks, TICKS)
        self.assertEqual([g[0] for g in got], ["iron-plate"])
        self.assertGreater(got[0][1], O.FILL_SHARE * got[0][2])

    def test_O4_a_short_end_with_a_flat_stock_is_not_held(self):
        # short by design: the end lacks for ever, the plates held do not move
        stocks = [{"iron-plate": s} for s in (3941, 3938, 3942, 3940, 3939, 3941)]
        lacks = [{"iron-plate": 0.5}] * 6
        self.assertEqual(O._short_filling(stocks, lacks, TICKS), ())

    def test_O4_a_growing_stock_with_no_short_end_is_not_held(self):
        stocks = [{"iron-plate": 3000 + 30 * k} for k in range(6)]
        self.assertEqual(O._short_filling(stocks, [{}] * 6, TICKS), ())


class ShortFillWindowsTest(unittest.TestCase):
    def test_O4_hourglass_32to32_is_measured_after_its_branch_backs_up(self):
        m, n = run(LACK, STOCK)
        self.assertIs(m.steady, True)
        self.assertGreaterEqual(n, 33)
        c23 = next(r for r in m.rows if r.port == "c23.fill")
        self.assertGreater(c23.got, 1.95)

    def test_O4_without_the_ends_items_the_transient_was_taken(self):
        # the whole stock's test alone: 30 plates a window against 7680 flowing passes
        m, n = run(LACK, STOCK, takes=False)
        self.assertIs(m.steady, True)
        self.assertEqual(n, 2 * O.STOCK_SPAN)
        c23 = next(r for r in m.rows if r.port == "c23.fill")
        self.assertLess(c23.got, 1.6)

    def test_O4_a_fill_behind_a_short_end_that_never_ends_says_so(self):
        m, n = run([0.5] * 40, [3000 + 30 * k for k in range(40)], max_windows=30)
        self.assertIs(m.steady, False)
        f = [f for f in m.findings if f.code == "not-steady"][0]
        self.assertIn("lacked still piled up", f.msg)


if __name__ == "__main__":
    unittest.main()
