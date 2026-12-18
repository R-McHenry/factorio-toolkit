"""Standing tiers (P2, S2, S3; router pass 40; card 0033).

The router never changes the tier of a piece that stood before the route step (the player's
seeds, a kept route's pieces), and the pieces it places new for a net are of exactly the tier the
script names, slower than what stands or not (card 0033, which took back pass 40's tier floor):
the row names both tiers where they differ, the record gives the tier the net stands at, and a
net the named tier leaves short is said plainly by the judge, with the figures.
Before: the final ``retier`` made every toolkit piece of a served net the slowest tier that
carries, so a kept route placed red for a larger ask went back to yellow, and a net whose player's
pieces were express was continued in yellow where yellow carries. No game.
"""
import unittest

from fk.design.edit import seed
from fk.router import standing as st
from fk.router.options import Effort, Options, Scoped
from fk.router.result import KEPT
from tests._judgekit import asks, design, lay, route

LINE = '''
box (0, 0) (10, 3)
port s1: in iron-plate @(0, 0, w) rate=RATE/s
port d: out iron-plate @(10, 0, e) rate=RATE/s
net n: s1 -> d
'''
TIERS = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                     tier="fast-transport-belt")))
YELLOW = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True)))


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def names(layout, net):
    return sorted({e.name for e in layout.route_of(net)})


class Floor(unittest.TestCase):

    def test_P2_S2_a_kept_route_keeps_its_tier_when_its_ask_falls(self):
        d1 = design(LINE.replace("RATE", "20"), head=False)
        first = route(d1, options=TIERS)
        self.assertEqual(names(first.layout, "n"), ["fast-transport-belt"], first.lines)
        d2 = design(LINE.replace("RATE", "5"), head=False)
        from fk.router import plan_routes
        t2 = asks(d2)
        p = plan_routes(d2, st.standing_layout(d2, first.layout), t2, options=YELLOW)
        r = route(d2, p.layout, t2, options=YELLOW, plan=p)
        self.assertEqual(r.of("n").state, KEPT, r.lines)
        self.assertEqual(names(r.layout, "n"), ["fast-transport-belt"])

    def test_P2_S3_new_pieces_are_the_named_tier_below_the_players_pieces(self):
        d = design(LINE.replace("RATE", "5"), head=False)
        d = seed(d, "n", [lay(d.layout, [f"x{x} express-transport-belt {x},0 E"]).entities[f"x{x}"]
                          for x in (0, 1)])
        r = route(d, st.standing_layout(d, None), asks(d), options=TIERS)
        got = names(r.layout, "n")
        # the seeds keep their tier; the new pieces are the tier named (card 0033)
        self.assertEqual(got, ["express-transport-belt", "fast-transport-belt"], r.lines)
        self.assertIn("placed at fast-transport-belt as named; the net stands at "
                      "express-transport-belt", r.of("n").reason, r.lines)
        # the record gives the tier the net stands at, and so does fk.api
        self.assertEqual(r.of("n").tier, "express-transport-belt")
        from fk import api
        self.assertEqual(api.standing_tier(r.layout, "n"), "express-transport-belt")

    def test_P2_J3_a_net_named_slower_than_it_stands_is_short_and_said_so(self):
        from fk.judge.calls import judge
        d = design(LINE.replace("RATE", "25"), head=False)
        d = seed(d, "n", [lay(d.layout, [f"x{x} express-transport-belt {x},0 E"]).entities[f"x{x}"]
                          for x in (0, 1)])
        opts = Options(effort=Scoped(Effort(lanes=True, ground=True)))
        r = route(d, st.standing_layout(d, None), asks(d), options=opts)
        self.assertIn("transport-belt", names(r.layout, "n"), r.lines)
        j = judge(d, r.layout, asks(d), routed=r, options=opts)
        self.assertFalse(j.verdict.complete, j.lines)
        text = " ".join(j.lines)
        self.assertIn("the tier named for it is transport-belt (15/s a belt), slower than the "
                      "express-transport-belt it stands at, and it asks 25/s", text)

    def test_P2_the_named_tier_is_placed_where_nothing_stands(self):
        d = design(LINE.replace("RATE", "5"), head=False)
        r = route(d, options=TIERS)
        self.assertEqual(names(r.layout, "n"), ["fast-transport-belt"])
        r = route(d, options=YELLOW)
        self.assertEqual(names(r.layout, "n"), ["transport-belt"])


if __name__ == "__main__":
    unittest.main()
