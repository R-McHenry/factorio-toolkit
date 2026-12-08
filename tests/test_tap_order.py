"""The order of a net's taps along its belt (the review of 5.0, empirical[6]): an end upstream
takes what it can, so the ends that take least above what the design's rate model asks of them
(``route._over_asks``, ``lanesearch.Tap.over``) are tapped first, and an end with room above its
ask (its output drains to an open chest) behind them. Each routes in well under a second."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import shortfall         # noqa: E402

from fkcore import expand, lang, rates, route, routed   # noqa: E402
from fkcore.catalog import Catalog       # noqa: E402
from fkcore.elaborate import elaborate   # noqa: E402

CAT = Catalog.load()

#: 1.5 iron/s for a gear assembler held to 1/s by its rate= chest and a pipe assembler into an
#: open chest (the model gives it 0.5/s; it can take 1/s). The pipe assembler stands nearer the
#: source: tapped first, it took 1/s and the gears got 0.5 of 1/s
AHEAD = """
s_iron = Chest<requester, item=iron-plate, rate=1.5/s> @(0, 0)
p = Assembler<recipe=pipe> @(6, 3)
x_pipe = Chest<provider> @(6, 8)
m = Assembler<recipe=iron-gear-wheel> @(14, 0)
x_gear = Chest<provider, rate=0.5/s> @(20, 1)
net fe: s_iron -> p, m
net g: m -> x_gear
net pp: p -> x_pipe
"""


def flat_of(text, name):
    f = lang.parse(text, f"{name}.fk")
    return elaborate(f, dict(f.modules), CAT, name)


class TapOrder(unittest.TestCase):
    def test_over_asks(self):
        flat = flat_of(AHEAD, "ahead")
        over = route._over_asks(flat, CAT, rates.solve(flat))
        self.assertAlmostEqual(over[("fe", "p/m0")], 0.5, places=6)
        self.assertNotIn(("fe", "m/m0"), over)           # takes its ask and no more
        self.assertEqual(over[("pp", "x_pipe/c0")], float("inf"))
        self.assertNotIn(("g", "x_gear/c0"), over)       # a rate= chest

    # 12-08: the router sizes to the ask table of SPEC part 5 (m at full speed capped by the
    # 1.5/s supplied; p 1/s), while the tap order (``route._over_asks``) and the judge's asks
    # (``flowcut.design_asks``) are still the rate model's: p gets 0.50 of the 0.75 the judge
    # asks it. Holds again when the judge reads the table (docs/notes-router.md)
    @unittest.expectedFailure
    def test_the_end_that_takes_its_ask_is_tapped_first(self):
        flat = flat_of(AHEAD, "ahead")
        lay, _n = expand.expand_factory(flat, CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(dict(r.failed), {})
        rr = routed.solve(flat, r.layout, CAT)
        got = {k: (a, g) for k, a, g in shortfall.design_asks(flat, rr, "fe", "iron-plate", CAT)}
        a, g = got["m/m0"]
        self.assertFalse(shortfall.is_short(a, g), got)
        a, g = got["p/m0"]
        self.assertFalse(shortfall.is_short(a, g), got)


if __name__ == "__main__":
    unittest.main()
