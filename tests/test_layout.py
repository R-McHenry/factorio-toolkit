"""The layout record, its canonical text, its invariants, the blueprint codec and whole-layout
operations (SPEC part 13: L1-L4, I1; part 2: G17-G19; part 10: B4) through fk.layout.

Layouts are built directly with ``Layout.entity`` or read from inline ``.fkp`` text; the stored
corpus layouts (``corpus/*/*.fkp``) are read, never written. No build, no game.
"""
import glob
import os
import tempfile
import unittest

from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.geom import Node, cells as C, boundary
from fk.layout import (Layout, Entity, InstRec, WireRec, loads, dumps, load, save, invariants,
                       InvariantError)
from fk.layout import blueprint as BP
from fk.layout import ops
from fk.layout import text as T
from fk.report import Misuse
from tests._marks import xfail

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = sorted(glob.glob(os.path.join(ROOT, "corpus", "*", "*.fkp")))
ASM, FURNACE, BELT, UG = "assembling-machine-1", "stone-furnace", "transport-belt", "underground-belt"


def lay(*rows, insts=(), nets=(), covers=(), wires=(), name="t"):
    """A layout from (key, name, x, y[, d[, attrs]]) rows."""
    base = Layout(name=name, node=Node(name), insts={r.path: r for r in insts},
                  nets=tuple(nets), covers=tuple(covers), wires=tuple(wires))
    ents = []
    for r in rows:
        key, ename, x, y = r[:4]
        d = r[4] if len(r) > 4 else None
        attrs = r[5] if len(r) > 5 else {}
        ents.append(base.entity(key, ename, x, y, d, attrs))
    return base.with_entities(add=ents)


def sample():
    """A small layout touching every record: instances, nets, a cover, wires, attributes."""
    return lay(
        ("mall/m/1", ASM, 0, 0, C.N, {"recipe": "iron-gear-wheel"}),
        ("mall/m/2", "inserter", 2, 0, C.E),
        ("mall/m/10", FURNACE, 5, 5),
        ("~iron/1", BELT, 3, 0, C.S, {"net": "iron"}),
        ("~iron/2", UG, 3, 1, C.S, {"net": "iron", "ug": "in"}),
        ("~iron/3", UG, 3, 4, C.S, {"net": "iron", "ug": "out"}),
        ("~iron|copper/1", BELT, 6, 0, C.W, {"net": "iron|copper", "own": "player"}),
        ("~water/1", "pipe", 8, 8, None, {"net": "water"}),
        ("+power/1", "small-electric-pole", 0, 3),
        ("+power/2", "small-electric-pole", 6, 3),
        insts=(InstRec("mall", "module", 0, 0, 0, (-2, -2, 9, 9)),
               InstRec("mall/m", "literal", 0, 0, 0)),
        nets=("iron", "copper", "water"), covers=("power",),
        wires=(WireRec("1", "copper", "+power/2", "+power/1"),))


def findings(layout):
    return invariants(layout, CAT)


