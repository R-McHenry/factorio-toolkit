"""A wide net's belts are dealt out at the lane of the tier the script names (P2, N2).

The router reckons a wide net's width at the named tier (pass 44, card 0026; before, the fastest
allowed), and the carried router dealt
the drivers out to the belts at the lowest tier's lane, so it stopped on "width 4 ... more than
its two lanes (15.0/s)" in a round where faster belts are allowed (corpus pass,
hourglass-24to24, -32to16, -32to32).
"""
import unittest

from fk.router import Effort, Options
from fk.router.options import Scoped
from fk.router.result import FAILED
from tests._judgekit import asks, design, route, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


N = 16


def source():
    rows = [f"p{k} = Src<item=iron-plate> @(8, {8 + 2 * k})" for k in range(N)]
    rows += [f"c{k} = Dst<item=iron-plate> @(28, {8 + 2 * k})" for k in range(N)]
    drv = ", ".join(f"p{k}.take rate=2/s" for k in range(N))
    con = ", ".join(f"c{k}.fill rate=2/s" for k in range(N))
    return "\n".join(rows) + f"\nnet plates: {drv} -> {con}\n"


class WidthAtTheTier(unittest.TestCase):

    def test_P2_N2_a_wide_net_is_dealt_out_at_the_fastest_allowed_tier(self):
        # 32/s: more than one fast belt (30/s), so two belts of 16/s, each more than a yellow belt
        d = design(source())
        t = asks(d)
        opts = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                            tier="fast-transport-belt")))
        r = route(d, standing(d), t, options=opts)
        rec = {x.net: x for x in r.routes}["plates"]
        self.assertNotIn("more than its two lanes", rec.reason or "")
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        belts = [e for e in r.layout.route_of("plates") if "belt" in e.name]
        self.assertTrue(belts)
        self.assertTrue(all(e.name.startswith("fast-") for e in belts if "transport" in e.name),
                        sorted({e.name for e in belts}))


if __name__ == "__main__":
    unittest.main()
