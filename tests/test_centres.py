"""The router's side of the layout record (``fkcore.centres``) and the way across: ``enter``
turns a cell layout into centre rows and half-open boxes, ``leave`` turns it back."""
import unittest

from fkcore import centres, fkp
from fkcore.catalog import Catalog
from fkcore.transform import Mismatch, Node

CAT = Catalog.load()

N, E, S, W = 0, 4, 8, 12

#: (name, origin cell, direction, the game centre worked out by hand, the cells by hand)
PIECES = [
    # odd footprints: the origin is the cell under the centre
    ("transport-belt", (0, 0), E, (0.5, 0.5), {(0, 0)}),
    ("transport-belt", (-7, -9), N, (-6.5, -8.5), {(-7, -9)}),
    ("assembling-machine-1", (5, 5), None, (5.5, 5.5),
     {(x, y) for x in (4, 5, 6) for y in (4, 5, 6)}),
    ("assembling-machine-1", (-2, -6), None, (-1.5, -5.5),
     {(x, y) for x in (-3, -2, -1) for y in (-7, -6, -5)}),
    # even footprints: the origin is the higher of the two middle cells
    ("substation", (10, 10), None, (10, 10), {(9, 9), (10, 9), (9, 10), (10, 10)}),
    ("substation", (-5, 0), None, (-5, 0), {(-6, -1), (-5, -1), (-6, 0), (-5, 0)}),
    ("roboport", (2, -10), None, (2, -10), {(x, y) for x in range(0, 4) for y in range(-12, -8)}),
    # a 2x1 splitter in each direction
    ("splitter", (20, 5), N, (20, 5.5), {(19, 5), (20, 5)}),
    ("splitter", (12, 6), E, (12.5, 6), {(12, 5), (12, 6)}),
    ("splitter", (20, 9), S, (21, 9.5), {(20, 9), (21, 9)}),
    ("splitter", (-9, -1), W, (-8.5, 0), {(-9, -1), (-9, 0)}),
    # a 1x2 pump in each direction
    ("pump", (15, -3), N, (15.5, -3), {(15, -4), (15, -3)}),
    ("pump", (-12, 3), E, (-11, 3.5), {(-12, 3), (-11, 3)}),
    ("pump", (15, 3), S, (15.5, 4), {(15, 3), (15, 4)}),
    ("pump", (-12, 7), W, (-12, 7.5), {(-13, 7), (-12, 7)}),
    # a 3x2 boiler in each direction
    ("boiler", (25, -5), N, (25.5, -5), {(x, y) for x in (24, 25, 26) for y in (-6, -5)}),
    ("boiler", (-2, -2), E, (-1, -1.5), {(x, y) for x in (-2, -1) for y in (-3, -2, -1)}),
    ("boiler", (25, 0), S, (25.5, 1), {(x, y) for x in (24, 25, 26) for y in (0, 1)}),
    ("boiler", (-16, -5), W, (-16, -4.5), {(x, y) for x in (-17, -16) for y in (-6, -5, -4)}),
]

#: rail pieces: recorded by the cell of the game position; the cells are the measured ones
RAILS = [("straight-rail", (31, 1), N), ("straight-rail", (-21, -11), E),
         ("straight-rail", (35, 5), 2), ("straight-rail", (-25, 7), 6),
         ("curved-rail-a", (41, -7), N), ("half-diagonal-rail", (-31, 3), 4)]


def layout(node=None):
    """A factory whose frame reaches behind the origin, holding every piece of PIECES and
    RAILS, with claims, instances, a port, a mark, a cover, a wire and a net line."""
    lay = fkp.Layout("factory", "across", box=(-35, -13, 49, 11), node=node)
    for i, (name, cell, d, _centre, _cells) in enumerate(PIECES):
        attrs = {"net": f"n{i}"} if CAT.kind(name) in fkp.CARRIER_TYPES else {}
        lay.put(f"m/e{i}", name, cell[0], cell[1], d, attrs)
    for i, (name, cell, d) in enumerate(RAILS):
        lay.put(f"rails/r{i}", name, cell[0], cell[1], d)
    lay.insts["m"] = fkp.Inst("m", "Literal", {"k": "v"}, -31, -13, 1, "abc")
    lay.covers["rails"] = fkp.Cover("rails", "rails", {})
    lay.claims["keep"] = fkp.Claim("keep", -35, 8, -30, 11, 99, "spare")
    lay.claims["one"] = fkp.Claim("one", 49, -13, 49, -13)            # a single cell
    lay.marks["a@1"] = fkp.Mark("a@1", [(-1, -1), (3, 4)], 7)
    lay.ports["m.out"] = fkp.PortRec("m.out", 0, 4, E, "LR", "iron-plate|coal")
    lay.wirenets["sig"] = fkp.WireNet("sig", "red")
    lay.wires.append(fkp.Wire("sig", "red", "m/e0", "m/e1"))
    lay.nets.append("far")
    return lay


