"""The layout record (``fkcore.fkp``, .fkp 2): one small test per promise of its docstrings.

The classes from ``BlueprintRoundTripTest`` down hold promises of ``fkcore.codec`` and
``fkcore.compose`` that no test file of those modules covers (there is no ``test_codec.py`` or
``test_compose.py``); they stay here, written for the cell record.
"""
import base64
import dataclasses
import json
import os
import tempfile
import types
import unittest
import zlib

from fkcore import codec, compose, fkp
from fkcore.catalog import Catalog
from fkcore.transform import Mismatch, Node
from fkcore.transform import Transform

CAT = Catalog.load()


def decode(bp):
    return json.loads(zlib.decompress(base64.b64decode(bp[1:])))["blueprint"]


def encode(doc):
    return "0" + base64.b64encode(zlib.compress(json.dumps({"blueprint": doc}).encode())).decode()


# A 7x7 factory: two gear assemblers fed from an iron belt along the top, an underground pair, a
# splitter and an output belt, all in the factory's own frame. Hand-written, canonical.
MINI = """\
fkp 2 factory mini
box 0,0 6,6
inst gears AsmRow machine=assembling-machine-1 n=2 recipe=iron-gear-wheel origin 0,2 rot 0 sig 0123456789
cover power power pole=small-electric-pole
e gears/i0 fast-inserter 1,1 S net=iron
e gears/i1 fast-inserter 4,1 S net=iron
e gears/m0 assembling-machine-1 1,3 recipe=iron-gear-wheel
e gears/m1 assembling-machine-1 4,3 recipe=iron-gear-wheel
e gears/o0 fast-inserter 1,5 S net=gear
e gears/o1 fast-inserter 4,5 S net=gear
e power/p0 small-electric-pole 3,1
e ~gear/b0 transport-belt 1,6 E net=gear
e ~gear/b1 transport-belt 2,6 E net=gear
e ~gear/b2 transport-belt 3,6 E net=gear
e ~gear/b3 transport-belt 4,6 E net=gear
e ~gear/s0 splitter 5,6 E net=gear
e ~iron/b0 transport-belt 0,0 E net=iron
e ~iron/b1 transport-belt 1,0 E net=iron
e ~iron/b2 transport-belt 4,0 E net=iron
e ~iron/b3 transport-belt 5,0 E net=iron
e ~iron/b10 transport-belt 6,0 S net=iron
e ~iron/u0 underground-belt 2,0 E net=iron ug=in
e ~iron/u1 underground-belt 3,0 E net=iron ug=out
"""

SURFACE = """\
fkp 2 surface nauvis
cover robots robots
plot mini origin 10,0 rot 0 box 0,0 6,6
plot turned origin 26,0 rot 1 box 0,0 6,6
claim boom-test box -10,0 -6,4 until 4500000 "explosives trial"
mark Rory_618@4512000 tiles 3,4 3,5 until 4620000
e robots/r0 roboport 2,10
"""

# A frame that reaches behind the origin (cells -4..9 by -3..6), holding uneven pieces: 3x2
# boilers and 1x2 pumps turned, 2x1 splitters turned, a 2x2 substation, a belt on the frame's
# first cell and one on its last. Hand-written, canonical.
UNEVEN = """\
fkp 2 factory uneven
box -4,-3 9,6
inst steam Literal origin -4,-3 rot 0 sig -
cover power power pole=substation
port steam.water at 0,4 dir E lane L items water
claim keep box -4,5 -2,6 "spare"
e power/s0 substation 8,5
e steam/b0 boiler -2,-2 E
e steam/b1 boiler 2,0 S
e ~coal/b0 transport-belt -4,-3 E net=coal
e ~coal/b1 transport-belt 9,6 N net=coal
e ~coal/s0 splitter 6,2 N net=coal
e ~coal/s1 splitter 9,-1 W net=coal
e ~water/p0 pump -4,0 S net=water
e ~water/p1 pump 4,-3 W net=water
"""

#: the cells each entity of UNEVEN covers, worked out by hand from SPEC G11
UNEVEN_CELLS = {
    "power/s0": {(7, 4), (8, 4), (7, 5), (8, 5)},
    "steam/b0": {(-2, -3), (-1, -3), (-2, -2), (-1, -2), (-2, -1), (-1, -1)},
    "steam/b1": {(1, 0), (2, 0), (3, 0), (1, 1), (2, 1), (3, 1)},
    "~coal/b0": {(-4, -3)},
    "~coal/b1": {(9, 6)},
    "~coal/s0": {(5, 2), (6, 2)},
    "~coal/s1": {(9, -1), (9, 0)},
    "~water/p0": {(-4, 0), (-4, 1)},
    "~water/p1": {(3, -3), (4, -3)},
}

# A Literal's game settings: a chest and two inserters on one red network, the inserters also on
# a green one with a lamp. Each wire is on the end whose key sorts first. Canonical.
CIRCUIT = """\
fkp 2 factory circuit
box 0,0 3,0
inst c Literal origin 0,0 rot 0 sig -
e c/chest0 iron-chest 0,0 config='{"bar":3}' wire=1,ins0,1
e c/ins0 inserter 1,0 E net=c/hand0 config='{"control_behavior":{"circuit_condition":{"comparator":">","constant":5,"first_signal":{"name":"iron-plate","type":"item"}},"circuit_enabled":true}}' wire=1,ins1,1;2,ins1,2
e c/ins1 inserter 2,0 E net=c/hand1 wire=2,lamp0,2
e c/lamp0 small-lamp 3,0 config='{"control_behavior":{"use_colors":true}}'
"""

# Wire nets and wires between a chest, a 1x2 combinator and a lamp. Canonical.
WIRED = """\
fkp 2 factory wired
box 0,0 3,1
inst c Literal origin 0,0 rot 0 sig -
wire alarm red
wire ctl green
wire grid copper
w alarm red c/chest0 c/comb0.in
w ctl green c/comb0.out c/lamp0
e c/chest0 iron-chest 0,0
e c/comb0 decider-combinator 1,1
e c/lamp0 small-lamp 3,0
"""

PORTS = """\
fkp 2 factory ported
box 0,0 19,9
inst both Sealed origin 0,0 rot 0 sig -
inst burn Sealed origin 0,0 rot 0 sig -
inst rib Sealed origin 0,0 rot 0 sig -
port both.plate at 19,5 dir E lane LR items iron-plate|iron-plate
port burn.feed at 6,9 dir N lane LR items iron-ore|coal
port rib.iron at 0,4 dir E lane L items iron-plate
"""


def surface_with(text=SURFACE, factories=None):
    lay = fkp.loads(text)
    mini = fkp.loads(MINI)
    turned = fkp.loads(MINI.replace("factory mini", "factory turned"))
    return compose.compose(lay, factories or {"mini": mini, "turned": turned}, CAT)


def problems(text, **kw):
    return "\n".join(fkp.invariants(fkp.loads(text), CAT, **kw))


