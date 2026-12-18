"""A net the player's pieces carry, routed without a plan (pass 65; S2): ``route`` given no
``plan`` reads a net only the player's pieces stand for as it stands, by the same test
``plan_routes`` makes, and places nothing for it where they carry it; a net whose toolkit route
stands is placed fresh as before (reuse of the toolkit's routes is the plan's alone). No game."""
import unittest

from fk.router import standing as st
from fk.router.calls import _judge_for
from fk.router.options import Options
from fk.router.result import KEPT, ROUTED
from tests._judgekit import asks, cat, design, judge, route
from tests.test_router_p39_already_routed import LINE, LINE_ENT

#: one net, nothing of the player's between its ports
OPEN = '''
box (0, 0) (8, 0)
port s: in iron-plate @(0, 0, w) rate=5/s
port d: out iron-plate @(8, 0, e) rate=5/s
net n: s -> d
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class Unplanned(unittest.TestCase):

    def test_S2_a_net_a_literal_belt_carries_is_carried_without_a_plan(self):
        d = design(LINE.replace("REACH", ""), files={"line.ent": LINE_ENT}, head=False)
        t = asks(d)
        r = route(d, d.layout, t)
        (rec,) = r.routes
        self.assertEqual(rec.state, ROUTED, rec)
        self.assertIn("carried as it stands, nothing placed", rec.reason)
        self.assertEqual([k for k in r.layout.entities if k.startswith("~")], [])
        self.assertTrue(judge(d, r.layout, t, routed=r).verdict.complete)

    def test_S2_a_net_whose_toolkit_route_stands_is_placed_fresh_without_a_plan(self):
        d = design(OPEN, head=False)
        t = asks(d)
        first = route(d, d.layout, t)
        self.assertEqual(first.of("n").state, ROUTED, first.lines)
        placed = [e for e in first.layout.route_of("n") if e.owned_by != "player"]
        self.assertTrue(placed)
        p = st.direct_plan(d, first.layout, t, Options(), (), cat(), unit="",
                           judge_for=lambda lay: _judge_for(d, lay, t, cat(), True))
        self.assertEqual(p.word("n"), st.FRESH)
        self.assertFalse(p.layout.route_of("n"))
        again = route(d, first.layout, t)
        self.assertEqual(again.of("n").state, ROUTED, again.lines)
        self.assertNotEqual(again.of("n").state, KEPT)
        self.assertNotIn("carried", again.of("n").reason)


if __name__ == "__main__":
    unittest.main()
