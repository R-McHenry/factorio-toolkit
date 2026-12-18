"""Pass 63: the platform helpers a build script reaches through ``fk.api`` (Z9, K26):
``with_foundation``, ``foundation_over_rule``, and ``check_ground(..., paste=True)``, the ground as
the layout's paste leaves it. No game."""
from __future__ import annotations

import unittest

import fk.api as api
from tests.test_game_write import L

BODY = frozenset((x, y) for x in range(-2, 2) for y in range(-2, 3))     # a thruster at 0,0


def codes(found):
    return {(f.where, f.msg.rsplit("(", 1)[1].rstrip(")")) for f in found}


class Names(unittest.TestCase):
    def test_B18_the_helpers_are_in_the_api(self):
        for n in ("with_foundation", "foundation_over_rule", "check_ground", "platform_ground"):
            self.assertIn(n, api.__all__)

    def test_Z9_foundation_over_rule_as_measured(self):
        self.assertEqual(api.foundation_over_rule("thruster", (0, 0), 0, {(0, 3)}),
                         ("refused", frozenset({(0, 3)})))
        self.assertEqual(api.foundation_over_rule("thruster", (0, 0), 0, {(0, 3)}, free=True),
                         ("pasted", frozenset({(0, 3)})))

    def test_K26_with_foundation(self):
        g = api.platform_ground(BODY, box=(-10, -10, 10, 100))
        after, islands = api.with_foundation(g, {(2, 0), (3, 0), (6, 6)})
        self.assertEqual(islands, frozenset({(6, 6)}))
        self.assertEqual(api.foundation_of(after) - api.foundation_of(g), {(2, 0), (3, 0)})


class CheckGroundPasted(unittest.TestCase):
    def setUp(self):
        self.g = api.platform_ground(BODY, box=(-10, -10, 10, 100))
        self.lay = L(("a/t", "thruster", 0, 0, 0, ()),
                     ("a/b", "transport-belt", 2, 0, 0, ()),            # beside the body
                     ("a/i", "transport-belt", 5, -8, 0, ()),           # an island
                     ("a/x", "transport-belt", 1, 3, 0, ()),            # in the exhaust
                     ("a/y", "transport-belt", 1, 4, 0, ()))

    def test_Z9_the_ground_as_handed_over(self):
        self.assertEqual(codes(api.check_ground(self.lay, self.g)),
                         {("a/b", "empty-space"), ("a/i", "empty-space"),
                          ("a/x", "empty-space"), ("a/y", "empty-space")})

    def test_Z9_K26_the_ground_as_the_paste_leaves_it(self):
        self.assertEqual(codes(api.check_ground(self.lay, self.g, paste=True)),
                         {("a/i", "empty-space"), ("a/t", "edge")})

    def test_Z9_a_planet_is_the_same_either_way(self):
        lay = L(("a/b", "transport-belt", 2, 0, 0, ()))
        t = api.platform_ground(BODY, box=(-10, -10, 10, 10))
        t = type(t)("nauvis", t.box, {}, {})
        self.assertEqual(api.check_ground(lay, t), api.check_ground(lay, t, paste=True))


if __name__ == "__main__":
    unittest.main()
