"""fkcore.frames, the foundation of the isotropy migration (assessment-20261208/ISOTROPY-AUDIT.md).

The acceptance test: in a hierarchy of modules nested in one another, each moved and turned, a
local value in the deepest module converts to the top level with one call, and the answer equals
composing the placements one level at a time. Only quarter turns exist, so the rotations are
tested exhaustively (every combination up to depth 5), with random deeper hierarchies on top.
Nothing in the toolkit calls fkcore.frames yet."""
import itertools
import random
import unittest

from fkcore.frames import (DIR_STEPS, E, N, S, W, Box, Dir, Footprint, Frame, FrameMismatch,
                           Placement, Point, Polygon, Tile, Vec, from_flat, to, tree)


def turn(x, y, k):
    """(x, y) turned k quarter turns clockwise about (0, 0), the map's way (y south)."""
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


def by_hand(x, y, placements):
    """A point of the deepest frame -> the top, one level at a time, innermost first."""
    for px, py, rot in reversed(placements):
        x, y = turn(x, y, rot)
        x, y = x + px, y + py
    return x, y


def chain(placements):
    """world/m0/m1/...: one frame per placement, each in the one before. -> (world, deepest)."""
    world = f = Frame("world")
    for i, (x, y, rot) in enumerate(placements):
        f = f.child(f"m{i}", x, y, rot)
    return world, f


SAMPLES = ((0, 0), (0.5, 0.5), (3, -7), (-4.5, 2), (11, 13.5))


class DeepHierarchyTest(unittest.TestCase):
    def test_every_rotation_combination_to_depth_5(self):
        rng = random.Random(1208)
        for depth in range(1, 6):
            moves = [(rng.randint(-50, 50), rng.randint(-50, 50)) for _ in range(depth)]
            for rots in itertools.product(range(4), repeat=depth):
                placements = [(x, y, r) for (x, y), r in zip(moves, rots)]
                world, deep = chain(placements)
                for x, y in SAMPLES:
                    got = Point(x, y, deep).in_(world)
                    self.assertEqual((got.x, got.y), by_hand(x, y, placements), placements)
                    self.assertIs(got.frame, world)

    def test_random_deeper_hierarchies(self):
        rng = random.Random(7)
        for depth in range(6, 13):
            for _ in range(40):
                placements = [(rng.randint(-80, 80), rng.randint(-80, 80), rng.randint(0, 3))
                              for _ in range(depth)]
                world, deep = chain(placements)
                x, y = rng.randint(-30, 30) + rng.choice((0, 0.5)), rng.randint(-30, 30)
                got = deep.local_to_world(Point(x, y, deep))
                self.assertEqual((got.x, got.y), by_hand(x, y, placements))
                back = deep.world_to_local(got)
                self.assertEqual((back.x, back.y, back.frame), (x, y, deep))

    def test_round_trips_of_every_value_between_any_two_frames(self):
        rng = random.Random(3)
        for rots in itertools.product(range(4), repeat=3):
            placements = [(rng.randint(-20, 20), rng.randint(-20, 20), r) for r in rots]
            world, deep = chain(placements)
            frames = [world, world.find("m0"), world.find("m0/m1"), deep]
            for a, b in itertools.permutations(frames, 2):
                for v in (Point(3.5, -7, a), Tile(-4, 9, a), Vec(0, -1, a), Dir(E, a),
                          Box(-3, -2, 5, 4, a), Polygon(((-6, -2), (4, -2), (4, 3)), a),
                          Footprint(1, 1.5, 2, 3, E, a)):
                    self.assertEqual(v.in_(b).in_(a), v, (v, a, b))

    def test_sibling_and_deep_to_deep(self):
        rng = random.Random(5)
        for _ in range(200):
            world = Frame("world")
            a = world.child("a", rng.randint(-40, 40), rng.randint(-40, 40), rng.randint(0, 3))
            b = world.child("b", rng.randint(-40, 40), rng.randint(-40, 40), rng.randint(0, 3))
            a2 = a.child("x", rng.randint(-9, 9), rng.randint(-9, 9), rng.randint(0, 3))
            b2 = b.child("y", rng.randint(-9, 9), rng.randint(-9, 9), rng.randint(0, 3))
            for src, dst in ((a, b), (a2, b2), (b2, a), (a2, a2)):
                p = Point(rng.randint(-9, 9), rng.randint(-9, 9), src)
                self.assertEqual(p.in_(dst), p.in_(world).in_(dst))

    def test_a_frame_as_a_value(self):
        world = tree({"m": (10, 20, 1), "m/c": (3, -2, 2)})
        c = world.find("world/m/c")
        self.assertEqual(c.path, "world/m/c")
        seen = c.in_(world)                         # c's placement as the top level sees it
        self.assertEqual(seen, Placement(12, 23, 3))
        flat_c = world.child("c_flat", seen.x, seen.y, seen.rot)
        for x, y in SAMPLES:
            self.assertEqual(Point(x, y, c).in_(world), Point(x, y, flat_c).in_(world))

    def test_moving_an_ancestor_drops_the_cached_transforms(self):
        world, deep = chain([(5, 5, 1), (2, 0, 0), (0, 3, 3)])
        before = Point(1, 1, deep).in_(world)
        world.find("m0").place(-7, 4, 2)
        after = Point(1, 1, deep).in_(world)
        self.assertEqual((after.x, after.y), by_hand(1, 1, [(-7, 4, 2), (2, 0, 0), (0, 3, 3)]))
        self.assertNotEqual(before, after)


