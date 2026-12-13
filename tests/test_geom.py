"""Geometry in whole cells (SPEC part 2: G1-G25) through fk.geom.

Plain integer arithmetic (``cells``), values that carry their coordinate system (``transform``),
areas as sets of cells (``frame``), reach worked out when needed (``reach``) and the one game
boundary (``boundary``). Entity sizes come from the catalog read from the game.
"""
import json
import os
import re
import unittest

from fk.facts import catalog as _catalog
from fk.facts.catalog import Catalog
from fk.geom import (cells as C, frame as F, reach as R, boundary as B, Node, Transform, Cell,
                     Step, Box, Mismatch, KindError, tree)
from tests._marks import xfail

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(_catalog.DEFAULT_PATH, encoding="utf-8") as _fh:
    NAMES = [row["name"] for row in json.load(_fh)["entities"]]   # every entity the game has
DIRS = (C.N, C.E, C.S, C.W)


def rot(x, y, r):
    """G9: r clockwise quarter turns of (x, y)."""
    for _ in range(r % 4):
        x, y = -y, x
    return x, y


class Cells(unittest.TestCase):

    def test_G2_east_is_plus_x_south_is_plus_y(self):
        """G2: the axes are the game's, +x east and +y south."""
        self.assertEqual(C.side_step("e"), (1, 0))
        self.assertEqual(C.side_step("s"), (0, 1))
        self.assertEqual(C.side_step("n"), (0, -1))
        self.assertEqual(C.side_step("w"), (-1, 0))

    def test_G3_a_box_holds_both_ends(self):
        """G3: a box is its first and last cells, both included."""
        b = C.box(2, 3, 0, 1)
        self.assertEqual(b, (0, 1, 2, 3))
        self.assertEqual(C.box_size(b), (3, 3))
        cells = C.box_cells(b)
        self.assertEqual(len(cells), 9)
        self.assertIn((0, 1), cells)
        self.assertIn((2, 3), cells)
        self.assertTrue(C.in_box(b, (2, 3)))
        self.assertFalse(C.in_box(b, (3, 3)))
        self.assertEqual(C.box_cells((5, 5, 5, 5)), [(5, 5)])

    def test_G3_a_box_value_refuses_a_last_cell_before_its_first(self):
        """G3: x0 <= x1 and y0 <= y1."""
        n = Node("w")
        with self.assertRaises(ValueError):
            Box(2, 0, 1, 0, n)
        with self.assertRaises(ValueError):
            Box(0, 2, 0, 1, n)
        self.assertEqual(Box(1, 1, 1, 1, n).size(), (1, 1))

    def test_G5_an_area_reads_and_prints_as_its_first_and_last_cells(self):
        """G5: an area is X0,Y0,X1,Y1."""
        self.assertEqual(C.area("1,2,3,4"), (1, 2, 3, 4))
        self.assertEqual(C.area("-3,-2,-3,-2"), (-3, -2, -3, -2))
        self.assertEqual(C.area_text((1, 2, 3, 4)), "1,2,3,4")
        self.assertEqual(C.area(C.area_text((-5, 0, 7, 9))), (-5, 0, 7, 9))
        for bad in ("3,0,1,0", "0,3,0,1", "1,2,3", "1,2,3,4,5", "a,b,c,d", ""):
            with self.assertRaises(ValueError, msg=bad):
                C.area(bad)

    def test_G9_a_quarter_turn_maps_x_y_to_minus_y_x(self):
        """G9: a clockwise quarter turn maps (x, y) to (-y, x)."""
        self.assertEqual(C.turn(2, 1), (-1, 2))
        self.assertEqual(C.turn(2, 1, 2), (-2, -1))
        self.assertEqual(C.turn(2, 1, 3), (1, -2))
        self.assertEqual(C.turn(2, 1, -1), (1, -2))
        for x, y in ((0, 0), (3, -7), (-2, 5)):
            self.assertEqual(C.turn(x, y, 4), (x, y))
            for r in range(4):
                self.assertEqual(C.turn(x, y, r), rot(x, y, r))
        self.assertEqual(C.turn(0, 0, 1), (0, 0))         # the origin cell stays put

    def test_G9_directions_and_sides_turn_with_cells(self):
        """G9: a direction turned a quarter adds four of sixteen; a side turns the same way."""
        self.assertEqual(C.turn_dir(C.N), C.E)
        self.assertEqual(C.turn_dir(C.W), C.N)
        self.assertEqual(C.turn_dir(None, 2), C.S)
        self.assertEqual(C.turn_side("n"), "e")
        self.assertEqual(C.turn_side("w", 3), "s")
        for side in C.SIDES:
            self.assertEqual(C.side_step(C.turn_side(side)), C.turn(*C.side_step(side)))

    def test_G11_origins_of_a_3x3_a_2x2_and_a_1x2_from_the_catalog(self):
        """G11: middle on an odd side, the higher middle on an even one."""
        self.assertEqual(CAT.size("assembling-machine-1"), (3, 3))
        self.assertEqual(CAT.box("assembling-machine-1", (5, 5)), (4, 4, 6, 6))
        self.assertEqual(CAT.size("stone-furnace"), (2, 2))
        self.assertEqual(CAT.box("stone-furnace", (5, 5)), (4, 4, 5, 5))
        self.assertEqual(CAT.size("pump"), (1, 2))
        self.assertEqual(CAT.box("pump", (5, 5)), (5, 4, 5, 5))
        self.assertEqual(C.north_box((5, 5)), (-2, -2, 2, 2))
        self.assertEqual(C.north_box((3, 2)), (-1, -1, 1, 0))

    def test_G12_a_footprint_is_the_north_footprint_turned_about_the_origin(self):
        """G12: an entity turns like every other thing, about its origin cell."""
        self.assertEqual(C.footprint((0, 0), (3, 2), C.E), (0, -1, 1, 1))
        self.assertEqual(C.footprint((0, 0), (1, 2), C.E), (0, 0, 1, 0))
        self.assertEqual(C.footprint((0, 0), (1, 2), C.S), (0, 0, 0, 1))
        self.assertEqual(C.footprint((0, 0), (2, 2), C.W), (-1, 0, 0, 1))
        for size in ((1, 1), (2, 2), (3, 2), (1, 2), (3, 5), (2, 1)):
            for r, d in enumerate(DIRS):
                fp = C.footprint((7, -3), size, d)
                self.assertEqual(fp, C.move_box(C.turn_box(C.north_box(size), r), 7, -3))
                self.assertTrue(C.in_box(fp, (7, -3)), (size, d))   # the origin stays inside
                w, h = size
                self.assertEqual(sorted(C.box_size(fp)), sorted((w, h)))
        with self.assertRaises(ValueError):
            C.quarters(2)            # between the compass points: no footprint here

    def test_G16_same_edge_knows_a_cells_east_is_its_neighbours_west(self):
        """G16: one helper answers whether two names are the same edge."""
        self.assertTrue(C.same_edge(((0, 0), "e"), ((1, 0), "w")))
        self.assertTrue(C.same_edge(((1, 0), "w"), ((0, 0), "e")))
        self.assertTrue(C.same_edge(((3, 4), "s"), ((3, 5), "n")))
        self.assertTrue(C.same_edge(((3, 4), "n"), ((3, 4), "n")))
        self.assertFalse(C.same_edge(((0, 0), "e"), ((0, 0), "w")))
        self.assertFalse(C.same_edge(((0, 0), "e"), ((1, 1), "w")))
        self.assertFalse(C.same_edge(((0, 0), "e"), ((-1, 0), "w")))
        self.assertEqual(C.other_name(((2, 2), "n")), ((2, 1), "s"))
        self.assertEqual(C.edge_between((0, 0), (0, 1)), ((0, 0), "s"))
        self.assertIsNone(C.edge_between((0, 0), (1, 1)))

    def test_G16_the_edge_value_names_one_edge_two_ways(self):
        """G16: Edge.other and Edge.same agree with the helper; edges of two systems don't mix."""
        w = Node("w")
        a = w.edge(0, 0, "e")
        self.assertEqual(a.other(), w.edge(1, 0, "w"))
        self.assertTrue(a.same(w.edge(1, 0, "w")))
        self.assertFalse(a.same(w.edge(0, 0, "w")))
        self.assertEqual(a.out().xy(w), (1, 0))
        with self.assertRaises(Mismatch):
            a.same(w.child("m").edge(1, 0, "w"))