class Record(unittest.TestCase):

    def test_L1_a_layout_lists_each_entity_with_key_name_cell_direction_attrs(self):
        """L1: one entity a line: key, name, origin cell, direction, attributes."""
        L = sample()
        e = L.entities["mall/m/1"]
        self.assertEqual((e.key, e.name, L.xy(e), L.dir(e)), ("mall/m/1", ASM, (0, 0), C.N))
        self.assertEqual(e.attr("recipe"), "iron-gear-wheel")
        text = dumps(L)
        self.assertIn("e mall/m/1 assembling-machine-1 0,0 recipe=iron-gear-wheel\n", text)
        self.assertIn("e ~iron/2 underground-belt 3,1 S net=iron ug=in\n", text)
        self.assertEqual(sum(1 for line in text.splitlines() if line.startswith("e ")),
                         len(L.entities))

    def test_L2_a_key_is_owner_slash_local(self):
        """L2: a key is <owner>/<local>; the owner an instance path, a net or a cover."""
        L = sample()
        self.assertEqual(L.entities["mall/m/10"].owner, "mall/m")
        self.assertEqual(L.entities["~iron|copper/1"].owner, "~iron|copper")
        self.assertEqual(L.entities["+power/2"].owner, "+power")
        self.assertEqual([e.key for e in L.route_of("copper")], ["~iron|copper/1"])
        self.assertEqual([e.key for e in L.owned("+power")], ["+power/1", "+power/2"])

    def test_L1_cells_through_the_catalog(self):
        """L1 G12: an entity's cells follow from its origin cell, size and direction."""
        L = sample()
        self.assertEqual(L.cells(CAT, L.entities["mall/m/10"]), {(4, 4), (5, 4), (4, 5), (5, 5)})
        self.assertIs(L.at(CAT, (1, 1)), L.entities["mall/m/1"])
        self.assertIsNone(L.at(CAT, (5, 0)))
        self.assertEqual(L.box(CAT), (-1, -1, 8, 8))

    @xfail("G23: Layout.at rounds a fractional cell with int() and answers the entity there "
           "(fk/layout/record.py:Layout.at)")
    def test_G23_looking_up_a_fractional_cell_raises(self):
        """G23: a fraction given where a cell is expected is an error, never rounded."""
        with self.assertRaises(ValueError):
            sample().at(CAT, (1.5, 1.9))

    def test_L1_changes_return_a_new_layout(self):
        """L1: with_entities returns a new layout; the old one is as it was."""
        L = sample()
        M = L.with_entities(remove=("mall/m/2",))
        self.assertIn("mall/m/2", L.entities)
        self.assertNotIn("mall/m/2", M.entities)


class Text(unittest.TestCase):

    def test_L3_canonical_text_round_trips(self):
        """L3: loading and saving canonical text gives the same text."""
        t = dumps(sample())
        self.assertEqual(dumps(loads(t)), t)
        self.assertTrue(t.startswith("fkp 3 t\n"))

    def test_L3_the_stored_corpus_layouts_round_trip(self):
        """L3: every stored corpus layout is canonical: load then save gives it back."""
        self.assertTrue(CORPUS)
        for path in CORPUS:
            with open(path, encoding="utf-8") as f:
                t = f.read()
            self.assertEqual(dumps(loads(t)), t, path)

    def test_L3_one_canonical_form_whatever_the_order_and_comments(self):
        """L3: lines in any order, comments and blank lines give one canonical text."""
        a = ("fkp 3 x\n"
             "# a comment\n"
             "e a/10 pipe 1,0 net=w\n"
             "cover power\n"
             "\n"
             "e a/2 pipe 0,0 net=w   # trailing\n"
             "net w\n"
             "inst a module origin 0,0 rot 0 box 0,0,3,3\n")
        want = ("fkp 3 x\n"
                "inst a module origin 0,0 rot 0 box 0,0,3,3\n"
                "net w\n"
                "cover power\n"
                "e a/2 pipe 0,0 net=w\n"
                "e a/10 pipe 1,0 net=w\n")
        self.assertEqual(dumps(loads(a)), want)

    def test_L3_quoted_values_round_trip(self):
        """L3: a value with a space, a quote or # is quoted and reads back the same."""
        L = lay(("a/1", "constant-combinator", 0, 0, None,
                 {"note": "two words # not a comment", "q": "it's", "e": ""}),
                insts=(InstRec("a", "module", 0, 0),))
        t = dumps(L)
        back = loads(t)
        self.assertEqual(dict(back.entities["a/1"].attrs),
                         {"note": "two words # not a comment", "q": "it's", "e": ""})
        self.assertEqual(dumps(back), t)

    def test_L3_save_and_load_a_file(self):
        """L3: save writes the canonical text; load reads it back unchanged."""
        L = sample()
        with tempfile.TemporaryDirectory() as d:
            p = save(L, os.path.join(d, "x.fkp"), CAT)
            with open(p, encoding="utf-8") as f:
                self.assertEqual(f.read(), dumps(L))
            self.assertEqual(dumps(load(p)), dumps(L))

    def test_L3_an_instance_area_box_or_shape_round_trips(self):
        """L3 G25: an instance's area, a box or a shape about its origin, is written and read back."""
        t = ("fkp 3 x\n"
             "inst a module origin 5,5 rot 1 box -2,-1,3,4\n"
             "inst b module origin 0,9 rot 0 shape 0,0 4,0 0,4\n")
        L = loads(t)
        self.assertEqual(L.insts["a"].area, (-2, -1, 3, 4))
        self.assertEqual(L.insts["b"].area, ((0, 0), (4, 0), (0, 4)))
        self.assertEqual(dumps(L), t)

    def test_G18_an_entity_line_reads_and_writes_back(self):
        """G18: an entity line (a seed, a Literal's line) is an origin cell and a direction."""
        node = Node("lit")
        label, e = T.parse_entity_line("arm: inserter 3,-4 E net=iron", node)
        self.assertEqual(label, "arm")
        self.assertEqual((e.name, e.piece.xy(node), e.piece.dir(node)), ("inserter", (3, -4), C.E))
        L = Layout(name="lit", node=node)
        self.assertEqual(T.entity_line(L, e, key=False, label="arm"), "arm: inserter 3,-4 E net=iron")
        got = T.parse_entity_list("# list\ninserter 0,0\n\nb: pipe 1,1 net=w\n", node)
        self.assertEqual([e.key for _, e in got], ["1", "b"])