class ValueTest(unittest.TestCase):
    def test_boxes_and_polygons_in_any_quadrant(self):
        rng = random.Random(11)
        for rots in itertools.product(range(4), repeat=3):
            placements = [(rng.randint(-30, 30), rng.randint(-30, 30), r) for r in rots]
            world, deep = chain(placements)
            x0, y0 = rng.randint(-20, 20), rng.randint(-20, 20)
            b = Box(x0, y0, x0 + rng.randint(1, 9), y0 + rng.randint(1, 9), deep)
            got = b.in_(world)
            self.assertEqual(got.area(), b.area())
            self.assertEqual(got.tiles(), {t.in_(world) for t in b.tiles()})
            poly = Polygon(((x0, y0), (x0 + 6, y0), (x0 + 6, y0 + 4), (x0, y0 + 4)), deep)
            self.assertEqual(poly.in_(world).box(), Box(x0, y0, x0 + 6, y0 + 4, deep).in_(world))

    def test_footprints_turn_as_the_game_turns_them(self):
        world = Frame("world")
        for w, h in ((1, 1), (2, 2), (3, 3), (2, 3), (3, 2), (1, 2), (4, 4)):
            for d0 in (N, E, S, W):
                for rot in range(4):
                    for at in ((0, 0), (-5, 3), (11, -8)):
                        m = world.child(f"m{w}{h}{d0}{rot}{at}", at[0], at[1], rot)
                        f = Footprint.at_tile(Tile(4, -7, m), w, h, d0)
                        self.assertTrue(f.centred(), (w, h, d0))
                        g = f.in_(world)
                        self.assertTrue(g.centred(), (w, h, d0, rot, g))
                        self.assertEqual(g.dir, (d0 + 4 * rot) % DIR_STEPS)
                        self.assertEqual(g.size(), f.size() if rot % 2 == 0 else f.size()[::-1])
                        self.assertEqual(g.tiles(), {t.in_(world) for t in f.tiles()})

    def test_the_games_direction_numbering(self):
        world = Frame("world")
        m = world.child("m", 0, 0, 1)
        self.assertEqual([Dir(d, m).in_(world).d for d in (N, E, S, W)], [E, S, W, N])
        self.assertEqual(Vec(0, -1, m).in_(world), Vec(1, 0, world))   # a north normal -> east
        for d in (N, E, S, W):
            self.assertEqual(Dir.of_vec(Dir(d, m).vec()), Dir(d, m))
            self.assertEqual(Dir.of_vec(Dir(d, m).vec().in_(world)), Dir(d, m).in_(world))

    def test_mixing_frames_is_an_error(self):
        world = Frame("world")
        a, b = world.child("a", 3, 4, 1), world.child("b", -2, 0, 0)
        with self.assertRaises(FrameMismatch):
            Point(1, 1, a) - Point(1, 1, b)
        with self.assertRaises(FrameMismatch):
            Box(0, 0, 4, 4, a).contains(Tile(1, 1, b))
        with self.assertRaises(FrameMismatch):
            to(Point(1, 1, a), b, world)             # tagged a, given as b
        with self.assertRaises(FrameMismatch):
            Point(1, 1, a).in_(Frame("elsewhere"))   # another hierarchy
        self.assertEqual(Point(1, 1, a) - Point(1, 1, b).in_(a),
                         Vec(*(c1 - c2 for c1, c2 in zip((1, 1), _xy(Point(1, 1, b).in_(a)))), a))

    def test_negative_positions_and_the_tree_builder(self):
        world = tree({"fe_line": (-5, -5), "fe_line/m": (-13, -2, 3), "fe_line/m/0": (0, 0, 2)})
        got = Point(1, 1, world.find("fe_line/m/0")).in_(world)
        self.assertEqual(_xy(got), by_hand(1, 1, [(-5, -5, 0), (-13, -2, 3), (0, 0, 2)]))

    def test_from_flat_reads_hints_as_written(self):
        class Inst:
            def __init__(self, hints):
                self.hints = hints

        class Flat:
            insts = {"a": Inst({"at": (9, 9, 1), "origin": (5, 5, 1)}),   # origin wins
                     "a/b": Inst({"at": (1, 2, 0)}),
                     "p": Inst({"patch": "iron-ore"}),                     # no frame
                     "p/c": Inst({"at": (0, 0, 0)})}                      # nor its children
        world = from_flat(Flat())
        self.assertEqual(world.find("a").local, Placement(5, 5, 1))
        self.assertEqual(world.find("a/b").local, Placement(1, 2, 0))
        self.assertNotIn("p", world.children)


def _xy(p):
    return p.x, p.y


if __name__ == "__main__":
    unittest.main()
