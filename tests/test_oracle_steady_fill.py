"""O4, a slow fill of one item (orc19): while machines stand idle for want of an item a driver
supplies, that item's own stock must have stopped moving before a measurement counts. The figures
are smelter-stack's, read window by window from the game (2.1.27, research none). And O2/C5, a
metered fluid driver counts what its meter put in, and its stand-in holds no store. No game."""
import json
import re
import unittest

from fk.design.model import DRIVER
from fk.oracle import oracle as O
from fk.oracle import standin as S
from fk.oracle.oracle import Connection
from tests import _oracle_fakes as F

TICKS = 3600

# smelter-stack, windows 1-40: box1.fill (the round-4 layout, judge pass 16's j16 run, which the
# old test stopped at window 11 on 6.783, 6.867, 6.867), and the coal the layout held and the
# furnaces idle for fuel, a mean of six samples a window (the round-2 layout, orc19's probe; the
# two layouts read the same window by window)
BOX = [1.45, 2.6, 3.517, 4.317, 4.867, 5.5, 6.2, 6.333, 6.783, 6.867, 6.867, 7.117, 7.1, 6.867,
       6.9, 7.15, 7.15, 7.167, 7.233] + [7.2] * 21
COAL = [34, 47, 64, 75, 81, 90, 96, 95, 102, 104, 103, 108, 108, 111, 116, 113, 116, 120, 114,
        118, 118, 112, 119, 117, 115, 120, 118, 116, 121, 118, 117, 120, 119, 121, 126, 123, 126,
        130, 126, 131]
IDLE = [17.5, 13.83, 10.83, 9.33, 6.67, 4.83, 4.0, 2.5, 2.0, 2.17, 1.5, 1.0, 1.83, 2.0, 0.5,
        1.83, 0.83, 1.0, 0, 0, 0, 0, 0, 0.83, 0.67] + [0] * 15
ORE = 350


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def win(box, coal=0.54, ore=7.5):
    return F.measurement(F.row("box1.fill", box), F.row("coal1.take", coal, role=DRIVER),
                         F.row("ore.take", ore, role=DRIVER), ticks=TICKS)


class FillOracle(F.WindowOracle):
    """Scripted windows, a scripted stock item by item, and machines idle for coal."""

    def __init__(self, windows, stocks, idle):
        super().__init__(windows)
        self.stocks, self.idle = list(stocks), list(idle)
        self.samples = 0

    def stock(self):
        return self.stocks[min(self.taken, len(self.stocks)) - 1]

    def starved(self):
        self.samples += 1
        k = min(self.taken, len(self.idle) - 1)        # the window being run
        n = self.idle[k]
        # six samples whose mean is the window's figure
        return {"coal": n} if n else {}


def run(box, coal, idle, starve=True, max_windows=O.MAX_WINDOWS):
    seq = [win(b) for b in box]
    stocks = [{"coal": c, "iron-ore": ORE, "iron-plate": 200 + 17 * k}
              for k, c in enumerate(coal)]
    o = FillOracle(seq, stocks, idle)
    m, n = O._windows(o, F.design(name="smelter-stack"), F.table(), TICKS, 0.02, max_windows,
                      ends={"box1.fill"}, stock=o.stock, flows={"box1.fill", "coal1.take",
                                                               "ore.take"},
                      feeds={"coal1.take": ("coal",), "ore.take": ("iron-ore",)},
                      starved=o.starved if starve else None)
    return m, n, o


class ItemFillingTest(unittest.TestCase):
    def test_O4_coal_growing_while_furnaces_wait_is_still_filling(self):
        stocks = [{"coal": c} for c in COAL[:11]]
        inflow = [{"coal": 0.54}] * 11
        got = O._item_filling(stocks, inflow, {"coal": 1.5}, TICKS)
        self.assertEqual([g[0] for g in got], ["coal"])
        self.assertGreater(got[0][1], O.ITEM_FLOOR)

    def test_O4_starved_machines_with_a_flat_stock_are_steady(self):
        # short by design: machines wait for ever, the item's stock does not move
        stocks = [{"coal": c} for c in (118, 112, 119, 117, 115, 120)]
        self.assertEqual(O._item_filling(stocks, [{"coal": 0.54}] * 6, {"coal": 3.0}, TICKS), ())

    def test_O4_a_growing_item_no_machine_waits_for_is_not_held(self):
        # the plates piling behind box1's cap change no end
        stocks = [{"iron-plate": 200 + 17 * k} for k in range(6)]
        self.assertEqual(O._item_filling(stocks, [{}] * 6, {}, TICKS), ())

    def test_O4_a_large_inflow_scales_the_test(self):
        stocks = [{"iron-ore": 2000 + 20 * k} for k in range(6)]
        self.assertEqual(O._item_filling(stocks, [{"iron-ore": 15.0}] * 6, {"iron-ore": 1.0},
                                         TICKS), ())


