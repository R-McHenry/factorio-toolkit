"""A pipe net that ended in an underground pipe on a machine's connection tile puts nothing else there (J6)."""
import unittest

from fk.router.search import fluid_route as F


class PipeEnds(unittest.TestCase):
    def test_J6_a_tile_under_a_pairs_end_is_no_way_into_the_net(self):
        w = F._World((0, 0, 20, 10), set())
        w.owner[(10, 4)] = "other"               # no pipe may stand on 10,5: only a pair's end
        group = lambda key, tile, way: {"keys": [key], "boxes": [], "driver": False, "ports": [(tile, way)]}
        groups = [group("a", (10, 5), 12), group("b", (3, 5), 4)]
        placed, why = F._grow(w, "mine", groups, 0, "keys", 10, 10000)
        self.assertIsNone(why)
        self.assertIn(((10, 5), "ug_out", 4), placed)
        w = F._World((0, 0, 20, 10), set())
        w.owner[(10, 4)] = "other"
        placed, why = F._grow(w, "mine", groups + [group("c", (10, 5), 12)], 0, "keys", 10, 10000)
        tiles = [t for t, _k, _d in placed or ()]
        self.assertEqual(len(tiles), len(set(tiles)))


if __name__ == "__main__":
    unittest.main()
