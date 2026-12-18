"""A machine-to-machine hand is of a kind the effort allows, and the slowest that carries its
flow (P2).

A chest beside an assembler is joined by one inserter and no belt (the link move). The link's
hands were the route's own hand (the fast inserter) whatever ``Effort.inserters`` named: with
``("inserter",)`` fast ones were placed, and with plain and long kinds only the long hand was
tried, which does not fit a one-tile gap, so the nets went unrouted. No game.
"""
import os
import unittest
from collections import Counter

from fk import api, force
from fk.api import Effort, Options, Scoped

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "p2_link_kinds")


def setUpModule():
    force.force(research="none")


def tearDownModule():
    force.clear()


class LinkKinds(unittest.TestCase):

    def routed(self, kinds):
        d = api.elaborate(os.path.join(HERE, "maker.fk"), {})
        t = api.asks(d)
        r = api.route(d, api.standing_layout(d), t,
                      options=Options(effort=Scoped(Effort(inserters=kinds))))
        j = api.judge(d, r.layout, t, routed=r)
        hands = Counter(e.name for e in r.layout.entities.values() if "inserter" in e.name)
        return j, hands

    def test_P2_link_hands_keep_to_the_allowed_kinds(self):
        for kinds in (("inserter",), ("inserter", "long-handed-inserter", "burner-inserter")):
            j, hands = self.routed(kinds)
            self.assertTrue(j.verdict.complete, (kinds, j.lines))
            self.assertEqual(hands, Counter({"inserter": 2}), kinds)

    def test_P2_a_link_a_plain_hand_carries_is_a_plain_hand(self):
        for kinds in ((), ("inserter", "fast-inserter")):
            j, hands = self.routed(kinds)
            self.assertTrue(j.verdict.complete, (kinds, j.lines))
            self.assertEqual(hands, Counter({"inserter": 2}), kinds)


if __name__ == "__main__":
    unittest.main()
