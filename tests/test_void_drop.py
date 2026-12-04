"""4.1.2: an inserter dropping onto a tile that destroys items (lava; empty space off a platform's
edge) is said as VOID when the world's tiles are read (lab, 2026-12-03, docs/RELEASE-4.1.md)."""
import unittest

from fkcore import hand, link
from fkcore.catalog import Catalog

CAT = Catalog.load()
RIG = "positions centre\niron-chest 0.5 0.5 as=box\ninserter 0.5 1.5 N\n"


class VoidDrop(unittest.TestCase):
    def test_drop_tiles_are_the_inserters(self):
        res = hand.check(RIG, CAT)
        self.assertEqual(hand.drop_tiles(res, CAT), {(0, 2)})

    def test_a_drop_onto_lava_is_void(self):
        res = hand.check(RIG, CAT, world=[], at=(3009, 3200), void={(3009, 3202): "lava"})
        void = [p for p in res.problems if p.startswith("VOID")]
        self.assertEqual(len(void), 1, res.problems)
        self.assertIn("drops onto lava at 0,2", void[0])
        self.assertIn("destroys every item", void[0])
        self.assertFalse([p for p in res.problems if p.startswith("DROP")])

    def test_a_drop_onto_plain_ground_stays_drop(self):
        res = hand.check(RIG, CAT, world=[], at=(3009, 3200), void={(3010, 3202): "lava"})
        self.assertTrue([p for p in res.problems if p.startswith("DROP")], res.problems)
        self.assertFalse([p for p in res.problems if p.startswith("VOID")])

    def test_the_file_alone_says_lava_and_the_platform_edge(self):
        res = hand.check(RIG, CAT)
        drop = [p for p in res.problems if p.startswith("DROP")]
        self.assertIn("off a platform's edge", drop[0])

    def test_the_read_asks_the_flag_and_the_platform(self):
        lua = link.lua_void_tiles("vulcanus", [(3009, 3202), (1, -2)])
        self.assertIn("destroys_dropped_items", lua)
        self.assertIn('s.platform and t.name == "empty-space"', lua)
        self.assertIn("{3009,3202},{1,-2}", lua)
        link.assert_safe(lua)

    def test_no_points_no_read(self):
        self.assertEqual(link.void_tiles(None, "nauvis", []), {})


if __name__ == "__main__":
    unittest.main()
