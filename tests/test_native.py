"""fkroute (native/fkroute, Rust) against the Python it mirrors: the walk, the lane physics.

The lane leg's parity is ``tests.test_lane_state`` (``fkroute.lane_astar`` against
``lanesearch._leg_py``) and ``FK_NATIVE=check`` over any build. The finish, W16: the
tile-state searches (``astar``, ``grow``, ``hubs``, ``hub_search``) are gone from the kernel
with their Python originals (``fkcore.steiner``'s tree, ``route._hub_search``), and the tests
that routed random fields both ways went with them.

Skipped when fkroute is not installed: fkcore stays stdlib only and runs the Python search.
"""
import os
import random
import unittest
from unittest import mock

from fkcore import lanephys, lanesearch, route, steiner
from fkcore.steiner import Grid


def _field(seed):
    """A random field: obstacles and, half the time, a foreign tunnel on a random line."""
    rnd = random.Random(seed)
    w, h = 24, 18
    occ = {(rnd.randrange(w), rnd.randrange(h)) for _ in range(rnd.randrange(40, 120))}
    spans = {0: set(), 1: set()}
    if rnd.random() < 0.5:
        y = rnd.randrange(h)
        x = rnd.randrange(w - 5)
        spans[1] |= {(x + j, y) for j in range(5)}
    return Grid(occ, (), spans)


