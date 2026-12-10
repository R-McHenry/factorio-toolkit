"""fkcore.cells and fkcore.transform against SPEC.md part 2.

Only quarter turns exist, so the turns are tested exhaustively: every size 1..9 each way at every
direction and rot, and every rotation combination of a hierarchy to depth 5."""
import itertools
import random
import unittest

from fkcore import cells as C
from fkcore.transform import (Box, Cell, Cells, Dir, Edge, KindError, Mismatch, Node, Piece,
                              Step, Transform, tree)

SIZES = [(w, h) for w in range(1, 10) for h in range(1, 10)]
DIRS = (C.N, C.E, C.S, C.W)


def by_hand(x, y, placements):
    """A cell of the deepest node -> the top, one level at a time, innermost first."""
    for px, py, rot in reversed(placements):
        x, y = C.turn(x, y, rot)
        x, y = x + px, y + py
    return x, y


def chain(placements):
    world = n = Node("world")
    for i, (x, y, rot) in enumerate(placements):
        n = n.child(f"m{i}", x, y, rot)
    return world, n


class TheSpecsExamples(unittest.TestCase):
    def test_footprints_facing_north(self):
        self.assertEqual(C.north_box((3, 3)), (-1, -1, 1, 1))      # the middle cell
        self.assertEqual(C.north_box((1, 1)), (0, 0, 0, 0))
        self.assertEqual(C.north_box((2, 2)), (-1, -1, 0, 0))      # the bottom-right of four
        self.assertEqual(C.north_box((1, 2)), (0, -1, 0, 0))
        self.assertEqual(C.north_box((3, 2)), (-1, -1, 1, 0))
        self.assertEqual(C.north_box((4, 4)), (-2, -2, 1, 1))

    def test_a_quarter_turn(self):
        self.assertEqual(C.turn(3, 1), (-1, 3))
        self.assertEqual(C.turn(0, 0, 3), (0, 0))

    def test_a_furnace_turned_moves_a_cell_and_its_origin_stays(self):
        self.assertEqual(C.footprint((5, 5), (2, 2), C.N), (4, 4, 5, 5))
        self.assertEqual(C.footprint((5, 5), (2, 2), C.E), (5, 4, 6, 5))
        self.assertEqual(C.centre_of((5, 5), (2, 2), C.N), (5.0, 5.0))
        self.assertEqual(C.centre_of((5, 5), (2, 2), C.E), (6.0, 5.0))

    def test_facing_north_the_origin_is_floor_of_the_centre(self):
        for size in SIZES:
            gx, gy = C.centre_of((7, -3), size)
            self.assertEqual(C.cell_of(gx, gy), (7, -3), size)

    def test_a_box_is_a_closed_pair(self):
        self.assertEqual(C.box_size((0, 0, 11, 9)), (12, 10))
        self.assertEqual(len(C.box_cells((-2, -1, 1, 1))), 12)
        self.assertTrue(C.in_box((0, 0, 11, 9), (11, 9)))

    def test_an_edge_has_two_names(self):
        self.assertTrue(C.same_edge(((4, 2), "e"), ((5, 2), "w")))
        self.assertTrue(C.same_edge(((4, 2), "n"), ((4, 1), "s")))
        self.assertFalse(C.same_edge(((4, 2), "e"), ((5, 2), "e")))
        self.assertEqual(C.edge_between((4, 2), (4, 3)), ((4, 2), "s"))
        self.assertIsNone(C.edge_between((4, 2), (5, 3)))


class Entities(unittest.TestCase):
    def test_a_turned_footprint_is_the_footprint_turned(self):
        for size, d, rot in itertools.product(SIZES, DIRS, range(4)):
            cell = (4, -9)
            cells = {C.turn(x, y, rot) for x, y in C.box_cells(C.footprint(cell, size, d))}
            turned = C.footprint(C.turn(*cell, rot), size, C.turn_dir(d, rot))
            self.assertEqual(cells, set(C.box_cells(turned)), (size, d, rot))

    def test_the_centre_is_the_footprints_middle(self):
        for size, d in itertools.product(SIZES, DIRS):
            x0, y0, x1, y1 = C.footprint((-6, 11), size, d)
            self.assertEqual(C.centre2((-6, 11), size, d), (x0 + x1 + 1, y0 + y1 + 1))

    def test_the_game_round_trip(self):
        for size, d in itertools.product(SIZES, DIRS):
            for cell in ((0, 0), (-1, -1), (13, -40)):
                gx, gy = C.centre_of(cell, size, d)
                self.assertEqual(C.origin_of(gx, gy, size, d), cell, (size, d, cell))

    def test_the_game_centres_as_the_game_snaps_them(self):
        for size, d in itertools.product(SIZES, DIRS):
            w, h = size if C.quarters(d) % 2 == 0 else size[::-1]
            gx, gy = C.centre_of((3, 8), size, d)
            self.assertEqual((gx % 1 == 0.5, gy % 1 == 0.5), (w % 2 == 1, h % 2 == 1))

    def test_a_position_the_size_cannot_stand_at(self):
        with self.assertRaises(ValueError):
            C.origin_of(5.5, 5.0, (2, 2))
        with self.assertRaises(ValueError):
            C.quarters(2)