class Boundary(unittest.TestCase):

    def test_G7_a_game_position_is_in_the_cell_of_its_floor(self):
        """G7: (gx, gy) is in cell (floor(gx), floor(gy)); no offset and no flip."""
        self.assertEqual(B.cell_of(0.5, 0.5), (0, 0))
        self.assertEqual(B.cell_of(-0.5, 2.99), (-1, 2))
        self.assertEqual(B.cell_of(3, -4), (3, -4))
        self.assertEqual(B.tile_of((7, -2)), (7, -2))

    def test_G7_positions_of_known_entities(self):
        """G7: an entity's game position follows from its origin cell, size and direction."""
        self.assertEqual(B.to_game((0, 0), (1, 1)), (0.5, 0.5))
        self.assertEqual(B.to_game((0, 0), (3, 3)), (0.5, 0.5))
        self.assertEqual(B.to_game((0, 0), (2, 2)), (0.0, 0.0))
        self.assertEqual(B.to_game((0, 0), (1, 2)), (0.5, 0.0))
        self.assertEqual(B.to_game((0, 0), (1, 2), C.E), (1.0, 0.5))
        self.assertEqual(B.to_game((0, 0), (2, 1), C.N), (0.0, 0.5))
        self.assertEqual(B.to_game((10, -4), (3, 3), C.S), (10.5, -3.5))

    def test_G7_the_round_trip_for_every_size_and_direction_in_the_catalog(self):
        """G7: game position <-> origin cell, both ways, for each size and direction."""
        sizes = {CAT.size(n) for n in NAMES if not CAT.is_rail(n)} - {(0, 0)}   # 0x0: no cells
        self.assertIn((3, 3), sizes)
        self.assertIn((2, 2), sizes)
        self.assertIn((1, 2), sizes)
        for size in sorted(sizes):
            for d in DIRS:
                for cell in ((0, 0), (3, -2), (-5, 7)):
                    gx, gy = B.to_game(cell, size, d)
                    self.assertEqual(B.from_game(gx, gy, size, d), cell, (size, d, cell))
                    fp = C.footprint(cell, size, d)
                    # the position is the middle of the footprint
                    self.assertEqual((gx, gy), ((fp[0] + fp[2] + 1) / 2, (fp[1] + fp[3] + 1) / 2))

    def test_G7_G23_a_position_the_size_cannot_stand_at_is_refused(self):
        """G7 G23: a game position a size can't stand at is an error, not rounded."""
        with self.assertRaises(ValueError):
            B.from_game(1.0, 1.0, (3, 3))
        with self.assertRaises(ValueError):
            B.from_game(0.5, 0.5, (2, 2))
        with self.assertRaises(ValueError):
            B.from_game(0.25, 0.5, (1, 1))

    def test_G7_only_game_facing_modules_convert_positions(self):
        """G7: the conversion is used when pasting into or reading from a game, and nowhere else.

        The cell arithmetic of the conversion (``cells.centre_of`` and the rest) is called only
        by the boundary and the game-facing modules. ``fk.facts`` may call the boundary itself:
        the facts it reads are the game's own measurements, given in game positions (fluid box
        offsets, drop vectors, rail tiles), and reading them into cells is reading from a game.
        """
        allowed = ("fk.geom", "fk.game", "fk.layout.blueprint", "fk.oracle", "fk.picture",
                   "fk.router.carried", "fk.terrain.read")      # terrain.read reads a game's map
        reads_game_facts = ("fk.facts",)
        direct = re.compile(r"cells\.(centre_of|origin_of|cell_of|centre2)\(")
        via = re.compile(r"geom import [^\n]*\bboundary\b|geom\.boundary")
        pkg = os.path.join(ROOT, "fk")
        found = []
        for d, _dirs, files in os.walk(pkg):
            for f in files:
                if not f.endswith(".py"):
                    continue
                path = os.path.join(d, f)
                mod = os.path.relpath(path, ROOT)[:-3].replace(os.sep, ".")
                mod = mod[:-len(".__init__")] if mod.endswith(".__init__") else mod

                def under(names):
                    return any(mod == a or mod.startswith(a + ".") for a in names)
                if under(allowed):
                    continue
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                if direct.search(text) or (via.search(text) and not under(reads_game_facts)):
                    found.append(mod)
        self.assertEqual(found, [])

    def test_G7_the_catalog_uses_the_boundary(self):
        """G7: the catalog's centre and origin are the boundary's conversion."""
        for name in ("assembling-machine-1", "stone-furnace", "pump", "splitter", "boiler"):
            for d in DIRS:
                g = CAT.centre_of(name, (4, 9), d)
                self.assertEqual(g, B.to_game((4, 9), CAT.size(name), d))
                self.assertEqual(CAT.origin_of(name, *g, d), (4, 9))