class FormatTest(unittest.TestCase):
    def test_canonical_round_trip(self):
        # loads(dumps(x)) == x and dumps(loads(t)) == t for canonical t
        for text in (MINI, SURFACE, UNEVEN, WIRED, PORTS, CIRCUIT):
            lay = fkp.loads(text)
            self.assertEqual(fkp.dumps(lay, CAT), text)
            self.assertEqual(fkp.loads(fkp.dumps(lay)), lay)

    def test_canonical_order_and_comments(self):
        # the header, size, then the records, then the e lines; comments are dropped
        messy = "# hand edit\n" + "\n".join(reversed(MINI.splitlines()[2:])) + "\n"
        messy = MINI.splitlines()[0] + "\n" + MINI.splitlines()[1] + "  # the frame\n" + messy
        self.assertEqual(fkp.dumps(fkp.loads(messy)), MINI)
        lines = UNEVEN.splitlines()
        self.assertEqual(fkp.dumps(fkp.loads("\n".join(lines[:1] + lines[:0:-1]) + "\n")), UNEVEN)

    def test_natural_key_order(self):
        # b2 before b10: digits sort as numbers
        keys = [ln.split()[1] for ln in fkp.dumps(fkp.loads(MINI)).splitlines() if ln[:2] == "e "]
        self.assertLess(keys.index("~iron/b3"), keys.index("~iron/b10"))
        self.assertEqual(sorted(["a/b10", "a/b9", "a/b1"], key=fkp.natural_key),
                         ["a/b1", "a/b9", "a/b10"])
        self.assertEqual(fkp.natural_key("~iron/b10"), ["~iron/b", 10, ""])

    def test_quoted_values(self):
        # whitespace, a quote, a backslash or # in a value: single-quoted, shell style
        lay = fkp.loads(MINI)
        lay.entities["gears/m0"].attrs.update(note="it's # 1 \"x\" \\ y", config='{"a":"b c"}')
        text = fkp.dumps(lay, CAT)
        self.assertIn(""" config='{"a":"b c"}' note='it'"'"'s # 1 "x" \\ y'\n""", text)
        self.assertEqual(fkp.loads(text), lay)
        self.assertEqual(fkp.dumps(fkp.loads(text + "# a comment, then 'one quote\n")), text)

    def test_a_plain_value_is_not_quoted_and_attrs_keep_their_order(self):
        # recipe, net, ug first, then the rest by name
        lay = fkp.Layout("factory", "x", box=(0, 0, 2, 2))
        lay.put("~n/u0", "underground-belt", 1, 1, 4, {"zeta": "1", "ug": "in", "alpha": "a=b",
                                                        "net": "n"})
        self.assertEqual(fkp.dumps(lay).splitlines()[-1],
                         "e ~n/u0 underground-belt 1,1 E net=n ug=in alpha=a=b zeta=1")

    def test_parse_errors_name_the_line(self):
        for text, msg in (("fkp 3 factory x\n", "first line"),
                          ("fkp 2 world x\n", "first line"),
                          ("", "empty file"),
                          ("fkp 2 factory x\ne a/b transport-belt 1,1 E net=x\n"
                           "e a/b transport-belt 2,1 E net=x\n", "duplicate key"),
                          ("fkp 2 factory x\nbogus a b\n", "unknown line"),
                          ("fkp 2 factory x\nwire a b\n", "wire <name> red|green"),
                          ("fkp 2 factory x\nw a blue k/a k/b\n", "w <net> red|green"),
                          ("fkp 2 factory x\nplot a origin 0,0 rot 0 box 0,0 1,1\n", "surfaces only"),
                          ("fkp 2 factory x\nsize 3x3\n", "write box 0,0 2,2"),
                          ("fkp 2 factory x\nbox 0,0 2,2 3,3\n", "belongs to a factory"),
                          ("fkp 2 factory x\ne a/b transport-belt 1;1 E\n", "expected x,y"),
                          ("fkp 2 factory x\ne a/b transport-belt\n", "incomplete e line"),
                          ("fkp 2 factory x\ne a/b transport-belt 1,1 E net=a net=b\n",
                           "net given twice"),
                          ("fkp 2 factory x\ne a/b transport-belt 1,1 E loose\n",
                           "expected key=value"),
                          ("fkp 2 factory x\nnet a\nnet a\n", "a given twice"),
                          ("fkp 2 factory x\ne a/b small-lamp 1,1 note='open\n", "quotation")):
            with self.assertRaises(fkp.FkpError, msg=text) as cm:
                fkp.loads(text, "t.fkp")
            self.assertIn(msg, str(cm.exception))
            self.assertIn("t.fkp", str(cm.exception))

    def test_fkp_1_is_refused(self):
        # an fkp 1 file holds game centres
        for text in ("fkp 1 factory x\nbox 0,0 2,2\n", "fkp 1 surface s\n",
                     "fkp 1 factory x\ne a/b transport-belt 0.5,0.5 E net=n\n"):
            with self.assertRaises(fkp.FkpError) as cm:
                fkp.loads(text, "old.fkp")
            self.assertIn("fkp 1", str(cm.exception))
            self.assertIn("old.fkp:1", str(cm.exception))

    def test_a_fraction_in_the_text_is_refused(self):
        # every number is a whole cell; nothing is rounded
        for line in ("e a/b transport-belt 1.5,1 E net=n",
                     "e a/b transport-belt 1,-0.5 E net=n",
                     "e a/s splitter 5.5,6 E net=n",
                     "box -1.5,0 3,3",
                     "claim c box 0,0 2.5,3",
                     "port a.p at 0.5,4 dir E lane L items x",
                     "inst a Kind origin 0.5,0 rot 0 sig -",
                     "mark m@1 tiles 0.5,1"):
            with self.assertRaises(fkp.FkpError, msg=line) as cm:
                fkp.loads("fkp 2 factory x\n" + line + "\n", "t.fkp")
            self.assertIn("whole number", str(cm.exception), line)
            self.assertIn("t.fkp:2", str(cm.exception))
        with self.assertRaises(fkp.FkpError) as cm:
            fkp.loads("fkp 2 factory x\nbox 0,0 7.5,7\n")
        self.assertIn("whole number", str(cm.exception))

    def test_a_fraction_in_a_record_is_refused(self):
        lay = fkp.Layout("factory", "x", box=(0, 0, 6, 6))
        for args in ((1.5, 2), (1, 2.5), (-0.5, 0), (1, 1, 0.5)):
            with self.assertRaises(ValueError, msg=args) as cm:
                lay.entity("a/b", "transport-belt", *args)
            self.assertIn("whole number", str(cm.exception))
            with self.assertRaises(ValueError, msg=args):
                lay.put("a/b", "transport-belt", *args)
        self.assertEqual(lay.entities, {})
        e = lay.put("a/b", "transport-belt", 1, 2, 4)
        with self.assertRaises(ValueError):
            dataclasses.replace(e, piece=lay.node.piece(1.5, 2, 4))
        # the writer: fmt, and a record line that holds one
        self.assertEqual(fkp.fmt(-3), "-3")
        with self.assertRaises(ValueError):
            fkp.fmt(2.5)
        lay.claims["c"] = fkp.Claim("c", 0, 0, 2.5, 3)
        with self.assertRaises(ValueError):
            fkp.dumps(lay)

    def test_load_and_save(self):
        lay = fkp.loads(UNEVEN)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "uneven.fkp")
            fkp.save(lay, path, CAT)
            with open(path, encoding="utf-8", newline="") as fh:
                self.assertEqual(fh.read(), UNEVEN)
            self.assertEqual(fkp.load(path), lay)
            lay.put("~coal/b9", "transport-belt", 9, 6, 0, {"net": "coal"})   # on ~coal/b1
            with self.assertRaises(fkp.InvariantError):
                fkp.save(lay, path, CAT)
            self.assertEqual(fkp.load(path), fkp.loads(UNEVEN))                # not written


