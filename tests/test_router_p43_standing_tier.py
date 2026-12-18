"""A kept route asked more than its standing tier carries (P2, S2; router pass 43, card 0023).

The owner: the router never changes a standing piece's tier, its own kept routes included; a
faster tier is the build script's to give (a patch naming its cells). A yellow line placed for
12/s, then asked 25/s with red allowed: it stays yellow and short, and its row says so in place
of "grown". No game.
"""
import unittest

from fk import force
from fk.router import standing as st
from fk.router.options import Effort, Options, Scoped
from tests._judgekit import asks, design, judge, route

LINE = '''
box (0, 0) (12, 6)
port s1: in iron-plate @(0, 1, w) rate=RATE/s
port d: out iron-plate @(12, 4, e) rate=RATE/s
net n: s1 -> d
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def opts(tier):
    return Options(effort=Scoped(Effort(lanes=True, ground=True, width=False, tier=tier)))


class StandingTier(unittest.TestCase):

    def test_P2_a_kept_line_asked_more_stays_its_tier_and_says_it_is_short(self):
        d1 = design(LINE.replace("RATE", "12"), head=False)
        first = route(d1, options=opts(""))
        before = {e.key: (e.name, first.layout.xy(e)) for e in first.layout.route_of("n")}
        d2 = design(LINE.replace("RATE", "25"), head=False)
        t = asks(d2)
        o = opts("fast-transport-belt")
        from fk.router import plan_routes
        p = plan_routes(d2, st.standing_layout(d2, first.layout), t, options=o)
        r = route(d2, p.layout, t, options=o, plan=p)
        after = {e.key: (e.name, r.layout.xy(e)) for e in r.layout.route_of("n")}
        self.assertEqual(after, before)
        self.assertTrue(all(name == "transport-belt" for name, _xy in after.values()))
        rec = r.of("n")
        self.assertNotEqual(rec.state, "grown")
        self.assertIn("short at its standing tier", rec.reason)
        self.assertIn("transport-belt, 15/s a belt", rec.reason)
        self.assertIn("25/s", rec.reason)
        self.assertFalse(judge(d2, r.layout, t, routed=r, options=o).verdict.complete)


if __name__ == "__main__":
    unittest.main()