class FixtureTest(unittest.TestCase):
    def test_the_fixture_is_well_formed_and_has_a_box_line(self):
        lay = layout()
        self.assertEqual(fkp.invariants(lay, CAT), [])
        text = fkp.dumps(lay, CAT)
        self.assertIn("\nbox -35,-13 49,11\n", text)
        self.assertEqual(fkp.loads(text), lay)

    def test_the_hand_cells_are_the_catalogs(self):
        for name, cell, d, _centre, cs in PIECES:
            self.assertEqual(CAT.cells(name, cell, d), cs, (name, cell, d))


class RoundTripTest(unittest.TestCase):
    """enter then leave gives back the same layout."""

    def test_enter_then_leave_is_the_same_layout(self):
        lay = layout()
        back = centres.leave(centres.enter(lay, CAT), CAT)
        self.assertIs(type(back), fkp.Layout)
        self.assertIs(back.node, lay.node)
        self.assertEqual(back, lay)
        self.assertEqual(back.rows(), lay.rows())
        self.assertEqual(fkp.dumps(back, CAT), fkp.dumps(lay, CAT))

    def test_each_record_comes_back(self):
        lay = layout()
        back = centres.leave(centres.enter(lay, CAT), CAT)
        self.assertEqual(back.claims, lay.claims)
        self.assertEqual(back.extent(), lay.extent())
        self.assertEqual(back.box, (-35, -13, 49, 11))
        self.assertEqual(back.insts, lay.insts)
        self.assertEqual(back.ports, lay.ports)
        self.assertEqual(back.covers, lay.covers)
        self.assertEqual(back.marks, lay.marks)
        self.assertEqual((back.wirenets, back.wires, back.nets),
                         (lay.wirenets, lay.wires, lay.nets))
        for key, e in lay.entities.items():
            self.assertEqual(back.entities[key].row(back.node), e.row(lay.node), key)
            self.assertEqual(back.cells(CAT, back.entities[key]), lay.cells(CAT, e), key)

    def test_each_piece_alone(self):
        for name, cell, d, _centre, cs in PIECES:
            lay = fkp.Layout("factory", "one")
            lay.put("a/x", name, cell[0], cell[1], d, {"k": "v"})
            back = centres.leave(centres.enter(lay, CAT), CAT)
            e = back.entities["a/x"]
            self.assertEqual(e.row(back.node), ("a/x", name, cell[0], cell[1], d, {"k": "v"}),
                             (name, cell, d))
            self.assertEqual(back.cells(CAT, e), cs, (name, cell, d))

    def test_a_layout_from_text_with_a_box_line(self):
        text = ("fkp 2 factory boxed\nbox -4,-3 9,6\ninst steam Literal origin -4,-3 rot 0 sig -\n"
                "port steam.water at 0,4 dir E lane L items water\n"
                "claim keep box -4,5 -2,6 \"spare\"\n"
                "e steam/b0 boiler -2,-2 E\ne steam/b1 boiler 2,0 S\n"
                "e ~coal/s1 splitter 9,-1 W net=coal\ne ~water/p1 pump 4,-3 W net=water\n")
        lay = fkp.loads(text)
        self.assertEqual(fkp.dumps(centres.leave(centres.enter(lay, CAT), CAT), CAT), text)

    def test_enter_leaves_the_cell_layout_as_it_was(self):
        lay, same = layout(), layout()
        clay = centres.enter(lay, CAT)
        clay.entities["m/e0"].attrs["net"] = "changed"
        clay.claims.clear()
        clay.insts.clear()
        self.assertEqual(lay, same)

    def test_a_surface_goes_across(self):
        lay = fkp.loads("fkp 2 surface nauvis\nplot mini origin 16,0 rot 1 box 0,0 4,6\n"
                        "claim c box -10,0 -6,4 until 5 \"why\"\ncover robots robots\n"
                        "e robots/r0 roboport 2,10\n")
        clay = centres.enter(lay, CAT)
        self.assertIsNone(clay.extent())
        self.assertEqual(clay.plots, lay.plots)
        self.assertEqual(centres.leave(clay, CAT), lay)