class EntityTest(unittest.TestCase):
    """An entity is an origin cell and a direction, read by naming its layout's node."""

    def test_read_through_the_layout(self):
        lay = fkp.loads(UNEVEN)
        e = lay.entities["steam/b0"]
        self.assertEqual(lay.xy(e), (-2, -2))
        self.assertEqual(lay.dir(e), 4)
        self.assertEqual(lay.xy(lay.entities["power/s0"]), (8, 5))
        self.assertIsNone(lay.dir(lay.entities["power/s0"]))
        self.assertEqual(lay.dir(lay.entities["~water/p1"]), 12)

    def test_cells_of_uneven_pieces(self):
        # the origin rule (G11): the north footprint turned about the origin cell
        lay = fkp.loads(UNEVEN)
        self.assertEqual({k: lay.cells(CAT, e) for k, e in lay.entities.items()}, UNEVEN_CELLS)
        for k, e in lay.entities.items():
            self.assertEqual(fkp.cells_of(CAT, e, lay.node), UNEVEN_CELLS[k], k)

    def test_read_through_the_node(self):
        lay = fkp.loads(UNEVEN)
        e = lay.entities["~water/p0"]
        self.assertIs(e.node, lay.node)
        self.assertEqual(e.xy(lay.node), (-4, 0))
        self.assertEqual(e.d(lay.node), 8)
        self.assertEqual(e.row(lay.node), ("~water/p0", "pump", -4, 0, 8, {"net": "water"}))
        row = e.row(lay.node)
        row[5]["net"] = "changed"                       # the row's attrs are a copy
        self.assertEqual(e.attrs, {"net": "water"})

    def test_rows_are_plain_values_in_key_order(self):
        lay = fkp.loads(UNEVEN)
        rows = lay.rows()
        self.assertEqual([r[0] for r in rows], list(UNEVEN_CELLS))
        self.assertEqual(rows[1], ("steam/b0", "boiler", -2, -2, 4, {}))
        self.assertEqual(rows[0], ("power/s0", "substation", 8, 5, None, {}))

    def test_there_is_no_centre_on_the_record(self):
        e = fkp.loads(MINI).entities["~gear/s0"]
        for name in ("x", "y", "dir"):
            self.assertFalse(hasattr(e, name), name)
        self.assertFalse(hasattr(fkp, "tiles_of"))

    def test_entity_and_put(self):
        lay = fkp.Layout("factory", "x", box=(0, 0, 6, 6))
        e = lay.entity("a/s0", "splitter", 5, 6, 4, {"net": "n"})
        self.assertEqual(lay.entities, {})                           # entity() does not add
        self.assertEqual(e.row(lay.node), ("a/s0", "splitter", 5, 6, 4, {"net": "n"}))
        self.assertEqual(lay.cells(CAT, e), {(5, 5), (5, 6)})
        p = lay.put("a/p0", "small-electric-pole", -1, -2)
        self.assertIs(lay.entities["a/p0"], p)
        self.assertEqual((lay.xy(p), lay.dir(p), p.attrs), ((-1, -2), None, {}))
        with self.assertRaises(fkp.FkpError) as cm:
            lay.put("a/p0", "small-electric-pole", 3, 3)
        self.assertIn("duplicate key", str(cm.exception))

    def test_a_direction_is_one_of_sixteen(self):
        lay = fkp.loads("fkp 2 factory x\n" + "".join(
            f"e r/d{i} straight-rail {4 * i},0 {d}\n" for i, d in enumerate(fkp.DIRS)))
        self.assertEqual([lay.dir(lay.entities[f"r/d{i}"]) for i in range(16)], list(range(16)))
        self.assertEqual(fkp.loads(fkp.dumps(lay)), lay)

    def test_a_moved_entity_is_a_new_piece(self):
        lay = fkp.loads(MINI)
        e = lay.entities["~gear/s0"]
        moved = dataclasses.replace(e, piece=lay.node.piece(-3, 2, 12))
        self.assertEqual(lay.xy(moved), (-3, 2))
        self.assertEqual(lay.cells(CAT, moved), {(-3, 2), (-3, 3)})
        self.assertEqual(lay.xy(e), (5, 6))                          # the old record is as it was

    def test_owner_and_net(self):
        lay = fkp.loads(MINI)
        self.assertEqual(lay.entities["~iron/u0"].owner, "~iron")
        self.assertEqual(lay.entities["~iron/u0"].net, "iron")
        self.assertEqual(lay.entities["gears/m0"].owner, "gears")
        self.assertIsNone(lay.entities["gears/m0"].net)
        self.assertEqual(lay.entity("a/b/c", "small-lamp", 0, 0).owner, "a/b")
        self.assertEqual(lay.entity("lonely", "small-lamp", 0, 0).owner, "")


class NodeTest(unittest.TestCase):
    """Every entity of a layout is in its node; a record of another layout is a Mismatch."""

    def test_another_layouts_entity_read_this_way_is_a_mismatch(self):
        a, b = fkp.loads(UNEVEN), fkp.loads(UNEVEN)
        self.assertIsNot(a.node, b.node)
        e = a.entities["steam/b1"]
        for read in (lambda: b.xy(e), lambda: b.dir(e), lambda: b.cells(CAT, e),
                     lambda: e.xy(b.node), lambda: e.d(b.node), lambda: e.row(b.node),
                     lambda: fkp.cells_of(CAT, e, b.node), lambda: fkp.entity_line(e, b.node)):
            with self.assertRaises(Mismatch):
                read()
        self.assertEqual(a.xy(e), (2, 0))

    def test_add_and_with_refuse_another_nodes_entity(self):
        a, b = fkp.loads(MINI), fkp.loads(UNEVEN)
        e = b.entities["steam/b1"]
        with self.assertRaises(Mismatch):
            a.add(e)
        with self.assertRaises(Mismatch):
            a.with_([e])
        self.assertNotIn("steam/b1", a.entities)
        # converted to the layout's node first, it goes in
        root = Node("world")
        na, nb = root.child("a", 10, 0), root.child("b", 0, 20, 1)
        la, lb = fkp.Layout("factory", "a", node=na), fkp.Layout("factory", "b", node=nb)
        pump = lb.put("~w/p0", "pump", 3, -1, 8, {"net": "w"})
        with self.assertRaises(Mismatch):
            la.add(pump)
        there = la.add(dataclasses.replace(pump, piece=pump.piece.in_(na)))
        self.assertEqual((la.xy(there), la.dir(there)), ((-9, 23), 12))

    def test_an_entity_stands_at_a_piece(self):
        lay = fkp.Layout("factory", "x")
        for piece in ((1, 2), None, lay.node.cell(1, 2)):
            with self.assertRaises(Mismatch):
                fkp.Entity("a/b", "small-lamp", piece)

    def test_a_copy_keeps_the_node(self):
        lay = fkp.loads(UNEVEN)
        cp = lay.copy()
        self.assertIs(cp.node, lay.node)
        self.assertEqual(cp, lay)
        e = lay.entities["~coal/s1"]
        self.assertEqual(cp.xy(e), (9, -1))
        cp.add(lay.entity("~coal/b2", "transport-belt", 0, 5, 0, {"net": "coal"}))
        self.assertNotIn("~coal/b2", lay.entities)                   # the copy's own tables
        self.assertEqual(lay.copy(name="other").name, "other")
        self.assertIs(lay.copy(name="other").node, lay.node)
        self.assertEqual((cp.box, cp.ports, cp.claims), (lay.box, lay.ports,
                                                                  lay.claims))

    def test_with_adds_and_takes_out(self):
        lay = fkp.loads(MINI)
        new = lay.entity("power/p1", "small-electric-pole", 6, 3)
        got = lay.with_([new], without=["power/p0", lay.entities["~iron/b10"]])
        self.assertIs(got.node, lay.node)
        self.assertIn("power/p1", got.entities)
        self.assertNotIn("power/p0", got.entities)
        self.assertNotIn("~iron/b10", got.entities)
        self.assertEqual(lay, fkp.loads(MINI))                       # this one is not changed
        self.assertEqual((got.insts, got.covers, got.box), (lay.insts, lay.covers, lay.box))
        with self.assertRaises(fkp.FkpError) as cm:
            lay.with_([lay.entity("power/p0", "small-electric-pole", 6, 3)])
        self.assertIn("duplicate key", str(cm.exception))

    def test_with_takes_a_placing_tools_result(self):
        lay = fkp.loads(MINI)
        res = types.SimpleNamespace(new=[lay.entity("robots/r0", "roboport", 9, 9)],
                                    set_aside=["power/p0"],
                                    cover=fkp.Cover("robots", "robots", {}))
        got = lay.with_(res)
        self.assertIn("robots/r0", got.entities)
        self.assertNotIn("power/p0", got.entities)
        self.assertEqual(got.covers["robots"], fkp.Cover("robots", "robots", {}))
        self.assertNotIn("robots", lay.covers)
        with self.assertRaises(fkp.FkpError):
            got.with_(res)                                           # a result goes in once

    def test_the_same_record_in_two_nodes_is_equal(self):
        a, b = fkp.loads(UNEVEN), fkp.loads(UNEVEN)
        self.assertIsNot(a.node, b.node)
        self.assertEqual(a, b)
        b.entities["~coal/b1"] = dataclasses.replace(b.entities["~coal/b1"],
                                                     piece=b.node.piece(9, 5, 0))
        self.assertNotEqual(a, b)

    def test_a_smuggled_entity_is_not_written(self):
        a, b = fkp.loads(MINI), fkp.loads(UNEVEN)
        a.entities["steam/b1"] = b.entities["steam/b1"]              # past add()
        self.assertTrue(any(p.startswith("steam/b1: its piece is in")
                            for p in fkp.invariants(a, CAT)))
        with self.assertRaises(fkp.InvariantError):
            fkp.dumps(a, CAT)
        with self.assertRaises(Mismatch):
            fkp.dumps(a)