class Transforms(unittest.TestCase):
    def test_every_rotation_combination_to_depth_5(self):
        rng = random.Random(5)
        count = 0
        for depth in range(1, 6):
            for rots in itertools.product(range(4), repeat=depth):
                pl = [(rng.randint(-30, 30), rng.randint(-30, 30), r) for r in rots]
                world, deep = chain(pl)
                for x, y in ((0, 0), (3, -7), (-4, 2), (11, 13)):
                    got = Cell(x, y, deep).in_(world)
                    self.assertEqual(got.xy(world), by_hand(x, y, pl))
                    self.assertEqual(got.in_(deep).xy(deep), (x, y))
                count += 1
        self.assertEqual(count, 1364)

    def test_the_origin_cell_stays_put(self):
        for rot in range(4):
            self.assertEqual(Transform(8, -3, rot).cell(0, 0), (8, -3))

    def test_inverse_and_then(self):
        rng = random.Random(7)
        for _ in range(300):
            a = Transform(rng.randint(-9, 9), rng.randint(-9, 9), rng.randrange(4))
            b = Transform(rng.randint(-9, 9), rng.randint(-9, 9), rng.randrange(4))
            c = (rng.randint(-9, 9), rng.randint(-9, 9))
            self.assertEqual(a.inverse().cell(*a.cell(*c)), c)
            self.assertEqual(a.then(b).cell(*c), b.cell(*a.cell(*c)))

    def test_sibling_to_sibling_goes_as_through_the_world(self):
        world = tree({"a": (5, 2, 1), "a/b": (-3, 4, 2), "c": (-7, 0, 3), "c/d": (1, 1, 1)})
        b, d = world.find("a/b"), world.find("c/d")
        direct = Cell(2, 6, b).in_(d)
        through = Cell(2, 6, b).in_(world).in_(d)
        self.assertEqual(direct, through)

    def test_moving_an_ancestor_drops_the_cache(self):
        world = tree({"a": (5, 2, 1), "a/b": (-3, 4, 2)})
        b = world.find("a/b")
        before = Cell(1, 1, b).in_(world)
        world.find("a").place(0, 0, 0)
        self.assertNotEqual(before, Cell(1, 1, b).in_(world))
        self.assertEqual(Cell(1, 1, b).in_(world), Cell(-4, 3, world))

    def test_every_value_turns_with_its_cells(self):
        for rot in range(4):
            world = Node("world")
            m = world.child("m", 10, 20, rot)
            box = Box(-2, -1, 3, 4, m)
            self.assertEqual(box.in_(world).cells(), {c.in_(world) for c in box.cells()})
            self.assertEqual(box.in_(world).size(), (6, 6))
            shape = Cells(frozenset({(0, 0), (1, 0), (1, 1), (-3, 2)}), m)
            self.assertEqual(shape.in_(world).cells(world),
                             frozenset(m.to_world().cell(x, y) for x, y in shape.cells(m)))
            edge = Edge(4, 0, "n", m)
            self.assertTrue(edge.in_(world).same(edge.other().in_(world)))
            self.assertEqual(edge.in_(world).out(), edge.out().in_(world))
            self.assertEqual(Dir(C.N, m).in_(world).step(), Step(0, -1, m).in_(world))

    def test_a_piece_turns_without_its_size(self):
        for size, d, rot in itertools.product(SIZES, DIRS, range(4)):
            world = Node("world")
            m = world.child("m", -4, 6, rot)
            piece = Piece(2, 3, d, m)
            self.assertEqual(piece.in_(world).footprint(size), piece.footprint(size).in_(world))

    def test_a_piece_with_no_direction(self):
        world = Node("world")
        self.assertIsNone(Piece(1, 1, None, world.child("a", 3, 3, 0)).in_(world).dir(world))
        self.assertEqual(Piece(1, 1, None, world.child("b", 3, 3, 1)).in_(world).dir(world), C.E)

    def test_mixing_nodes_is_an_error(self):
        world = Node("world")
        a, b = world.child("a", 1, 1, 0), world.child("b", 2, 2, 1)
        with self.assertRaises(Mismatch):
            Cell(0, 0, a) - Cell(0, 0, b)
        with self.assertRaises(Mismatch):
            Box(0, 0, 1, 1, a).contains(Cell(0, 0, b))
        with self.assertRaises(Mismatch):
            Cell(0, 0, a).in_(Node("elsewhere"))

    def test_only_whole_numbers(self):
        with self.assertRaises(ValueError):
            Transform(1.5, 0, 0)
        with self.assertRaises(ValueError):
            Cell(0, 2.5, Node("world"))
        self.assertEqual(Transform(2.0, 3, 5), Transform(2, 3, 1))
        with self.assertRaises(ValueError):
            Box(3, 0, 2, 0, Node("world"))

    def test_a_transform_as_a_value(self):
        world = tree({"a": (5, 2, 1), "a/b": (-3, 4, 2)})
        seen = world.find("a/b").in_(world)
        flat = Node("flat").child("b", seen.x, seen.y, seen.rot)
        self.assertEqual(Cell(2, -1, flat).in_(flat.root).xy(flat.root),
                         Cell(2, -1, world.find("a/b")).in_(world).xy(world))
        self.assertEqual(Transform(2, 0, 1).then(Transform(1, 1, 1)), Transform(1, 3, 2))


