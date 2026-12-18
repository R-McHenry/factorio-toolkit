"""Pass 62: foundation pasted later on a platform (K26, Z7, Z9; ``fk.facts.platform``,
``fk.terrain.platform``).

- A platform pastes foundation only where a chain of cells (sides, not corners) joins it to
  foundation already pasted; a cell joined by none is an island and gets nothing: the rule the
  paste's ``fk/game/lua/foundation.lua`` follows, here with no game.
- Foundation asked on a standing thruster's or collector's empty cells removes nothing, as
  measured (pass 63, ``platform.json``): as a tile ghost it is never built, pasted at once it goes
  in under the entity, which stands either way.
"""
from __future__ import annotations

import unittest

import fk.api as api
from fk.facts import platform as P
from fk.terrain import platform as TP

BODY = frozenset((x, y) for x in range(-2, 2) for y in range(-2, 3))     # a thruster at 0,0


class FoundationLaid(unittest.TestCase):
    def test_K26_a_chain_to_standing_foundation_is_pasted_an_island_is_not(self):
        standing = {(0, 0), (1, 0)}
        cells = {(2, 0), (3, 0), (3, 1),       # joined: (2,0) beside (1,0), the rest by a chain
                 (1, 0),                       # already there
                 (5, 5),                       # alone, far off
                 (2, -1)}                      # beside (2,0), which is pasted: joined
        pasted, had, islands = P.foundation_pasted(standing, cells)
        self.assertEqual(pasted, {(2, 0), (3, 0), (3, 1), (2, -1)})
        self.assertEqual(had, {(1, 0)})
        self.assertEqual(islands, {(5, 5)})

    def test_K26_a_corner_is_no_join(self):
        pasted, _had, islands = P.foundation_pasted({(0, 0)}, {(1, 1)})
        self.assertEqual((pasted, islands), (frozenset(), {(1, 1)}))

    def test_Z7_the_ground_after_a_paste(self):
        g = api.platform_ground(BODY, box=(-10, -10, 10, 100))
        after, islands = TP.with_foundation(g, {(2, 0), (3, 0), (8, 8)})
        self.assertEqual(islands, {(8, 8)})
        self.assertEqual(TP.foundation(after), BODY | {(2, 0), (3, 0)})
        self.assertIn((8, 8), TP.empty_space(after))
        self.assertEqual(after.properties, g.properties)

    def test_Z7_a_planet_is_left_as_it_is(self):
        from fk.terrain.file import Terrain
        t = Terrain("nauvis", (0, 0, 4, 4), {}, {})
        self.assertEqual(TP.with_foundation(t, {(1, 1)}), (t, frozenset()))


class FoundationOverRule(unittest.TestCase):
    def test_Z9_the_rules_read_from_the_game_carry_remove_on_collision(self):
        self.assertTrue(P.removes_on_collision("thruster"))
        self.assertTrue(P.removes_on_collision("asteroid-collector"))
        self.assertFalse(P.removes_on_collision("assembling-machine-1"))

    def test_Z9_measured_nothing_is_removed(self):
        # pass 63, tools/read_platform.py: the control ghost beside the hub was built, the
        # ghosts on the rules' cells were not; pasted at once the tiles went in under them
        rows = P.load()["foundation_over_rule"]
        self.assertTrue(rows["control_ghost_built"])
        for name in ("thruster", "asteroid-collector"):
            self.assertEqual((rows[name]["ghost"], rows[name]["free"]), ("refused", "pasted"))
            for way in ("ghost", "free"):
                self.assertTrue(rows[name]["readings"][way]["after"]["stands"])

    def test_Z9_foundation_into_the_exhaust_is_refused_as_a_ghost_and_pasted_at_once(self):
        outcome, cells = P.foundation_over_rule("thruster", (0, 0), 0, {(0, 10), (5, 0)})
        self.assertEqual((outcome, cells), ("refused", {(0, 10)}))
        outcome, cells = P.foundation_over_rule("thruster", (0, 0), 0, {(0, 10)}, free=True)
        self.assertEqual((outcome, cells), ("pasted", {(0, 10)}))
        outcome, _ = P.foundation_over_rule("asteroid-collector", (0, 0), 0, {(0, -1)})
        self.assertEqual(outcome, "refused")

    def test_Z9_foundation_beside_its_body_does_nothing(self):
        self.assertEqual(P.foundation_over_rule("thruster", (0, 0), 0, {(2, 0), (-3, 1)}),
                         (None, frozenset()))
        self.assertEqual(P.foundation_over_rule("iron-chest", (0, 0), 0, {(0, 1)}),
                         (None, frozenset()))

    def test_Z9_a_paste_that_pastes_into_the_exhaust_names_the_thruster(self):
        g = api.platform_ground(BODY | {(2, y) for y in range(0, 6)}, box=(-10, -10, 10, 100))
        # a paste whose footprint runs along beside the foundation into the exhaust's column
        after, islands = TP.with_foundation(g, {(1, 3), (1, 4)})
        self.assertFalse(islands)
        pasted = TP.foundation(after) - TP.foundation(g)
        got = P.foundation_over_rules([("a/t", "thruster", (0, 0), 0)], pasted)
        self.assertEqual(got, (("a/t", "refused", frozenset({(1, 3), (1, 4)})),))


if __name__ == "__main__":
    unittest.main()