class BoxTest(unittest.TestCase):
    """A box is its first and last cells."""

    def test_a_box_from_the_origin(self):
        lay = fkp.loads(MINI)
        self.assertEqual(lay.box, (0, 0, 6, 6))
        self.assertEqual(lay.extent(), (0, 0, 6, 6))
        self.assertEqual(fkp.extent(lay), (0, 0, 6, 6))

    def test_a_box_line_reaches_behind_the_origin(self):
        lay = fkp.loads(UNEVEN)
        self.assertEqual(lay.box, (-4, -3, 9, 6))
        self.assertEqual(lay.extent(), (-4, -3, 9, 6))
        self.assertIn("box -4,-3 9,6\n", fkp.dumps(lay))
        self.assertNotIn("\nsize ", fkp.dumps(lay))
        # a box from the origin is written as a box too
        self.assertIn("\nbox 0,0 9,6\n", fkp.dumps(fkp.loads("fkp 2 factory x\nbox 0,0 9,6\n")))
        # a single cell is a box: its first cell is its last
        self.assertEqual(fkp.loads("fkp 2 factory x\nbox -2,-2 -2,-2\n").extent(),
                         (-2, -2, -2, -2))
        for bad in ("box 3,0 2,5", "box 0,5 5,4"):
            with self.assertRaises(fkp.FkpError) as cm:
                fkp.loads(f"fkp 2 factory x\n{bad}\n")
            self.assertIn("first and last cells", str(cm.exception))

    def test_no_size_no_extent(self):
        lay = fkp.loads(SURFACE)
        self.assertIsNone(lay.extent())
        self.assertIsNone(fkp.extent(lay))
        self.assertIsNone(fkp.extent(types.SimpleNamespace()))

    def test_extent_with_a_margin(self):
        # grown on the east and south, and on the sides that reach behind the origin
        self.assertEqual(fkp.extent(fkp.loads(MINI), 2), (0, 0, 8, 8))
        self.assertEqual(fkp.extent(fkp.loads(UNEVEN), 2), (-6, -5, 11, 8))
        self.assertEqual(fkp.extent(types.SimpleNamespace(box=(0, 0, 2, 1))), (0, 0, 2, 1))
        self.assertEqual(fkp.extent(types.SimpleNamespace(box=(-1, 0, 2, 1)), 1),
                         (-2, 0, 3, 2))

    def test_a_claim_is_its_first_and_last_cells(self):
        c = fkp.loads(SURFACE).claims["boom-test"]
        self.assertEqual((c.x0, c.y0, c.x1, c.y1), (-10, 0, -6, 4))
        self.assertEqual((c.until, c.reason), (4500000, "explosives trial"))
        k = fkp.loads(UNEVEN).claims["keep"]
        self.assertEqual((k.x0, k.y0, k.x1, k.y1, k.until, k.reason), (-4, 5, -2, 6, None, "spare"))
        with self.assertRaises(fkp.FkpError):
            fkp.loads("fkp 2 surface s\nclaim c box 0,0 1,1 \"one\" \"two\"\n")

    def test_a_plots_box(self):
        lay = fkp.loads(SURFACE)
        self.assertEqual(lay.plots["mini"].box(), (10, 0, 16, 6))
        # a plot is placed by its origin: a quarter turn puts the factory's cell (0, 0) on
        # the box's last column (its area 2 columns by 5 rows in the factory's own cells)
        self.assertEqual(fkp.Plot("f", 1, 2, 1, (0, 0, 1, 4)).box(), (-3, 2, 1, 3))
        self.assertEqual(fkp.Plot("f", 4, 4, 0, (0, 0, 0, 0)).box(), (4, 4, 4, 4))
        # an area behind its origin (SPEC G25): the origin stands outside it
        self.assertEqual(fkp.Plot("f", 10, 10, 0, (-6, -4, -1, -1)).box(), (4, 6, 9, 9))
        self.assertEqual(fkp.Plot("f", 10, 10, 2, (-6, -4, -1, -1)).box(), (11, 11, 16, 14))

    def test_a_mark_is_cells(self):
        m = fkp.loads(SURFACE).marks["Rory_618@4512000"]
        self.assertEqual((m.tiles, m.until), ([(3, 4), (3, 5)], 4620000))

    def test_the_last_cell_is_inside_and_the_next_is_not(self):
        lay = fkp.loads(UNEVEN)                        # belts stand on its first and last cells
        self.assertEqual(fkp.invariants(lay, CAT), [])
        for x, y in ((10, 6), (9, 7), (-5, -3), (-4, -4)):
            out = lay.with_([lay.entity("~coal/b9", "transport-belt", x, y, 0, {"net": "coal"})])
            self.assertEqual(fkp.invariants(out, CAT),
                             [f"~coal/b9: tile {x},{y} is outside the factory's -4,-3..9,6 frame"])