class CentreRowTest(unittest.TestCase):
    """The centre row of a piece has the game centre the catalog gives."""

    def test_the_centre_is_the_catalogs(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        for key, e in lay.entities.items():
            row = clay.entities[key]
            self.assertEqual((row.x, row.y), CAT.centre_of(e.name, lay.xy(e), lay.dir(e)), key)
            self.assertEqual((row.key, row.name, row.dir, row.attrs),
                             (e.key, e.name, lay.dir(e), e.attrs), key)

    def test_the_centre_is_the_games(self):
        clay = centres.enter(layout(), CAT)
        for i, (name, cell, d, centre, _cells) in enumerate(PIECES):
            row = clay.entities[f"m/e{i}"]
            self.assertEqual((row.x, row.y), centre, (name, cell, d))

    def test_the_routers_tiles_are_the_records_cells(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        for key, e in lay.entities.items():
            self.assertEqual(centres.tiles_of(CAT, clay.entities[key]), lay.cells(CAT, e), key)

    def test_a_whole_centre_is_an_int(self):
        clay = centres.enter(layout(), CAT)
        sub, belt = clay.entities["m/e4"], clay.entities["m/e0"]
        self.assertEqual((sub.x, sub.y), (10, 10))
        self.assertIs(type(sub.x), int)
        self.assertIs(type(sub.y), int)
        self.assertIs(type(belt.x), float)

    def test_a_rail_piece(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        back = centres.leave(clay, CAT)
        for i, (name, cell, d) in enumerate(RAILS):
            row = clay.entities[f"rails/r{i}"]
            self.assertEqual((row.x, row.y, row.dir), (cell[0], cell[1], d), (name, cell, d))
            e = back.entities[f"rails/r{i}"]
            self.assertEqual((back.xy(e), back.dir(e)), (cell, d))
            self.assertEqual(back.cells(CAT, e), CAT.cells(name, cell, d))

    def test_owner_and_net_of_a_centre_row(self):
        row = centres.enter(layout(), CAT).entities["m/e7"]
        self.assertEqual((row.owner, row.net), ("m", "n7"))
        self.assertEqual(centres.Entity("lonely", "small-lamp", 0.5, 0.5).owner, "")


class BoxTest(unittest.TestCase):
    """A centre box is half-open where the cell box is closed."""

    def test_extent(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        self.assertEqual(lay.extent(), (-35, -13, 49, 11))
        self.assertEqual(clay.extent(), (-35, -13, 50, 12))
        self.assertEqual(clay.box, lay.box)
        self.assertEqual(centres.extent(clay), (-35, -13, 50, 12))
        self.assertEqual(fkp.extent(lay, 2), (-37, -15, 51, 13))
        self.assertEqual(centres.extent(clay, 2), (-37, -15, 52, 14))
        from_origin = fkp.Layout("factory", "o", box=(0, 0, 6, 4))
        self.assertEqual(centres.extent(centres.enter(from_origin, CAT), 3), (0, 0, 10, 8))
        self.assertEqual(fkp.extent(from_origin, 3), (0, 0, 9, 7))
        self.assertIsNone(centres.extent(centres.enter(fkp.Layout("surface", "s"), CAT)))

    def test_claims(self):
        clay = centres.enter(layout(), CAT)
        keep, one = clay.claims["keep"], clay.claims["one"]
        self.assertIs(type(keep), centres.Claim)
        self.assertEqual((keep.x0, keep.y0, keep.x1, keep.y1), (-35, 8, -29, 12))
        self.assertEqual((keep.name, keep.until, keep.reason), ("keep", 99, "spare"))
        self.assertEqual((one.x0, one.y0, one.x1, one.y1), (49, -13, 50, -12))
        back = centres.leave(clay, CAT).claims
        self.assertIs(type(back["keep"]), fkp.Claim)
        self.assertEqual(back["one"], fkp.Claim("one", 49, -13, 49, -13))

    def test_the_other_records_are_the_same_numbers(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        for name in ("covers", "plots", "marks", "wirenets", "wires", "ports", "nets"):
            self.assertEqual(getattr(clay, name), getattr(lay, name), name)

    def test_an_instance_is_held_by_the_corner_of_its_turned_frame(self):
        # the cell side records the origin cell (SPEC G8); the router's compile keys are written
        # by the first cell of the turned frame, which needs the frame's area
        rec = fkp.Inst("m", "Sealed", {}, 10, 3, 1, "-")           # a 6x5 module, turned once
        got = centres.inst_in(rec, (0, 0, 5, 4))
        self.assertIs(type(got), centres.Inst)
        self.assertEqual((got.x, got.y, got.rot, got.origin), (6, 3, 1, (10, 3)))
        self.assertEqual(got.transform(), rec.transform())
        self.assertEqual(centres.inst_out(got), rec)
        flat = centres.inst_in(fkp.Inst("m", "Sealed", {}, 10, 3, 0, "-"))
        self.assertEqual((flat.x, flat.y), (10, 3))
        # an area that does not start at the origin (a single machine's footprint about it)
        mach = centres.inst_in(fkp.Inst("a", "Assembler", {}, 10, 3, 0, "-"), (-1, -1, 1, 1))
        self.assertEqual((mach.x, mach.y, mach.origin), (9, 2, (10, 3)))
        with self.assertRaises(fkp.Mismatch):                      # turned, and no size to say
            centres.inst_in(rec).x
        clay = centres.enter(layout(), CAT)
        self.assertEqual(centres.leave(clay, CAT).insts, layout().insts)


class SingleRowTest(unittest.TestCase):
    """entity_in / entity_out for single rows."""

    def test_round_trip(self):
        node = Node("job")
        for name, cell, d, centre, cs in PIECES:
            e = fkp.Entity("a/x", name, node.piece(cell[0], cell[1], d), {"net": "n"})
            row = centres.entity_in(CAT, e, node)
            self.assertIs(type(row), centres.Entity)
            self.assertEqual((row.key, row.name, row.x, row.y, row.dir, row.attrs),
                             ("a/x", name, centre[0], centre[1], d, {"net": "n"}))
            back = centres.entity_out(CAT, row, node)
            self.assertIs(type(back), fkp.Entity)
            self.assertEqual(back.row(node), e.row(node), (name, cell, d))
            self.assertEqual(fkp.cells_of(CAT, back, node), cs)
            self.assertIsNot(row.attrs, e.attrs)
            self.assertIsNot(back.attrs, row.attrs)

    def test_rails(self):
        node = Node("job")
        for name, cell, d in RAILS:
            e = fkp.Entity("r/x", name, node.piece(cell[0], cell[1], d))
            back = centres.entity_out(CAT, centres.entity_in(CAT, e, node), node)
            self.assertEqual(back.row(node), e.row(node), (name, cell, d))

    def test_entity_in_reads_by_the_node(self):
        a, b = Node("a"), Node("b")
        e = fkp.Entity("a/x", "pump", a.piece(3, -2, S))
        with self.assertRaises(Mismatch):
            centres.entity_in(CAT, e, b)

    def test_entity_out_binds_to_the_node(self):
        a, b = Node("a"), Node("b")
        out = centres.entity_out(CAT, centres.Entity("a/x", "pump", 3.5, -1, S), b)
        self.assertIs(out.node, b)
        self.assertEqual(out.xy(b), (3, -2))
        with self.assertRaises(Mismatch):
            out.xy(a)

    def test_a_centre_the_size_cannot_stand_at_is_an_error(self):
        # nothing is rounded: a 3x3 on a whole position, a splitter east on a north centre
        node = Node("job")
        for row in (centres.Entity("a/m", "assembling-machine-1", 5, 5),
                    centres.Entity("a/s", "splitter", 20, 5.5, E),
                    centres.Entity("a/b", "transport-belt", 0.25, 0.5, N),
                    centres.Entity("a/r", "straight-rail", 0.5, 1, N)):
            with self.assertRaises(ValueError, msg=row.key):
                centres.entity_out(CAT, row, node)
        clay = centres.enter(layout(), CAT)
        clay.entities["m/e2"].x = 5
        with self.assertRaises(ValueError):
            centres.leave(clay, CAT)


class NoMixTest(unittest.TestCase):
    """The two records do not mix."""

    def test_a_cell_entity_has_no_centre(self):
        e = layout().entities["m/e8"]
        for name in ("x", "y", "dir"):
            with self.assertRaises(AttributeError, msg=name):
                getattr(e, name)

    def test_a_centre_row_has_no_piece(self):
        row = centres.enter(layout(), CAT).entities["m/e8"]
        with self.assertRaises(AttributeError):
            row.piece

    def test_a_cell_layout_refuses_a_centre_row(self):
        lay = fkp.Layout("factory", "x", box=(0, 0, 8, 8))
        row = centres.Entity("a/s", "splitter", 5.5, 6, E, {"net": "n"})
        with self.assertRaises((Mismatch, AttributeError)):
            lay.add(row)
        with self.assertRaises((Mismatch, AttributeError)):
            lay.with_([row])
        self.assertEqual(lay.entities, {})
        for read in (lay.xy, lay.dir, lambda e: lay.cells(CAT, e)):
            with self.assertRaises((Mismatch, AttributeError)):
                read(row)
        with self.assertRaises((Mismatch, AttributeError, TypeError)):
            fkp.Entity("a/s", "splitter", 5.5, 6, E)

    def test_a_centre_layout_refuses_a_cell_entity(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        e = lay.entity("m/new", "splitter", 30, 9, E, {"net": "n"})
        with self.assertRaises(Mismatch):
            clay.add(e)
        with self.assertRaises(Mismatch):
            clay.with_([e])
        self.assertNotIn("m/new", clay.entities)
        row = clay.add(centres.Entity("m/new", "splitter", 30.5, 9, E, {"net": "n"}))
        self.assertIs(clay.entities["m/new"], row)

    def test_a_centre_layout_has_no_cell_readers(self):
        clay = centres.enter(layout(), CAT)
        row = clay.entities["m/e0"]
        for call in (lambda: clay.entity("a/b", "transport-belt", 1, 1),
                     lambda: clay.put("a/b", "transport-belt", 1, 1),
                     lambda: clay.xy(row), lambda: clay.dir(row),
                     lambda: clay.cells(CAT, row), clay.rows):
            with self.assertRaises(TypeError):
                call()

    def test_enter_and_leave_take_their_own_side_only(self):
        lay = layout()
        clay = centres.enter(lay, CAT)
        with self.assertRaises(Mismatch):
            centres.enter(clay, CAT)
        with self.assertRaises(Mismatch):
            centres.leave(lay, CAT)

    def test_a_copy_of_a_centre_layout_is_one(self):
        clay = centres.enter(layout(), CAT)
        cp = clay.copy()
        self.assertIs(type(cp), centres.Layout)
        self.assertIs(cp.node, clay.node)
        self.assertEqual(cp, clay)
        self.assertEqual(centres.leave(cp, CAT), layout())


class NodeTest(unittest.TestCase):
    def test_the_centre_layout_carries_the_node(self):
        lay = layout()
        self.assertIs(centres.enter(lay, CAT).node, lay.node)

    def test_leave_with_another_node_binds_to_it(self):
        lay = layout()
        other = Node("elsewhere")
        out = centres.leave(centres.enter(lay, CAT), CAT, other)
        self.assertIs(out.node, other)
        self.assertEqual(out, lay)                     # the same numbers, in the other node
        for key, e in out.entities.items():
            self.assertIs(e.node, other, key)
            self.assertEqual(out.xy(e), lay.xy(lay.entities[key]), key)
            with self.assertRaises(Mismatch):
                lay.xy(e)
        with self.assertRaises(Mismatch):
            lay.add(out.entity("m/new", "small-lamp", 0, 5))
        out.put("m/new", "small-lamp", 0, 5)


class NamesTest(unittest.TestCase):
    def test_the_names_are_fkps(self):
        # a router-side module imports this in place of fkp
        for name in fkp.__all__:
            self.assertTrue(hasattr(centres, name), name)
        for name in ("Cover", "Plot", "PortRec", "Mark", "WireNet", "Wire", "FkpError",
                     "InvariantError", "natural_key", "net_names", "net_lanes", "loads", "dumps"):
            self.assertIs(getattr(centres, name), getattr(fkp, name), name)
        for name in ("Entity", "Layout", "Claim", "Inst", "extent"):
            self.assertIsNot(getattr(centres, name), getattr(fkp, name), name)
        self.assertTrue(issubclass(centres.Layout, fkp.Layout))
        self.assertIn("route", centres.ROUTER_SIDE)


if __name__ == "__main__":
    unittest.main()