class LinesThatDoNotParse(unittest.TestCase):

    def test_I1_a_line_that_does_not_parse_is_refused_with_its_line(self):
        """I1: a line that does not parse is refused, naming the line."""
        bad = {
            "e a/1 pipe 1.5,2\n": "whole number",          # G23: a fraction, never rounded
            "e a/1 pipe 1,2,3\n": "x,y",
            "e a/1 pipe\n": "",
            "bogus a b\n": "unknown line",
            "e a/1 pipe 0,0 net\n": "key=value",
            "e a/1 pipe 0,0 net=a net=b\n": "twice",
            "inst a module origin 0,0\n": "inst",
            "inst a module origin 0,0 rot 0 box 3,0,1,0\n": "area",
            "inst a module origin 0,0 rot 0 shape 0,0 1,0\n": "shape",
            "w n blue a/1 a/2\n": "red|green|copper",
            "e a/1 pipe 0,0 'unclosed\n": "",
        }
        for line, says in bad.items():
            with self.assertRaises(T.FkpError, msg=line) as cm:
                loads("fkp 3 x\n" + line, path="f.fkp")
            self.assertIn("f.fkp:2", str(cm.exception), line)
            self.assertIn(says, str(cm.exception), line)

    def test_I1_a_header_that_is_not_fkp_3_is_refused(self):
        """I1: the first line must be fkp 3 <name>; an empty text has none."""
        for t in ("", "fkp 2 x\n", "layout x\n", "fkp 3 a b\n"):
            with self.assertRaises(T.FkpError, msg=t):
                loads(t)

    def test_I1_a_duplicate_key_in_the_text_is_refused(self):
        """I1: a text that gives a key twice is refused at its line."""
        with self.assertRaises(T.FkpError) as cm:
            loads("fkp 3 x\ne a/1 pipe 0,0\ne a/1 pipe 1,0\n", path="f.fkp")
        self.assertIn("f.fkp:3", str(cm.exception))
        self.assertIn("duplicate key", str(cm.exception))