class NetTest(unittest.TestCase):
    """A carrier's ``net=``: one net, a belt's two lanes, several nets on a lane."""

    def test_net_names(self):
        for net, names in (("iron", ["iron"]), ("iron|copper", ["iron", "copper"]),
                           ("iron|", ["iron"]), ("|copper", ["copper"]),
                           ("ore+fuel|", ["ore", "fuel"]), ("ore+fuel", ["ore", "fuel"]),
                           ("a|a", ["a"]), ("b+a|a+c", ["b", "a", "c"]), ("", []), (None, [])):
            self.assertEqual(fkp.net_names(net), names, net)
        got = fkp.net_names("iron|copper")
        got.append("x")                                 # a fresh list each call
        self.assertEqual(fkp.net_names("iron|copper"), ["iron", "copper"])

    def test_net_lanes(self):
        self.assertIsNone(fkp.net_lanes("iron"))
        self.assertIsNone(fkp.net_lanes("ore+fuel"))
        self.assertIsNone(fkp.net_lanes(None))
        self.assertEqual(fkp.net_lanes("iron|copper"), {"L": ["iron"], "R": ["copper"]})
        self.assertEqual(fkp.net_lanes("iron|"), {"L": ["iron"], "R": []})
        self.assertEqual(fkp.net_lanes("|copper"), {"L": [], "R": ["copper"]})
        self.assertEqual(fkp.net_lanes("ore+fuel|"), {"L": ["ore", "fuel"], "R": []})

    def test_pair_net_and_hand_net(self):
        self.assertEqual(fkp.pair_net("iron", "copper"), "iron|copper")
        self.assertEqual(fkp.net_lanes(fkp.pair_net("iron", "")), {"L": ["iron"], "R": []})
        self.assertEqual(fkp.hand_net("ore|fuel"), "ore+fuel")
        self.assertEqual(fkp.hand_net("ore+fuel|"), "ore+fuel")
        self.assertEqual(fkp.hand_net("iron"), "iron")
        self.assertIsNone(fkp.hand_net(None))

    def test_map_nets_keeps_the_lanes(self):
        self.assertEqual(fkp.map_nets("ore|fuel", lambda n: "main/" + n), "main/ore|main/fuel")
        self.assertEqual(fkp.map_nets("ore+fuel|", str.upper), "ORE+FUEL|")
        self.assertIsNone(fkp.map_nets(None, str.upper))


class PortTest(unittest.TestCase):
    """A sealed module's port tile is a record of its own."""

    def test_the_record(self):
        lay = fkp.loads(PORTS)
        self.assertEqual(lay.ports["rib.iron"], fkp.PortRec("rib.iron", 0, 4, 4, "L", "iron-plate"))
        self.assertEqual(lay.ports["both.plate"],
                         fkp.PortRec("both.plate", 19, 5, 4, "LR", "iron-plate|iron-plate"))
        self.assertEqual(lay.ports["burn.feed"],
                         fkp.PortRec("burn.feed", 6, 9, 0, "LR", "iron-ore|coal"))
        self.assertEqual(fkp.dumps(lay, CAT), PORTS)

    def test_keys(self):
        self.assertEqual(fkp.port_key("rib.iron"), "rib/iron")
        self.assertEqual(fkp.port_key("a/b.c"), "a/b/c")
        self.assertEqual(fkp.port_record_key("a/b/c"), "a/b.c")
        self.assertEqual(fkp.port_record_key(fkp.port_key("rib.iron")), "rib.iron")

    def test_a_malformed_port_line(self):
        for line, msg in (("port a.p at 0,4 dir X lane L items i", "compass direction"),
                          ("port a.p at 0,4 dir E lane both items i", "L, R or LR"),
                          ("port ap at 0,4 dir E lane L items i", "<inst>.<name>"),
                          ("port a.p at 0,4 dir E lane L", "port <inst>.<name> at"),
                          ("port a.p at 0,4 dir E lane L items i\n"
                           "port a.p at 1,4 dir E lane L items i", "given twice")):
            with self.assertRaises(fkp.FkpError, msg=line) as cm:
                fkp.loads(f"fkp 2 factory x\n{line}\n")
            self.assertIn(msg, str(cm.exception))
        with self.assertRaises(fkp.FkpError) as cm:
            fkp.loads("fkp 2 surface s\nport a.p at 0,4 dir E lane L items i\n")
        self.assertIn("belongs to a factory", str(cm.exception))

    def test_a_copy_keeps_the_ports(self):
        lay = fkp.loads(PORTS)
        self.assertEqual(lay.copy(entities={}).ports, lay.ports)
        self.assertEqual(lay.with_([]).ports, lay.ports)

    def test_a_port_is_in_its_modules_own_frame(self):
        # the tile in the layout is the record's, turned about the instance's origin cell and
        # moved with it (SPEC G9); the instance's size plays no part
        port = fkp.PortRec("m.out", 0, 4, 4, "L", "x")
        self.assertEqual(fkp.port_tile(fkp.Inst("m", "Sealed", {}, -4, 3, 0, "-"), port), (-4, 7))
        self.assertEqual(fkp.port_tile(fkp.Inst("m", "Sealed", {}, 0, 3, 1, "-"), port), (-4, 3))
        self.assertEqual(fkp.port_tile(fkp.Inst("m", "Sealed", {}, 1, 7, 2, "-"), port), (1, 3))
        self.assertEqual(fkp.port_tile(fkp.Inst("m", "Sealed", {}, -4, 8, 3, "-"), port), (0, 8))

    def test_a_line_placed_at_a_corner_is_refused(self):
        # the form before origins: an error that says how to get the layout again, never read
        for line in ("inst m Sealed at 6,3 rot 0 sig -",):
            with self.assertRaises(fkp.FkpError) as cm:
                fkp.loads(f"fkp 2 factory x\n{line}\n")
            self.assertIn("build the layout again", str(cm.exception))
        with self.assertRaises(fkp.FkpError) as cm:
            fkp.loads("fkp 2 surface s\nplot a at 0,0 rot 0 box 0,0 1,1\n")
        self.assertIn("build the layout again", str(cm.exception))

    def test_port_invariants(self):
        text = ("fkp 2 factory x\nbox -4,-3 9,6\ninst m Sealed origin 6,3 rot 0 sig -\n"
                "port m.out at 3,3 dir E lane L items x\n")
        self.assertEqual(problems(text), "")
        self.assertIn("port m.out: tile 10,3 is outside the factory's -4,-3..9,6 frame",
                      problems(text.replace("at 3,3", "at 4,0")))
        self.assertIn("port m.out: no inst line m in the layout",
                      problems(text.replace("inst m ", "inst n ")))
        # a turned module's port turns about the instance's origin cell
        turned = text.replace("origin 6,3 rot 0", "origin 10,3 rot 1").replace("at 3,3", "at 0,4")
        self.assertEqual(problems(turned), "")                                # lands on 6,3
        self.assertIn("port m.out: tile 10,3 is outside",
                      problems(turned.replace("at 0,4", "at 0,0")))


class WireTest(unittest.TestCase):
    """``wire`` is a wire net, ``w`` one wire of it between two entities."""

    def test_the_records(self):
        lay = fkp.loads(WIRED)
        self.assertEqual(lay.wirenets["alarm"], fkp.WireNet("alarm", "red"))
        self.assertEqual(lay.wirenets["grid"].colour, "copper")
        self.assertEqual(lay.wires, [fkp.Wire("alarm", "red", "c/chest0", "c/comb0.in"),
                                     fkp.Wire("ctl", "green", "c/comb0.out", "c/lamp0")])
        self.assertEqual(fkp.invariants(lay, CAT), [])

    def test_w_lines_are_canonical(self):
        # ends in natural key order, sorted by net and ends, each once
        messy = WIRED.replace("w alarm red c/chest0 c/comb0.in\nw ctl green c/comb0.out c/lamp0\n",
                              "w ctl green c/lamp0 c/comb0.out\nw alarm red c/comb0.in c/chest0\n"
                              "w alarm red c/chest0 c/comb0.in\n")
        self.assertEqual(fkp.dumps(fkp.loads(messy), CAT), WIRED)
        w = fkp.Wire("n", "red", "a/b10", "a/b9")
        self.assertEqual(w.canonical(), fkp.Wire("n", "red", "a/b9", "a/b10"))
        self.assertEqual(w.canonical().canonical(), w.canonical())
        self.assertEqual(fkp.sort_wires([w, w.canonical(), fkp.Wire("m", "green", "a/c", "a/d")]),
                         [fkp.Wire("m", "green", "a/c", "a/d"), fkp.Wire("n", "red", "a/b9", "a/b10")])

    def test_split_end(self):
        self.assertEqual(fkp.split_end("c/comb0.in"), ("c/comb0", "in"))
        self.assertEqual(fkp.split_end("c/comb0.out"), ("c/comb0", "out"))
        self.assertEqual(fkp.split_end("c/lamp0"), ("c/lamp0", None))
        self.assertEqual(fkp.split_end("c/v1.5"), ("c/v1.5", None))
        self.assertEqual(fkp.split_end("mod.in/x"), ("mod.in/x", None))

    def test_wire_invariants(self):
        self.assertIn("w alarm: c/ghost.in is not an entity of the layout",
                      problems(WIRED.replace("c/comb0.in", "c/ghost.in")))
        self.assertIn("w alarm: no wire line names alarm",
                      problems(WIRED.replace("wire alarm red\n", "")))
        self.assertIn("w alarm: a red wire on the green wire net alarm",
                      problems(WIRED.replace("wire alarm red", "wire alarm green")))