class Mistakes(unittest.TestCase):
    """Each is a slip a caller can make; each is refused (G20 to G23)."""

    def setUp(self):
        self.world = Node("world")
        self.a = self.world.child("a", 4, -2, 1)
        self.b = self.world.child("b", 4, -2, 1)       # the same placement, another node

    def test_a_cell_plus_a_cell(self):
        with self.assertRaises(KindError):
            self.a.cell(1, 2) + self.a.cell(3, 4)
        self.assertEqual(self.a.cell(1, 2) + self.a.step(3, 4), self.a.cell(4, 6))
        self.assertEqual(self.a.cell(4, 6) - self.a.cell(1, 2), self.a.step(3, 4))
        self.assertEqual(self.a.cell(4, 6) - self.a.step(3, 4), self.a.cell(1, 2))
        with self.assertRaises(KindError):
            self.a.step(1, 0) + self.a.cell(0, 0)
        with self.assertRaises(KindError):
            self.a.cell(1, 2) + (3, 4)

    def test_a_move_shifts_a_cell_and_not_a_step(self):
        self.assertEqual(self.a.cell(0, 0).in_(self.world), self.world.cell(4, -2))
        self.assertEqual(self.a.step(0, -1).in_(self.world), self.world.step(1, 0))

    def test_a_fraction_anywhere(self):
        w = self.world
        for make in (lambda: w.cell(1.5, 0), lambda: w.step(1.5, 0), lambda: w.edge(1.5, 0, "n"),
                     lambda: w.box(0, 0, 1.5, 2), lambda: w.piece(1.5, 2), lambda: w.piece(1, 2, 1.9),
                     lambda: w.dir(1.9), lambda: w.cells({(1.9, 2.1)}), lambda: w.cell(True, 0),
                     lambda: w.cell("1", 0), lambda: w.step(1, 0) * 1.5,
                     lambda: w.child("m", 0.5, 0), lambda: w.place(0, 0, 0.5)):
            with self.assertRaises(ValueError):
                make()
        self.assertEqual(w.cell(2.0, 3), w.cell(2, 3))

    def test_a_value_with_no_node(self):
        for make in (lambda: Cell(0, 0, None), lambda: Step(0, 0, "world"), lambda: Dir(0, None),
                     lambda: Edge(0, 0, "n", None), lambda: Box(0, 0, 1, 1, None),
                     lambda: Cells({(0, 0)}, None), lambda: Piece(0, 0, None, None)):
            with self.assertRaises(Mismatch):
                make()
        with self.assertRaises(TypeError):
            Cell(0, 0)

    def test_two_instances_at_one_place_are_two_systems(self):
        with self.assertRaises(Mismatch):
            self.a.cell(0, 0) - self.b.cell(0, 0)
        self.assertNotEqual(self.a.cell(0, 0), self.b.cell(0, 0))
        self.assertEqual(self.a.cell(0, 0).in_(self.world), self.b.cell(0, 0).in_(self.world))

    def test_reading_as_the_wrong_node(self):
        placed = (self.a.cell(2, 4) + self.a.step(1, 0)).in_(self.world)
        self.assertEqual(placed.xy(self.world), (0, 1))
        for read in (lambda: placed.xy(self.a), lambda: self.a.step(1, 0).xy(self.world),
                     lambda: self.a.dir(C.E).d(self.b), lambda: self.a.edge(0, 0, "n").at(self.world),
                     lambda: self.a.box(0, 0, 1, 1).tuple(self.world),
                     lambda: self.a.cells({(0, 0)}).cells(self.b),
                     lambda: self.a.piece(0, 0, C.N).xy(self.world),
                     lambda: self.a.piece(0, 0, C.N).dir(self.world)):
            with self.assertRaises(Mismatch):
                read()

    def test_a_value_has_no_loose_numbers(self):
        c = self.a.cell(1, 2)
        for name in ("x", "y"):
            with self.assertRaises(AttributeError):
                getattr(c, name)
        with self.assertRaises(TypeError):
            x, y = c
        with self.assertRaises(TypeError):
            c[0]
        with self.assertRaises(AttributeError):
            c._x = 5
        with self.assertRaises(TypeError):
            x0, y0, x1, y1 = self.a.box(0, 0, 1, 1)

    def test_a_node_moves_only_through_place(self):
        b = self.a.child("deep", 1, 1, 0)
        before = b.cell(0, 0).in_(self.world)
        with self.assertRaises(AttributeError):
            self.a.local = Transform(0, 0, 0)
        self.assertEqual(b.cell(0, 0).in_(self.world), before)
        self.a.place(0, 0, 0)
        self.assertEqual(b.cell(0, 0).in_(self.world), self.world.cell(1, 1))

    def test_two_trees_with_the_same_names(self):
        other = Node("world").child("a", 4, -2, 1)
        with self.assertRaises(Mismatch):
            self.a.cell(0, 0).in_(other)
        with self.assertRaises(Mismatch):
            self.a.cell(0, 0) - other.cell(0, 0)

    def test_an_uneven_machine_and_its_port(self):
        # a 3x2 machine facing east in a module turned a quarter: asymmetric on both axes
        m = self.world.child("m", 10, -3, 1)
        piece = m.piece(2, 4, C.E)
        self.assertEqual(piece.footprint((3, 2)).tuple(m), (2, 3, 3, 5))
        placed = piece.in_(self.world)
        self.assertEqual((placed.xy(self.world), placed.dir(self.world)), ((6, -1), C.S))
        self.assertEqual(placed.footprint((3, 2)).tuple(self.world), (5, -1, 7, 0))
        self.assertEqual(C.centre_of(placed.xy(self.world), (3, 2), C.S), (6.5, 0.0))
        port = m.edge(3, 5, "s")                       # the machine's south-east cell, south side
        self.assertEqual(port.in_(self.world).at(self.world), ((5, 0), "w"))
        self.assertTrue(placed.footprint((3, 2)).contains(port.in_(self.world).cell()))
        self.assertFalse(placed.footprint((3, 2)).contains(port.other().in_(self.world).cell()))


class Areas(unittest.TestCase):
    def test_an_area_is_written_as_its_first_and_last_cells(self):
        self.assertEqual(C.area("0,0,9,9"), (0, 0, 9, 9))
        self.assertEqual(C.area("5,5,5,5"), (5, 5, 5, 5))
        self.assertEqual(C.area_text((-3, 4, 6, 5)), "-3,4,6,5")
        self.assertEqual(C.area(C.area_text((-3, 4, 6, 5))), (-3, 4, 6, 5))
        for bad in ("5,5,4,9", "1,2,3", "a,b,c,d", "0,0,9.5,9", "nan,0,1,1"):
            with self.assertRaises(ValueError):
                C.area(bad)
        with self.assertRaises(ValueError):
            C.area_text((0, 0, 9.5, 9))

    def test_the_old_half_open_box(self):
        self.assertEqual(C.half_open((0, 0, 9, 9)), (0, 0, 10, 10))
        self.assertEqual(C.from_half_open((-3, 4, 7, 6)), (-3, 4, 6, 5))
        self.assertEqual(C.from_half_open((-3.5, 4, 6.5, 6)), (-4, 4, 6, 5))


if __name__ == "__main__":
    unittest.main()