class Values(unittest.TestCase):

    def test_G8_G10_a_rotation_leaves_the_origin_put_and_a_move_shifts_it(self):
        """G8 G10: in the parent, rotation leaves the origin where it is; a move shifts it."""
        w = Node("w")
        m = w.child("m", 3, 4, 1)
        self.assertEqual(m.cell(0, 0).in_(w).xy(w), (3, 4))
        m.place(3, 4, 3)
        self.assertEqual(m.cell(0, 0).in_(w).xy(w), (3, 4))
        m.place(5, 4, 3)
        self.assertEqual(m.cell(0, 0).in_(w).xy(w), (5, 4))
        self.assertEqual(m.cell(1, 0).in_(w).xy(w), (5 + 0, 4 - 1))

    def test_G9_a_transform_turns_about_the_origin_then_moves(self):
        """G9: @(x, y, rot r) maps a cell c to turn(c, r) + (x, y)."""
        t = Transform(10, 20, 1)
        self.assertEqual(t.cell(0, 0), (10, 20))
        self.assertEqual(t.cell(2, 1), (9, 22))
        self.assertEqual(t.step(2, 1), (-1, 2))
        self.assertEqual(t.dir(C.N), C.E)
        self.assertEqual(t.side("s"), "w")
        self.assertEqual(t.box((0, 0, 2, 1)), (9, 20, 10, 22))
        for x, y in ((0, 0), (3, -1), (-4, 6)):
            self.assertEqual(t.inverse().cell(*t.cell(x, y)), (x, y))
        u = Transform(-3, 1, 2)
        self.assertEqual(t.then(u).cell(5, 7), u.cell(*t.cell(5, 7)))

    def test_G9_nested_turns_compose(self):
        """G9 G10: a thing in a turned thing turns by both, about each origin."""
        root = tree({"a": (10, 0, 1), "a/b": (2, 0, 1), "a/b/c": (0, 3, 2)})
        c = root.find("a/b/c")
        expect = Transform(0, 3, 2).then(Transform(2, 0, 1)).then(Transform(10, 0, 1))
        for x, y in ((0, 0), (1, 2), (-3, 1)):
            self.assertEqual(c.cell(x, y).in_(root).xy(root), expect.cell(x, y))
        self.assertEqual(c.dir(C.N).in_(root).d(root), C.N)   # 1 + 1 + 2 turns
        # sibling to sibling goes as through the world
        b = root.find("a/b")
        a = root.find("a")
        self.assertEqual(c.cell(1, 1).in_(a).in_(root), c.cell(1, 1).in_(root))
        self.assertEqual(c.cell(1, 1).in_(b).in_(c), c.cell(1, 1))

    def test_G10_moving_an_ancestor_moves_what_is_below(self):
        """G10: place moves a node; every node below follows."""
        root = tree({"a": (0, 0), "a/b": (1, 1)})
        b = root.find("a/b")
        self.assertEqual(b.cell(0, 0).in_(root).xy(root), (1, 1))
        root.find("a").place(10, 0, 0)
        self.assertEqual(b.cell(0, 0).in_(root).xy(root), (11, 1))

    def test_G20_cell_minus_cell_is_a_step_cell_plus_cell_raises(self):
        """G20: a position and a move are different kinds of value."""
        w = Node("w")
        a, b = w.cell(5, 2), w.cell(1, 1)
        s = a - b
        self.assertIsInstance(s, Step)
        self.assertEqual(s.xy(w), (4, 1))
        self.assertEqual(b + s, a)
        self.assertIsInstance(b + s, Cell)
        self.assertEqual(a - s, b)
        with self.assertRaises(KindError):
            a + b
        with self.assertRaises(KindError):
            s + a
        with self.assertRaises(KindError):
            s - a
        self.assertEqual((s + s).xy(w), (8, 2))
        self.assertEqual((-s).xy(w), (-4, -1))
        self.assertEqual((3 * s).xy(w), (12, 3))

    def test_G20_a_move_shifts_a_cell_and_leaves_a_step_a_rotation_turns_both(self):
        """G20: converting across a moved node shifts cells only; a turned one turns both."""
        w = Node("w")
        moved = w.child("m", 10, 5, 0)
        self.assertEqual(moved.cell(1, 2).in_(w).xy(w), (11, 7))
        self.assertEqual(moved.step(1, 2).in_(w).xy(w), (1, 2))
        turned = w.child("t", 10, 5, 1)
        self.assertEqual(turned.cell(1, 2).in_(w).xy(w), (8, 6))
        self.assertEqual(turned.step(1, 2).in_(w).xy(w), (-2, 1))

    def test_G21_values_of_two_systems_do_not_combine(self):
        """G21: two instances of one module are two systems, even at one place."""
        w = Node("w")
        m1, m2 = w.child("m1", 4, 4), w.child("m2", 4, 4)
        with self.assertRaises(Mismatch):
            m1.cell(0, 0) - m2.cell(0, 0)
        with self.assertRaises(Mismatch):
            m1.cell(0, 0) + m2.step(1, 0)
        with self.assertRaises(Mismatch):
            m1.box(0, 0, 1, 1).contains(m2.cell(0, 0))
        with self.assertRaises(Mismatch):
            m1.step(1, 0) + w.step(1, 0)
        self.assertNotEqual(m1.cell(0, 0), m2.cell(0, 0))
        # one call converts, and then they combine
        self.assertEqual((m1.cell(1, 0) - m2.cell(0, 0).in_(m1)).xy(m1), (1, 0))

    def test_G21_two_hierarchies_do_not_convert(self):
        """G21: a value converts only within one hierarchy of systems."""
        a, b = Node("world"), Node("world")
        with self.assertRaises(Mismatch):
            a.cell(0, 0).in_(b)

    def test_G22_reading_with_the_wrong_node_raises(self):
        """G22: numbers are read by naming the expected system; the wrong one is an error."""
        w = Node("w")
        m = w.child("m", 1, 1)
        c = m.cell(2, 3)
        self.assertEqual(c.xy(m), (2, 3))
        for read in (lambda: c.xy(w), lambda: m.step(1, 0).xy(w),
                     lambda: m.dir(4).d(w), lambda: m.edge(0, 0, "n").at(w),
                     lambda: m.box(0, 0, 1, 1).tuple(w), lambda: m.piece(0, 0, 4).xy(w),
                     lambda: m.piece(0, 0, 4).dir(w), lambda: m.cells([(0, 0)]).cells(w)):
            with self.assertRaises(Mismatch):
                read()

    def test_G22_a_value_has_no_loose_numbers(self):
        """G22: a value does not unpack or index; it is read by naming its node."""
        w = Node("w")
        c = w.cell(1, 2)
        with self.assertRaises(TypeError):
            x, y = c
        with self.assertRaises(TypeError):
            c[0]
        with self.assertRaises(AttributeError):
            c._x = 5
        with self.assertRaises(Mismatch):
            Cell(1, 2, None)

    def test_G23_a_fraction_raises_and_is_never_rounded(self):
        """G23: a fraction where a cell, step, box or direction is expected is an error."""
        w = Node("w")
        for make in (lambda: w.cell(0.5, 0), lambda: w.cell(0, 1.25), lambda: w.step(0.5, 0),
                     lambda: w.box(0, 0, 1.5, 2), lambda: w.dir(4.5), lambda: w.piece(1.5, 0),
                     lambda: w.edge(0.5, 0, "n"), lambda: w.cells([(0.5, 0)]),
                     lambda: Transform(0.5, 0), lambda: Transform(0, 0, 1.5),
                     lambda: w.child("f", 0.5, 0), lambda: w.step(1, 0) * 1.5,
                     lambda: C.area("0,0,1.5,2"), lambda: C.area_text((0, 0, 1.5, 2))):
            with self.assertRaises(ValueError):
                make()
        self.assertEqual(w.cell(2.0, -3.0).xy(w), (2, -3))      # a whole float is whole

    def test_G18_a_piece_turns_its_cell_and_adds_to_its_direction(self):
        """G18: an entity record is an origin cell and a direction; turning one turns both."""
        w = Node("w")
        m = w.child("m", 10, 20, 1)
        p = m.piece(2, 0, C.E).in_(w)
        self.assertEqual(p.xy(w), (10, 22))
        self.assertEqual(p.dir(w), C.S)
        self.assertIsNone(w.child("n", 3, 3, 0).piece(0, 0).in_(w).dir(w))
        self.assertEqual(m.piece(0, 0).in_(w).dir(w), C.E)      # a turn gives it one
        # its footprint follows through cells.footprint
        self.assertEqual(w.piece(5, 5, C.N).footprint((3, 2)).tuple(w), (4, 4, 6, 5))
        self.assertEqual(p.footprint((3, 3)).tuple(w), (9, 21, 11, 23))