class Invariants(unittest.TestCase):

    def assertRefused(self, L, where, says):
        got = findings(L)
        self.assertTrue(got, "no finding")
        self.assertTrue(all(f.code == "malformed" for f in got))
        self.assertTrue(any(f.where == where and says in f.msg for f in got),
                        [(f.where, f.msg) for f in got])
        with self.assertRaises(InvariantError):
            dumps(L, CAT)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.fkp")
            with self.assertRaises(InvariantError):
                save(L, p, CAT)
            self.assertFalse(os.path.exists(p))

    def test_I1_a_good_layout_breaks_nothing_and_is_written(self):
        """I1: a layout that keeps every invariant is written."""
        self.assertEqual(findings(sample()), ())
        self.assertEqual(dumps(sample(), CAT), dumps(sample()))

    def test_I1_two_entities_on_one_cell(self):
        """I1: two entities on one cell are refused."""
        L = lay(("a/1", ASM, 0, 0), ("a/2", "wooden-chest", 1, 1),
                insts=(InstRec("a", "module", 0, 0),))
        self.assertRefused(L, "a/2", "cell 1,1 is already a/1")

    def test_I1_an_entity_outside_its_modules_area(self):
        """I1: an entity outside its module's area, placed by the instance's origin and turn."""
        inst = InstRec("m", "module", 10, 0, 0, (0, 0, 1, 1))
        self.assertEqual(findings(lay(("m/1", "wooden-chest", 11, 1), insts=(inst,))), ())
        self.assertRefused(lay(("m/1", "wooden-chest", 12, 0), insts=(inst,)),
                           "m/1", "outside the area of m")
        # turned once about (10, 0): the area's cells are columns 9..10, rows 0..1
        turned = InstRec("m", "module", 10, 0, 1, (0, 0, 1, 1))
        self.assertEqual(findings(lay(("m/1", "wooden-chest", 9, 1), insts=(turned,))), ())
        self.assertRefused(lay(("m/1", "wooden-chest", 11, 1), insts=(turned,)),
                           "m/1", "outside the area of m")
        # an entity whose footprint reaches past the area
        self.assertRefused(lay(("m/1", ASM, 11, 1), insts=(inst,)), "m/1", "outside the area")

    def test_I1_a_key_whose_owner_does_not_resolve(self):
        """I1: an instance, net, cover or wire owner the layout does not name."""
        self.assertRefused(lay(("ghost/1", "wooden-chest", 0, 0)), "ghost/1", "not an instance")
        self.assertRefused(lay(("~iron/1", BELT, 0, 0, None, {"net": "iron"})),
                           "~iron/1", "not a net")
        self.assertRefused(lay(("~iron|gold/1", BELT, 0, 0, None, {"net": "iron|gold"}),
                               nets=("iron",)), "~iron|gold/1", "gold is not a net")
        self.assertRefused(lay(("+power/1", "small-electric-pole", 0, 0)),
                           "+power/1", "not a cover")
        self.assertRefused(lay(("=w1/1", "small-electric-pole", 0, 0)), "=w1/1", "no w row")

    def test_I1_a_duplicate_key(self):
        """I1: a key held twice (the table's key not its entity's own) is refused."""
        L = lay(("a/1", "wooden-chest", 0, 0), insts=(InstRec("a", "module", 0, 0),))
        e = L.entities["a/1"]
        dup = L._replace(entities={"a/1": e, "a/2": Entity("a/1", e.name, L.node.piece(5, 5),
                                                             e.attrs)})
        self.assertRefused(dup, "a/2", "a key is given once")

    def test_I1_a_carrier_with_no_net_or_two_nets(self):
        """I1: a carrier with no net, two nets on one lane, or lanes it does not have."""
        nets = ("iron", "copper")
        self.assertRefused(lay(("~iron/1", BELT, 0, 0), nets=nets), "~iron/1", "carries no net")
        self.assertRefused(lay(("~iron/1", BELT, 0, 0, None, {"net": "iron+copper"}), nets=nets),
                           "~iron/1", "two nets on one lane")
        self.assertRefused(lay(("~iron/1", BELT, 0, 0, None, {"net": "iron,copper"}), nets=nets),
                           "~iron/1", "two nets")
        self.assertRefused(lay(("~iron/1", "pipe", 0, 0, None, {"net": "iron|copper"}),
                               nets=nets), "~iron/1", "no lanes")
        self.assertRefused(lay(("~iron/1", BELT, 0, 0, None, {"net": "a|b|c"}), nets=nets),
                           "~iron/1", "two lanes")
        # a belt with one net per lane is fine
        self.assertEqual(findings(lay(("~iron|copper/1", BELT, 0, 0, None,
                                       {"net": "iron|copper"}), nets=nets)), ())

    def test_I1_an_entity_with_no_text_form(self):
        """I1: an unknown name, a key with no owner, a piece in another system are refused."""
        self.assertRefused(lay(("a/1", "no-such-thing", 0, 0),
                               insts=(InstRec("a", "module", 0, 0),)), "a/1", "unknown entity")
        self.assertRefused(lay(("loose", "wooden-chest", 0, 0)), "loose", "<owner>/<local>")
        L = lay(insts=(InstRec("a", "module", 0, 0),))
        stray = Entity("a/1", "wooden-chest", Node("other").piece(0, 0))
        self.assertRefused(L._replace(entities={"a/1": stray}), "a/1", "not the layout's")

    @xfail("L3 I1: an attribute value holding a newline passes the invariants and is written "
           "single-quoted across two lines, which loads refuses (fk/layout/text.py:_quote, "
           "fk/layout/invariants.py:invariants)")
    def test_L3_I1_what_the_writer_writes_loads_back(self):
        """L3 I1: the writer either refuses a value it cannot write on one line or the text loads."""
        L = lay(("a/1", "wooden-chest", 0, 0, None, {"note": "two\nlines"}),
                insts=(InstRec("a", "module", 0, 0),))
        try:
            t = dumps(L, CAT)
        except InvariantError:
            return
        self.assertEqual(dumps(loads(t)), t)

    @xfail("G23: an instance row's fractional origin is written through int() and rounded "
           "(fk/layout/text.py:record_lines); no invariant refuses it")
    def test_G23_a_fraction_in_an_instance_row_is_refused(self):
        """G23: a fraction where a cell is expected is an error; the writer never rounds it."""
        L = lay(insts=(InstRec("a", "module", 0.5, 0),))
        with self.assertRaises(ValueError):
            dumps(L, CAT)

    def test_I1_only_the_writer_refuses(self):
        """I1: text without a catalog is written as it is; the writer with one refuses."""
        L = lay(("a/1", ASM, 0, 0), ("a/2", ASM, 1, 0), insts=(InstRec("a", "module", 0, 0),))
        self.assertIn("e a/2", dumps(L))
        with self.assertRaises(InvariantError) as cm:
            dumps(L, CAT)
        self.assertTrue(cm.exception.findings)


