"""The tier floor (P2, S2, S3; router pass 40; the story's gap 6, "P2 no tier floor").

The router never changes the tier of a piece that stood before the route step (the player's
seeds, a kept route's pieces), and the pieces it lays new for a net are never below the tier its
standing pieces already are, whatever tier the script names (pass 44, card 0026: the script names
one tier; where it is below the standing tier, the new pieces are the standing tier).
Before: the final ``retier`` made every toolkit piece of a served net the slowest tier that
carries, so a kept route laid red for a larger ask went back to yellow, and a net whose player's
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
        r = route(d2, st.standing_layout(d2, first.layout), asks(d2), options=YELLOW)
        self.assertEqual(r.of("n").state, KEPT, r.lines)
        self.assertEqual(names(r.layout, "n"), ["fast-transport-belt"])

    def test_P2_S3_new_pieces_are_never_below_the_players_pieces_of_the_net(self):
        d = design(LINE.replace("RATE", "5"), head=False)
        d = seed(d, "n", [lay(d.layout, [f"x{x} express-transport-belt {x},0 E"]).entities[f"x{x}"]
                          for x in (0, 1)])
        r = route(d, st.standing_layout(d, None), asks(d), options=TIERS)
        got = names(r.layout, "n")
        self.assertEqual(got, ["express-transport-belt"], r.lines)
        # the named tier is below the standing one: the row says the new pieces are laid at it
        self.assertIn("below the tier its standing pieces are", r.of("n").reason, r.lines)

    def test_P2_the_named_tier_is_laid_where_nothing_stands(self):
        d = design(LINE.replace("RATE", "5"), head=False)
        r = route(d, options=TIERS)
        self.assertEqual(names(r.layout, "n"), ["fast-transport-belt"])
        r = route(d, options=YELLOW)
        self.assertEqual(names(r.layout, "n"), ["transport-belt"])


if __name__ == "__main__":
    unittest.main()