@unittest.skipIf(steiner._native is None, "fkroute not installed")
class NativeParity(unittest.TestCase):
    def test_the_kernel_is_the_one_the_lane_search_expects(self):
        """One version on both sides: the crate's and ``lanesearch.KERNEL`` (any other kernel
        runs no leg)."""
        self.assertEqual(".".join(map(str, steiner._kernel_version())), lanesearch.KERNEL)
        with mock.patch.dict(os.environ, {"FK_NATIVE": "1"}):
            self.assertTrue(lanesearch.native_on())
            self.assertTrue(steiner.native_on())
        with mock.patch.dict(os.environ, {"FK_NATIVE": "0"}):
            self.assertFalse(lanesearch.native_on())
            self.assertFalse(steiner.native_on())

    def test_the_tile_state_searches_are_gone(self):
        """The finish, W16: no tree, hub or tile-state A* on either side."""
        for name in ("astar", "grow", "hubs", "hub_search"):
            self.assertFalse(hasattr(steiner._native, name), name)
        for name in ("lane_astar", "walk", "physics", "physics_ready", "physics_lookup",
                     "NativeGrid"):
            self.assertTrue(hasattr(steiner._native, name), name)
        for name in ("grow", "Tree", "TapSink", "DropSink", "FixedSink", "dw", "_astar",
                     "_astar_py", "_astar_native", "_grow_py", "_grow_native"):
            self.assertFalse(hasattr(steiner, name), name)
        for name in ("_tree_job", "_hub_job", "_hub_search", "_hubs", "_lanes_first",
                     "_old_with_links", "_direct_rest", "_straight_belt", "LANE_HUB",
                     "TAPS_MAX", "_tap_counts", "_grow", "_grow_attempts"):
            self.assertFalse(hasattr(route, name), name)

    def test_join_runs_straight_on(self):
        """The pair's join by the rules alone: only a belt running straight on holds A|B; an
        entrance holds it too when A rides one lane and the other side is an empty stub."""
        A, B, E = {"a"}, {"b"}, set()
        for h in range(4):
            feeds = [((h + 1) % 4 * 4, {"L": A, "R": A}), ((h + 3) % 4 * 4, {"L": B, "R": B})]
            m = lanephys.tile_mask({"L": A, "R": B}, feeds)
            self.assertEqual(m, 1 << lanephys.mask_bit("belt", h))
        feeds = [(4, {"L": E, "R": A}), (12, {"L": E, "R": E})]
        m = lanephys.tile_mask({"L": A, "R": E}, feeds)
        self.assertEqual(m, 1 << lanephys.mask_bit("belt", 0) | 1 << lanephys.mask_bit("ug_in", 0))

    def test_walk(self):
        """route._walk: the same dict, in the same order, as the Python walk; and ``_walk``
        itself takes the kernel's where the grid is one it knows."""
        for seed in range(150):
            grid = _field(seed)
            rnd = random.Random(seed + 1000)
            box = (-1, -2, 23, 17)
            bg = route._Bounded(grid.occ, box, grid.spans, ctx=route.RouteCtx())
            free = [(x, y) for x in range(box[0], box[2]) for y in range(box[1], box[3])
                    if (x, y) not in grid.occ]
            seeds = [rnd.sample(free, rnd.randrange(1, 3)) for _ in range(rnd.randrange(2, 7))]
            with self.subTest(seed=seed):
                ng = route._native_box_grid(bg)
                self.assertIsNotNone(ng)
                for s in seeds + [[(-5, 3)]]:          # one seed outside the box
                    py = route._walk_py(bg, s)
                    self.assertEqual(list(steiner._native.walk(ng, s, 5)), list(py.items()))
                    with mock.patch.dict(os.environ, {"FK_NATIVE": "check"}):
                        self.assertEqual(list(route._walk(bg, s).items()), list(py.items()))

    def test_check_mode_raises_on_a_difference(self):
        grid = _field(3)
        bg = route._Bounded(grid.occ, (-1, -2, 23, 17), grid.spans, ctx=route.RouteCtx())
        seed = [next((x, y) for x in range(23) for y in range(17) if (x, y) not in grid.occ)]
        with mock.patch.object(route, "_walk_py", lambda *a, **k: {}), \
                mock.patch.dict(os.environ, {"FK_NATIVE": "check"}):
            with self.assertRaises(AssertionError):
                route._walk(bg, seed)

    def test_physics_table_is_lanephys(self):
        """PLAN-4.0 K1: the kernel's lane physics is lanephys's table, every lookup for every
        argument; the table was taken at import and is taken once."""
        n = steiner._native
        self.assertTrue(n.physics_ready())
        self.assertFalse(n.physics(lanephys.table()))        # already set: the first import won
        for via in lanephys.VIAS:
            for s in lanephys.DIRS:
                for d in lanephys.DIRS:
                    for ug in ("in", "out"):
                        self.assertEqual(n.physics_lookup("moves", via, s, d, ug),
                                         lanephys.moves(via, s, d, ug), (via, s, d, ug))
        for a in lanephys.DIRS:
            for b in lanephys.DIRS:
                self.assertEqual(n.physics_lookup("drop_lane", a, b), lanephys.drop_lane(a, b))
                self.assertEqual(n.physics_lookup("mine_lane", a, b), lanephys.mine_lane(a, b))
                for c in lanephys.DIRS:
                    self.assertEqual(n.physics_lookup("turn_drop_lane", a, b, c),
                                     lanephys.turn_drop_lane(a, b, c))
        with self.assertRaises(ValueError):
            n.physics_lookup("moves", "drop", 0, 4, "in")

    def test_unknown_grid_falls_back(self):
        """A Grid subclass with a ``blocked`` of its own has no kernel grid: the walk over it
        is the Python one."""
        class Odd(Grid):
            box = (0, 0, 24, 18)

            def blocked(self, t):
                return t in self.occ or not (0 <= t[0] < 24 and 0 <= t[1] < 18)
        grid = _field(5)
        odd = Odd(grid.occ, (), grid.spans)
        self.assertIsNone(steiner._native_grid(odd))
        self.assertIsNone(route._native_box_grid(odd))
        seed = [next((x, y) for x in range(24) for y in range(18) if (x, y) not in grid.occ)]
        self.assertEqual(route._walk(odd, seed), route._walk_py(odd, seed))


if __name__ == "__main__":
    unittest.main()