class Frames(unittest.TestCase):

    def test_G4_a_cell_is_in_a_shape_when_its_centre_is_on_or_inside(self):
        """G4: the polygon through the vertex cells' centres holds the cells whose centres it holds."""
        tri = F.Frame.from_polygon([(0, 0), (4, 0), (0, 4)])
        want = {(x, y) for x in range(5) for y in range(5) if x + y <= 4}
        self.assertEqual(tri.tiles(), want)
        self.assertIn((2, 2), tri)                   # on the hypotenuse
        self.assertNotIn((3, 2), tri)
        sq = F.Frame.from_polygon([(0, 0), (2, 0), (2, 2), (0, 2)])
        self.assertEqual(sq, F.Frame.from_box(0, 0, 2, 2))
        self.assertTrue(sq.is_box)

    def test_G4_a_polygon_that_is_no_shape_is_refused(self):
        """G4: too few vertices, a repeat, a crossing, no area, a fraction."""
        for verts in ([(0, 0), (1, 0)], [(0, 0), (1, 0), (0, 0), (0, 1)],
                      [(0, 0), (2, 2), (2, 0), (0, 2)], [(0, 0), (1, 0), (2, 0)],
                      [(0, 0), (1.5, 0), (0, 1)]):
            with self.assertRaises(F.ShapeError, msg=verts):
                F.Frame.from_polygon(verts)

    def test_G25_an_area_about_the_origin_turns_about_it_and_the_origin_may_be_outside(self):
        """G25 G9: an area is a box or shape about the origin, which may stand outside it."""
        f = F.Frame.from_box(2, 2, 4, 4)
        self.assertNotIn((0, 0), f)
        self.assertEqual(f.placed(Transform(10, 0, 1)), F.Frame.from_box(6, 2, 8, 4))
        self.assertEqual(f.turned(2), F.Frame.from_box(-4, -4, -2, -2))
        self.assertEqual(f.placed(Transform(10, 0, 1)).unplaced(Transform(10, 0, 1)), f)
        L = F.Frame.from_polygon([(0, 0), (3, 0), (3, 1), (1, 1), (1, 3), (0, 3)])
        for r in range(4):
            self.assertEqual(L.turned(r).tiles(), {rot(x, y, r) for x, y in L})
        self.assertEqual(L.turned(4), L)

    def test_G23_a_fraction_in_an_area_raises(self):
        """G23: a fraction where a box or a cell of an area is expected is an error, never rounded."""
        for make in (lambda: F.Frame.from_box(0, 0, 1.5, 2),
                     lambda: F.Frame.from_tiles([(0.5, 0)]),
                     lambda: F.Frame.from_runs([(0, 0.5, 2)]),
                     lambda: F.Frame.from_box(0, 0, 1, 1).moved(0.5, 0)):
            with self.assertRaises(ValueError):
                make()

    def test_G3_frame_set_operations(self):
        """G3: frames hold closed boxes; union, overlap and minus are cell sets."""
        a, b = F.Frame.from_box(0, 0, 3, 0), F.Frame.from_box(2, 0, 5, 0)
        self.assertEqual((a | b).tiles(), {(x, 0) for x in range(6)})
        self.assertEqual((a & b).tiles(), {(2, 0), (3, 0)})
        self.assertEqual((a - b).tiles(), {(0, 0), (1, 0)})
        self.assertEqual(a.box, (0, 0, 3, 0))
        self.assertEqual(len(F.Frame.from_box(0, 0, 2, 1)), 6)
        self.assertFalse(F.Frame.from_box(1, 0, 0, 0))


class Reach(unittest.TestCase):

    def test_G6_reach_is_worked_out_from_cell_size_and_direction(self):
        """G6: distances come from cells and sizes, in doubled integers so no half appears."""
        self.assertEqual(R.centre2((0, 0), (3, 3)), (1, 1))
        self.assertEqual(R.centre2((0, 0), (2, 2)), (0, 0))
        a, b, c = R.centre2((0, 0)), R.centre2((7, 0)), R.centre2((8, 0))
        self.assertTrue(R.within_wire(a, b, 7.5, 7.5))
        self.assertFalse(R.within_wire(a, c, 7.5, 7.5))
        self.assertFalse(R.within_wire(a, b, 7.5, 6.5))      # the lesser reach
        self.assertEqual(R.box_gap((0, 0, 1, 1), (4, 0, 5, 1)), (2, 0))
        self.assertTrue(R.squares_touch((0, 0, 1, 1), (2, 2, 3, 3)))
        self.assertFalse(R.squares_touch((0, 0, 1, 1), (3, 0, 4, 1)))


if __name__ == "__main__":
    unittest.main()