class SlowFillWindowsTest(unittest.TestCase):
    def test_O4_smelter_stack_is_measured_after_its_coal_fill(self):
        m, n, o = run(BOX, COAL, IDLE)
        self.assertIs(m.steady, True)
        self.assertGreaterEqual(n, 18)
        self.assertGreater(m.rows[0].got, 7.14)
        self.assertEqual(o.samples, n * O.STARVE_SAMPLES)
        # each window still runs its full ticks, in parts
        self.assertEqual(sum(t for t, w in o.advanced if not w), n * TICKS)

    def test_O4_without_the_idle_machines_the_plateau_was_taken(self):
        m, n, _o = run(BOX, COAL, IDLE, starve=False)
        self.assertIs(m.steady, True)
        self.assertEqual(n, 11)
        self.assertLess(m.rows[0].got, 6.9)

    def test_O4_a_design_short_by_design_is_not_held(self):
        # machines idle in every window, the coal held flat: steady at the first six windows
        m, n, _o = run([5.0] * 30, [118] * 30, [3.0] * 30)
        self.assertIs(m.steady, True)
        self.assertEqual(n, 2 * O.STOCK_SPAN)

    def test_O4_a_fill_that_never_ends_says_so(self):
        m, n, _o = run([6.85] * 40, [34 + 3 * k for k in range(40)], [1.5] * 40, max_windows=30)
        self.assertIs(m.steady, False)
        f = [f for f in m.findings if f.code == "not-steady"][0]
        self.assertIn("waited for coal", f.msg)


class FakeFluidOracle(O.Oracle):
    """One metered fluid end whose segment is drawn down: the design takes ``draw`` a service,
    more than the meter, from a level that starts high."""

    def __init__(self, conn, level, draw):
        self._cat = None
        self.chunk = O.CHUNK
        self.placements = [type("P", (), {"connections": {conn.name: conn}})()]
        self.level, self.draw = level, draw
        self.pads = []

    def _send(self, body):
        m = re.search(r"\{'f', \{[^}]*\}, '[^']*', '(\w+)', ([^,]+), ([^,]+), ", body)
        amount, pad = float(m.group(2)), float(m.group(3))
        self.pads.append(pad)
        have = self.level
        self.level = max(0.0, self.level - self.draw)
        put = amount
        self.level += put
        return json.dumps([{"have": {"sulfuric-acid": have}, "put": put, "took": {}}])


class FluidMeterTest(unittest.TestCase):
    def test_O2_C5_a_metered_fluid_end_counts_its_meter_not_its_tanks_drawdown(self):
        c = Connection("acid_in", "acid_in", DRIVER, "fluid", items=("sulfuric-acid",),
                       unit=S.Unit("pipe", (0, 0)), mode="meter", figure=23.24,
                       item="sulfuric-acid")
        o = FakeFluidOracle(c, level=20000.0, draw=25.44 * 2)
        for k in range(30):
            o._service(120, 600 + 120 * k)
        # 30 services of 2 s at 23.24/s, whatever left the drawn-down segment
        self.assertAlmostEqual(c.acc["sulfuric-acid"], 23.24 * 2 * 30, delta=2.0)
        self.assertTrue(all(p == O.meter_hold(23.24) for p in o.pads))

    def test_O2_the_stand_in_holds_two_chunks_of_its_meter(self):
        self.assertAlmostEqual(O.meter_hold(30.0, 120), 30.0 * 2 * 2 + O.METER_HOLD_UNITS)
        lua = S.LUA_SERVICE
        self.assertIn("cap - tank + op[6] - a", lua)


if __name__ == "__main__":
    unittest.main()