class InvariantTest(unittest.TestCase):
    def refused(self, text):
        with self.assertRaises(fkp.InvariantError) as cm:
            fkp.dumps(fkp.loads(text), CAT)
        return "\n".join(cm.exception.problems)

    def test_two_entities_on_a_tile(self):
        msg = self.refused(MINI + "e ~iron/b99 transport-belt 2,3 N net=iron\n")
        self.assertIn("~iron/b99: tile 2,3 is already gears/m0", msg)
        # a turned 3x2 boiler's far corner, behind the origin
        msg = self.refused(UNEVEN + "e ~coal/b9 transport-belt -1,-3 E net=coal\n")
        self.assertEqual(msg, "~coal/b9: tile -1,-3 is already steam/b0")
        # a turned 2x1 splitter: one of its two cells
        msg = self.refused(UNEVEN + "e ~coal/s2 splitter 9,0 W net=coal\n")
        self.assertEqual(msg, "~coal/s2: tile 9,0 is already ~coal/s1")

    def test_rails_share_a_tile(self):
        text = ("fkp 2 factory r\nbox 0,0 7,7\ncover rails rails\n"
                "e rails/a straight-rail 3,3 N\ne rails/b straight-rail 4,3 N\n")
        self.assertEqual(problems(text), "")
        self.assertIn("rails/c: tile 3,3 is already rails/a",
                      problems(text + "e rails/c small-lamp 3,3\n"))
        self.assertTrue(fkp.rails_share("straight-rail", "curved-rail-a"))
        self.assertFalse(fkp.rails_share("straight-rail", "transport-belt"))

    def test_carrier_nets(self):
        self.assertIn("~iron/b0: a transport-belt carries no net", self.refused(MINI.replace(
            "e ~iron/b0 transport-belt 0,0 E net=iron", "e ~iron/b0 transport-belt 0,0 E")))
        self.assertIn("carries two nets", self.refused(MINI.replace(
            "0,0 E net=iron", "0,0 E net=iron,gear")))

    def test_lanes(self):
        belt = "e ~iron/b0 transport-belt 0,0 E net=iron"
        for net in ("iron|gear", "iron|", "|iron", "iron+gear|", "gear+iron"):
            self.assertEqual(problems(MINI.replace(belt, belt.replace("net=iron", "net=" + net))),
                             "", net)
        self.assertIn("~iron/b0: a transport-belt has two lanes, not 3 (iron|gear|iron)",
                      self.refused(MINI.replace(belt, belt + "|gear|iron")))
        hand = "e gears/i0 fast-inserter 1,1 S net=iron"
        self.assertEqual(problems(MINI.replace(hand, hand + "+gear")), "")
        self.assertIn("gears/i0: a fast-inserter has no lanes (iron|gear): its nets are written "
                      "iron+gear", self.refused(MINI.replace(hand, hand + "|gear")))
        # a pump and a pipe have none either
        self.assertIn("~water/p0: a pump has no lanes (water|coal): its nets are written "
                      "water+coal", self.refused(UNEVEN.replace("S net=water", "S net=water|coal")))

    def test_a_machine_pump_is_no_carrier(self):
        # a pump an instance owns with no net is an end of two nets, as a machine is
        self.assertEqual(problems(UNEVEN + "e steam/p0 pump 6,-2 E\n"), "")
        self.assertIn("~water/p0: a pump carries no net",
                      problems(UNEVEN.replace("pump -4,0 S net=water", "pump -4,0 S")))

    def test_owner_must_resolve(self):
        msg = self.refused(MINI + "e ghost/b0 transport-belt 0,4 E net=iron\n"
                                  "e ~copper/b0 transport-belt 0,5 E net=iron\n"
                                  "e lonely small-lamp 3,2\n")
        self.assertIn("ghost/b0: owner ghost is not an inst or cover line", msg)
        self.assertIn("~copper/b0: owner ~copper is not a net of this factory", msg)
        self.assertIn("lonely: a key is <owner>/<local>", msg)
        # a path below an inst is that inst's; a ~owner may name a carrier's two nets
        self.assertEqual(problems(MINI + "e gears/row/l0 small-lamp 3,5\n"
                                         "e ~iron|gear/b0 transport-belt 0,6 E net=iron|gear\n"), "")

    def test_a_net_line_resolves_a_cut_pieces_owner(self):
        row = "e ~coal|iron/rb0 transport-belt 0,6 E net=iron\n"
        self.assertIn("~coal|iron/rb0: owner ~coal|iron is not a net of this factory",
                      problems(MINI + row))
        cut = fkp.loads(MINI + "net coal\n" + row)
        self.assertEqual(cut.nets, ["coal"])
        self.assertEqual(fkp.invariants(cut, CAT), [])
        self.assertIn("\nnet coal\ne gears/i0", fkp.dumps(cut, CAT))
        self.assertEqual(fkp.loads(fkp.dumps(cut, CAT)), cut)
        # with the factory's own net names the owner is strict
        self.assertIn("~coal|iron/rb0: owner ~coal|iron is not a net",
                      "\n".join(fkp.invariants(cut, CAT, nets=["iron", "gear"])))
        self.assertEqual(fkp.invariants(cut, CAT, nets=["iron", "gear", "coal"]), [])

    def test_outside_the_frame(self):
        self.assertIn("~iron/b20: tile 7,0 is outside the factory's 0,0..6,6 frame",
                      self.refused(MINI + "e ~iron/b20 transport-belt 7,0 E net=iron\n"))
        self.assertIn("~iron/b20: tile -1,3 is outside the factory's 0,0..6,6 frame",
                      self.refused(MINI + "e ~iron/b20 transport-belt -1,3 E net=iron\n"))
        # a splitter across the frame's west edge: only the cell past it
        self.assertEqual(self.refused(UNEVEN + "e ~coal/s2 splitter -4,-2 N net=coal\n"),
                         "~coal/s2: tile -5,-2 is outside the factory's -4,-3..9,6 frame")

    def test_an_unknown_prototype(self):
        self.assertIn("gears/x0: unknown prototype no-such-thing",
                      self.refused(MINI + "e gears/x0 no-such-thing 3,2\n"))

    def test_a_good_layout_writes(self):
        for text in (MINI, UNEVEN, SURFACE, WIRED, PORTS):
            self.assertEqual(fkp.invariants(fkp.loads(text), CAT), [], text.splitlines()[0])

    def test_without_a_catalog_nothing_is_checked(self):
        text = MINI + "e ~iron/b99 transport-belt 2,3 N net=iron\n"
        self.assertEqual(fkp.loads(fkp.dumps(fkp.loads(text))), fkp.loads(text))