class Blueprint(unittest.TestCase):

    def round(self, L):
        return BP.from_blueprint(BP.encode(BP.to_blueprint(L, CAT)), CAT)

    def test_L4_layout_to_blueprint_to_layout_is_unchanged(self):
        """L4: a layout converts to a blueprint string and back without change."""
        L = sample()
        self.assertEqual(dumps(self.round(L)), dumps(L))
        self.assertEqual(dumps(BP.from_blueprint(BP.to_blueprint(L, CAT), CAT)), dumps(L))

    def test_L4_every_direction_and_size_round_trips(self):
        """L4 G7: entities of each size in each direction come back to their cells."""
        rows = []
        n = 0
        for ename in (ASM, FURNACE, "pump", "splitter", "boiler", "steam-engine", "inserter"):
            for d in (C.N, C.E, C.S, C.W):
                n += 1
                rows.append((f"a/{n}", ename, n * 10, 0, d))
        L = lay(*rows, insts=(InstRec("a", "module", 0, 0),))
        self.assertEqual(dumps(self.round(L)), dumps(L))

    def test_L4_the_stored_corpus_layouts_round_trip(self):
        """L4: every stored corpus layout converts to a blueprint and back unchanged."""
        for path in CORPUS:
            with open(path, encoding="utf-8") as f:
                t = f.read()
            self.assertEqual(dumps(self.round(loads(t))), t, path)

    def test_L4_the_codec_is_deterministic(self):
        """L4: one layout gives one blueprint string."""
        self.assertEqual(BP.encode(BP.to_blueprint(sample(), CAT)),
                         BP.encode(BP.to_blueprint(sample(), CAT)))
        self.assertEqual(BP.decode(BP.encode({"blueprint": {"a": 1}})), {"blueprint": {"a": 1}})
        with self.assertRaises(BP.CodecError):
            BP.decode("not a blueprint")

    def test_G19_blueprint_tile_x_y_is_cell_x_y_and_tile_0_0_the_origin(self):
        """G19: positions cross through the game boundary, with no offset and no flip."""
        L = lay(("a/1", BELT, 0, 0, C.E), ("a/2", ASM, 5, -3), ("a/3", FURNACE, 0, 10),
                insts=(InstRec("a", "module", 0, 0),))
        bp = BP.to_blueprint(L, CAT)["blueprint"]
        pos = {e["tags"]["src"]: (e["position"]["x"], e["position"]["y"]) for e in bp["entities"]}
        self.assertEqual(pos["a/1"], (0.5, 0.5))
        self.assertEqual(pos["a/2"], (5.5, -2.5))
        self.assertEqual(pos["a/3"], (0.0, 10.0))
        for k, e in L.entities.items():
            self.assertEqual(pos[k], boundary.to_game(L.xy(e), CAT.size(e.name), L.dir(e)))

    def test_G19_a_games_own_blueprint_reads_with_tile_0_0_as_origin(self):
        """G19: a blueprint without the layout's records reads by its positions alone."""
        bp = {"blueprint": {"item": "blueprint", "entities": [
            {"entity_number": 1, "name": BELT, "position": {"x": 0.5, "y": 0.5}, "direction": 4},
            {"entity_number": 2, "name": ASM, "position": {"x": 3.5, "y": 1.5},
             "recipe": "iron-gear-wheel"},
            {"entity_number": 3, "name": FURNACE, "position": {"x": -2.0, "y": 0.0}}]}}
        L = BP.from_blueprint(bp, CAT, owner="lit")
        self.assertEqual({k: (L.xy(e), L.dir(e)) for k, e in L.entities.items()},
                         {"lit/1": ((0, 0), 4), "lit/2": ((3, 1), None), "lit/3": ((-2, 0), None)})
        self.assertEqual(L.entities["lit/2"].attr("recipe"), "iron-gear-wheel")

    def test_G19_G23_a_position_an_entity_cannot_stand_at_is_refused(self):
        """G19 G23: a blueprint position off an entity's centres is refused, never rounded."""
        bp = {"blueprint": {"entities": [
            {"entity_number": 1, "name": ASM, "position": {"x": 1.0, "y": 1.0}}]}}
        with self.assertRaises(BP.CodecError):
            BP.from_blueprint(bp, CAT)

    def test_L4_wires_round_trip(self):
        """L4: circuit and copper wires come back as the same w rows."""
        L = lay(("a/1", "constant-combinator", 0, 0), ("a/2", "small-electric-pole", 3, 0),
                ("a/3", "small-electric-pole", 6, 0),
                insts=(InstRec("a", "module", 0, 0),),
                wires=(WireRec("sig", "red", "a/1", "a/2"), WireRec("1", "copper", "a/3", "a/2")))
        bp = BP.to_blueprint(L, CAT)["blueprint"]
        self.assertEqual(sorted(map(tuple, bp["wires"])), [(1, 1, 2, 1), (2, 5, 3, 5)])
        self.assertEqual(dumps(self.round(L)), dumps(L))