# -- fkcore.codec's promises, on the cell record ----------------------------------------------

class BlueprintRoundTripTest(unittest.TestCase):
    def test_fkp_blueprint_fkp_is_identical(self):
        for text in (MINI, SURFACE, UNEVEN):
            bp = codec.fkp_to_blueprint(fkp.loads(text))
            back = codec.blueprint_to_fkp(bp)
            self.assertEqual(fkp.dumps(back), text)
            self.assertEqual(codec.fkp_to_blueprint(back), bp)       # deterministic

    def test_game_fields(self):
        rows, desc = codec.read_blueprint(codec.fkp_to_blueprint(fkp.loads(MINI)))
        doc = {r["src"]: r for r in rows}
        self.assertEqual(doc["~iron/u0"]["attrs"], {"net": "iron", "ug": "in"})
        self.assertIsNone(doc["power/p0"]["direction"])
        self.assertEqual(doc["gears/o0"]["direction"], 8)
        self.assertTrue(desc.startswith("fkp 2 factory mini\nbox 0,0 6,6\ninst gears"))
        # the game's own fields, for the paste
        bp = codec.fkp_to_blueprint(fkp.loads(MINI))
        ents = {e["tags"]["src"]: e for e in decode(bp)["entities"]}
        self.assertEqual(ents["~iron/u1"]["type"], "output")
        self.assertEqual(ents["gears/m0"]["recipe"], "iron-gear-wheel")
        self.assertNotIn("direction", ents["power/p0"])

    def test_the_blueprint_holds_game_positions(self):
        # the game boundary: an origin cell goes out as the game's centre (cat.centre_of)
        lay = fkp.loads(UNEVEN)
        ents = {e["tags"]["src"]: e["position"]
                for e in decode(codec.fkp_to_blueprint(lay, CAT))["entities"]}
        self.assertEqual(ents["~coal/b0"], {"x": -3.5, "y": -2.5})
        self.assertEqual(ents["power/s0"], {"x": 8.0, "y": 5.0})
        self.assertEqual(ents["steam/b0"], {"x": -1.0, "y": -1.5})
        self.assertEqual(ents["~coal/s1"], {"x": 9.5, "y": 0.0})
        self.assertEqual(ents["~water/p0"], {"x": -3.5, "y": 1.0})
        for key, e in lay.entities.items():
            x, y = CAT.centre_of(e.name, lay.xy(e), lay.dir(e))
            self.assertEqual(ents[key], {"x": x, "y": y}, key)

    def test_pole_wires_are_derived_and_written(self):
        rows = [{"src": f"power/p{k}", "name": "medium-electric-pole", "x": x, "y": 0.5,
                 "direction": None, "attrs": {}} for k, x in enumerate((0.5, 8.5, 16.5, 40.5))]
        self.assertEqual(codec.pole_wires(rows, CAT), [(0, 1), (1, 2)])   # 40.5 is out of reach
        bp = codec.blueprint(rows, wires=codec.pole_wires(rows, CAT))
        self.assertEqual(decode(bp)["wires"], [[1, 5, 2, 5], [2, 5, 3, 5]])
        # the wires are derived: a .fkp round trip through a wired blueprint is still identical
        lay = fkp.loads(MINI)
        self.assertEqual(fkp.dumps(codec.blueprint_to_fkp(codec.fkp_to_blueprint(lay, CAT))), MINI)

    def test_composed_rows_round_trip(self):
        s = surface_with()
        rows, _desc = codec.read_blueprint(codec.blueprint(s.rows()))
        self.assertEqual(rows, s.rows())


class GameSettingsTest(unittest.TestCase):
    """``config`` and ``wire`` (a Literal's settings) are written as the game's own fields."""

    def test_written_as_game_fields_and_read_back(self):
        lay = fkp.loads(CIRCUIT)
        self.assertEqual(fkp.dumps(lay, CAT), CIRCUIT)
        bp = codec.fkp_to_blueprint(lay, CAT)
        doc = decode(bp)
        ents = {e["tags"]["src"]: e for e in doc["entities"]}
        self.assertEqual(ents["c/chest0"]["bar"], 3)
        self.assertEqual(ents["c/ins0"]["control_behavior"]["circuit_condition"]["constant"], 5)
        self.assertEqual(ents["c/ins0"]["tags"], {"src": "c/ins0", "net": "c/hand0"})
        self.assertEqual(doc["wires"], [[1, 1, 2, 1], [2, 1, 3, 1], [2, 2, 3, 2], [3, 2, 4, 2]])
        self.assertEqual(fkp.dumps(codec.blueprint_to_fkp(bp)), CIRCUIT)
        self.assertEqual(codec.fkp_to_blueprint(codec.blueprint_to_fkp(bp), CAT), bp)

    def test_wires_read_canonical_whichever_way_round(self):
        doc = decode(codec.fkp_to_blueprint(fkp.loads(CIRCUIT)))
        doc["wires"] = [[b, cb, a, ca] for a, ca, b, cb in reversed(doc["wires"])] + doc["wires"]
        self.assertEqual(fkp.dumps(codec.blueprint_to_fkp(encode(doc))), CIRCUIT)

    def test_a_self_wire_and_a_wire_out_of_the_rows(self):
        rows = [{"src": "d/comb0", "name": "decider-combinator", "x": 0.5, "y": 1,
                 "direction": 0, "attrs": {"wire": "3,comb0,1;1,lamp9,1"}}]
        bp = codec.blueprint(rows)
        self.assertEqual(decode(bp)["wires"], [[1, 1, 1, 3]])       # lamp9 is not in it
        self.assertEqual(codec.read_blueprint(bp)[0][0]["attrs"], {"wire": "1,comb0,3"})

    def test_a_config_the_codec_cannot_write(self):
        for attrs in ({"config": '{"position":{"x":0,"y":0}}'},
                      {"recipe": "iron-gear-wheel", "config": '{"recipe":"inserter"}'},
                      {"config": "[1]"}, {"config": "{bar: 3}"}, {"wire": "red,x"}):
            row = {"src": "a/m0", "name": "assembling-machine-1", "x": 1.5, "y": 1.5,
                   "direction": None, "attrs": attrs}
            with self.assertRaises(codec.CodecError, msg=attrs):
                codec.blueprint([row])

    def test_a_request_count_is_clamped_to_its_max_count(self):
        # A3 (2.0.4): the game refuses a request filter whose count > max_count, so a hand-written
        # config is clamped; a filter without max_count is left alone
        fields = {"request_filters": {"sections": [{"index": 1, "filters": [
            {"index": 1, "name": "iron-plate", "quality": "normal", "comparator": "=",
             "count": 12, "max_count": 10},
            {"index": 2, "name": "copper-plate", "quality": "normal", "comparator": "=",
             "count": 12}]}]}}
        row = {"src": "a/c0", "name": "requester-chest", "x": 0.5, "y": 0.5,
               "direction": None, "attrs": {"config": codec.config_text(fields)}}
        got = codec.entity_json(row, 1)["request_filters"]["sections"][0]["filters"]
        self.assertEqual([(f["count"], f.get("max_count")) for f in got], [(10, 10), (12, None)])

    def test_entity_json_and_wire_list_are_what_blueprint_writes(self):
        # the same rows, settings and wires either way: the pieces apply sends as single ghosts
        fac = fkp.loads("fkp 2 factory mall\nbox 0,0 5,1\nwire w red\nw w red a/c0 ~n/i0\n"
                        "e a/c0 iron-chest 0,0\n"
                        "e ~n/i0 inserter 1,0 E net=n if=iron-plate<5\n")
        s = compose.compose(fkp.loads("fkp 2 surface nauvis\nplot mall origin 10,10 rot 0 box 0,0 5,1\n"),
                            {"mall": fac}, CAT)
        rows = s.rows() + [
            {"src": "power/p0", "name": "small-electric-pole", "x": 0.5, "y": 5.5,
             "direction": None, "attrs": {}},
            {"src": "power/p1", "name": "small-electric-pole", "x": 5.5, "y": 5.5,
             "direction": None, "attrs": {}}]
        wires = codec.pole_wires(rows, CAT)
        links = codec.links_of(rows, s.wires)
        self.assertEqual(wires, [(2, 3)])
        self.assertEqual(links, [(0, 1, 1, 1)])
        doc = decode(codec.blueprint(rows, wires=wires, links=links))
        self.assertEqual(doc["entities"],
                         [codec.entity_json(row, i + 1) for i, row in enumerate(rows)])
        self.assertEqual(codec.wire_list(rows, wires, links), [[3, 5, 4, 5], [1, 1, 2, 1]])
        self.assertEqual(doc["wires"], codec.wire_list(rows, wires, links))

    def test_wires_resolve_on_a_turned_plot(self):
        lay = fkp.loads("fkp 2 surface s\nplot circuit origin 10,0 rot 1 box 0,0 3,0\n")
        s = compose.compose(lay, {"circuit": fkp.loads(CIRCUIT)}, CAT)
        self.assertEqual(s.problems, [])
        rows = s.rows()
        doc = decode(codec.blueprint(rows))
        src = {e["entity_number"]: e["tags"]["src"][len("s:circuit/c/"):] for e in doc["entities"]}
        self.assertEqual([(src[a], ca, src[b], cb) for a, ca, b, cb in doc["wires"]],
                         [("chest0", 1, "ins0", 1), ("ins0", 1, "ins1", 1), ("ins0", 2, "ins1", 2),
                          ("ins1", 2, "lamp0", 2)])
        self.assertEqual(codec.read_blueprint(codec.blueprint(rows))[0], rows)


# -- fkcore.compose's promises, on the cell record --------------------------------------------

class ComposeTest(unittest.TestCase):
    def test_keys_and_plots(self):
        s = surface_with()
        self.assertEqual(s.problems, [])
        self.assertEqual(len(s.entities), 2 * 19 + 1)
        e = s.entities["nauvis:mini/gears/m0"]
        self.assertEqual((e.x, e.y, e.plot), (11, 3, "mini"))
        self.assertIn("nauvis:robots/r0", s.entities)

    def test_rotation(self):
        s = surface_with()
        # rot 1: the frame's top row (iron belt, flowing east) becomes its right column, flowing
        # south; the frame's top-left corner lands on the right, and the plot origin stays put.
        b0 = s.entities["nauvis:turned/~iron/b0"]
        self.assertEqual((b0.x, b0.y, b0.dir), (26, 0, 8))
        s0 = s.entities["nauvis:turned/~gear/s0"]
        self.assertEqual((s0.x, s0.y, s0.dir), (20, 5, 8))         # a 1x2 splitter turns 2x1
        self.assertEqual(s0.tiles, ((20, 5), (21, 5)))
        turned = [t for k, e in s.entities.items() if k.startswith("nauvis:turned/")
                  for t in e.tiles]
        self.assertEqual((min(t[0] for t in turned), min(t[1] for t in turned)), (20, 0))
        self.assertEqual((max(t[0] for t in turned), max(t[1] for t in turned)), (26, 6))

    def test_four_turns_are_the_identity(self):
        for text in (MINI, UNEVEN):
            lay = fkp.loads(text)
            for key, e in lay.entities.items():
                cell, d = lay.xy(e), lay.dir(e)
                for _ in range(4):                   # a quarter turn about cell (0, 0), four times
                    cell, d = compose.place_piece(CAT, e.name, cell, d, Transform(0, 0, 1))
                self.assertEqual(CAT.cells(e.name, cell, d), lay.cells(CAT, e), key)
                self.assertEqual(cell, lay.xy(e), key)

    def test_every_rotation_keeps_footprints_in_the_plot(self):
        for rot in range(4):
            # the origin that puts the 7x7 area's box on 3,-4..9,2 at this turn
            low = Transform(0, 0, rot).box((0, 0, 6, 6))
            o = fkp.Plot("mini", 3 - low[0], -4 - low[1], rot, (0, 0, 6, 6))
            self.assertEqual(o.box(), (3, -4, 9, 2), rot)
            text = f"fkp 2 surface s\nplot mini origin {o.x},{o.y} rot {rot} box 0,0 6,6\n"
            s = compose.compose(fkp.loads(text), {"mini": fkp.loads(MINI)}, CAT)
            self.assertEqual(s.problems, [], rot)
            # 2 machines x 9 + 4 inserters + 1 pole + 9 belts + 2 undergrounds + a 2-tile splitter
            self.assertEqual(len(s.tiles), 36, rot)

    def test_overlapping_plots_are_refused(self):
        s = surface_with(SURFACE.replace("plot turned origin 26,0", "plot turned origin 21,3"))
        self.assertIn("plots mini and turned overlap", s.problems)
        self.assertTrue(any("is already nauvis:mini/" in p for p in s.problems))
        # plots that touch share no cell: mini's last column is 16
        s = surface_with(SURFACE.replace("plot turned origin 26,0", "plot turned origin 23,0"))
        self.assertEqual(s.problems, [])

    def test_plot_problems(self):
        s = surface_with(SURFACE.replace("box 0,0 6,6\nplot turned", "box 0,0 5,6\nplot turned")
                         + "e robots/r1 roboport 12,4\n")
        self.assertIn("plot mini: the factory (its frame 0,0..6,6) does not fit the plot's area "
                      "0,0..5,6", s.problems)
        self.assertIn("nauvis:robots/r1: shared infrastructure inside plot mini", s.problems)
        s = surface_with(factories={"mini": fkp.loads(MINI)})
        self.assertIn("plot turned: no factory layout called turned", s.problems)

    def test_whose(self):
        s = surface_with()
        self.assertEqual(s.whose(11, 3), ("entity", {"key": "nauvis:mini/gears/m0",
                                                     "name": "assembling-machine-1", "net": None,
                                                     "plot": "mini"}))
        self.assertEqual(s.whose(10, 0)[1]["net"], "iron")
        self.assertEqual(s.whose(16, 3), ("plot", {"plot": "mini"}))
        self.assertEqual(s.whose(-8, 2), ("claim", {"key": "nauvis:claim/boom-test",
                                                    "reason": "explosives trial"}))
        self.assertEqual(s.whose(3, 5), ("mark", {"key": "nauvis:mark/Rory_618@4512000"}))
        self.assertEqual(s.whose(50, 50), ("sanctioned", {}))
        # a claim and a plot hold their first and last cells, and nothing past them
        self.assertEqual(s.whose(-10, 0)[0], "claim")
        self.assertEqual(s.whose(-6, 4)[0], "claim")
        self.assertEqual(s.whose(-5, 4), ("sanctioned", {}))
        self.assertEqual(s.whose(-6, 5), ("sanctioned", {}))
        self.assertEqual(s.whose(-1, 0), ("sanctioned", {}))
        self.assertEqual(s.whose(17, 3), ("sanctioned", {}))

    def test_render(self):
        s = surface_with()
        art = compose.render(s, CAT, (10, 0, 16, 6))
        self.assertEqual(art.splitlines(), [
            ">>uU>>v",
            ".i.+i..",
            "AAAAAA.",
            "AAAAAA.",
            "AAAAAA.",
            ".i..iS.",
            ".>>>>S.",
        ])


if __name__ == "__main__":
    unittest.main()