class Ops(unittest.TestCase):

    def piece(self):
        return lay(("p/1", ASM, 1, 0, C.E), ("p/2", "inserter", 0, 2, C.N),
                   ("p/3", "wooden-chest", -2, 0), ("~iron/1", BELT, 2, 2, C.S, {"net": "iron"}),
                   insts=(InstRec("p", "module", 0, 0, 0, (-2, -2, 4, 4)),), nets=("iron",),
                   name="piece")

    def test_G17_G18_paste_turns_cells_about_the_origin_and_adds_to_direction(self):
        """G17 G18: pasting at @(X, Y, rot r) puts cell (0, 0) on (X, Y) and turns about it."""
        into = Layout(name="w", node=Node("w"))
        got = ops.paste(into, self.piece(), 10, 20, 1)
        want = {"p/1": ((10, 21), C.S), "p/2": ((8, 20), C.E), "p/3": ((10, 18), C.E),
                "~iron/1": ((8, 22), C.W)}
        self.assertEqual({k: (got.xy(e), got.dir(e)) for k, e in got.entities.items()}, want)
        r = got.insts["p"]
        self.assertEqual((r.x, r.y, r.rot, r.area), (10, 20, 1, (-2, -2, 4, 4)))
        self.assertEqual(findings(got._replace(nets=("iron",))), ())

    def test_G17_paste_at_every_turn_matches_the_transform(self):
        """G17 G9: the pasted cell is (X, Y) plus the cell turned r quarters."""
        src = self.piece()
        for r in range(4):
            got = ops.paste(Layout(name="w", node=Node("w")), src, -3, 7, r)
            for k, e in src.entities.items():
                x, y = src.xy(e)
                tx, ty = C.turn(x, y, r)
                self.assertEqual(got.xy(got.entities[k]), (tx - 3, ty + 7), (k, r))
                d = src.dir(e)
                self.assertEqual(got.dir(got.entities[k]),
                                 None if d is None and r == 0 else C.turn_dir(d, r))

    def test_G17_paste_with_a_prefix_and_refusing_a_key_twice(self):
        """G17: a prefix puts every path of the pasted layout under it; a key twice is Misuse."""
        src = self.piece()
        into = Layout(name="w", node=Node("w"))
        got = ops.paste(into, src, 0, 0, 0, prefix="left")
        self.assertEqual(sorted(got.entities),
                         ["left/p/1", "left/p/2", "left/p/3", "~left/iron/1"])
        self.assertEqual(got.entities["~left/iron/1"].attr("net"), "left/iron")
        self.assertEqual(got.nets, ("left/iron",))
        self.assertEqual(list(got.insts), ["left/p"])
        with self.assertRaises(Misuse):
            ops.paste(got, src, 0, 0, 0, prefix="left")
        self.assertEqual(into.entities, {})                 # the arguments are unchanged

    def test_G26_four_turns_give_the_layout_back(self):
        """G26: a layout turned four quarter turns about its origin is the same layout."""
        src = self.piece()
        t = src
        for _ in range(4):
            t = ops.turned(t, 1)
        self.assertEqual(dumps(t), dumps(src))
        self.assertEqual(dumps(ops.turned(ops.turned(src, 1), 3)), dumps(src))
        self.assertNotEqual(dumps(ops.turned(src, 1)), dumps(src))

    def test_B4_select_keeps_the_instances_named_by_path(self):
        """B4: a layout holding the instances a script names by path, their nets and covers."""
        src = ('import Chest, Assembler from "machines.fk"\n'
               "a = Assembler<recipe=iron-gear-wheel> @(10, 10)\n"
               "s = Chest @(0, 0)\n"
               "k = Chest @(20, 0)\n"
               "net plates: s.take -> a.feed\n"
               "net gears: a.take -> k.fill\n")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.fk")
            with open(p, "w", encoding="utf-8") as f:
                f.write(src)
            design = elaborate(p, None, catalog=CAT)
        L = lay(("a/m/1", ASM, 10, 10), ("s/m/1", "wooden-chest", 0, 0),
                ("k/m/1", "wooden-chest", 20, 0),
                ("~plates/1", BELT, 1, 0, C.E, {"net": "plates"}),
                ("~gears/1", BELT, 19, 0, C.E, {"net": "gears"}),
                ("+power/1", "small-electric-pole", 5, 5),
                insts=tuple(InstRec(p, "module", 0, 0) for p in ("a", "a/m", "s", "s/m", "k", "k/m")),
                nets=("plates", "gears"), covers=("power",))
        got = ops.select(L, design, ["a", "k"])
        self.assertEqual(sorted(got.entities), ["a/m/1", "k/m/1", "~gears/1"])
        self.assertEqual(sorted(got.insts), ["a", "a/m", "k", "k/m"])
        self.assertEqual(got.nets, ("gears",))
        self.assertEqual(got.covers, ())
        self.assertEqual(findings(got), ())
        both = ops.select(L, design, ["s"], covers=["power"], nets=["plates"])
        self.assertEqual(sorted(both.entities), ["+power/1", "s/m/1", "~plates/1"])
        self.assertIn("a/m/1", L.entities)                  # the argument is unchanged
        with self.assertRaises(Misuse):
            ops.select(L, design, ["nope"])
        with self.assertRaises(Misuse):
            ops.select(L, design, ["a"], covers=["robots"])
        with self.assertRaises(Misuse):
            ops.select(L, design, ["a"], nets=["nope"])

    def test_B4_select_by_path_on_a_corpus_layout(self):
        """B4: selecting by path keeps exactly the rows under the paths named."""
        path = next(p for p in CORPUS if "hourglass-8to8" in p)
        L = load(path)

        class Design:                      # a design's instance and net tables, as select reads them
            instances = {p: None for p in L.insts}
            nets, ports = {}, {}
        got = ops.select(L, Design, ["c0", "c1"])
        self.assertTrue(got.entities)
        self.assertTrue(all(k.split("/")[0] in ("c0", "c1") for k in got.entities))
        self.assertEqual(set(got.entities),
                         {k for k in L.entities if k.split("/")[0] in ("c0", "c1")})


if __name__ == "__main__":
    unittest.main()
