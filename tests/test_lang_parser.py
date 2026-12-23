"""The parser and its refusals, and unparse round trips (SPEC part 17, S4/S5, part 19 as syntax).

Only the syntax is tested here: what a line parses to, and how a line is refused (M4). What a
design means is elaboration's (tests/test_design_*.py). Sources are written inline in the new
language; the round trips run over every library, corpus and story file.
"""
import glob
import os
import unittest
from dataclasses import fields, is_dataclass
from fractions import Fraction

from fk.lang import parse, parse_file, FkSyntaxError, syntax as S
from fk.lang.tokens import tokenize
from fk.lang.unparse import text_of
from tests._marks import xfail

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def refused(test, src):
    """The FkSyntaxError ``src`` is refused with."""
    with test.assertRaises(FkSyntaxError) as cm:
        parse(src, "t.fk")
    return cm.exception


def body(src):
    """The statements of the file's top level."""
    return parse(src, "t.fk").top.body


def one(src):
    (s,) = body(src)
    return s


def mod(src):
    """The one module of ``src``."""
    (m,) = parse(src, "t.fk").modules
    return m


def nums(*cell):
    return tuple(e.tree for e in cell)


def unlined(n):
    """A syntax tree with its line numbers and path blanked: what a round trip must keep."""
    if is_dataclass(n):
        return type(n)(**{f.name: (0 if f.name == "line" else "" if f.name == "path"
                                   else unlined(getattr(n, f.name))) for f in fields(n)})
    if isinstance(n, tuple):
        return tuple(unlined(x) for x in n)
    if isinstance(n, list):
        return [unlined(x) for x in n]
    if isinstance(n, dict):
        return {k: unlined(v) for k, v in n.items()}
    return n


def source_files():
    pats = (("fk", "library", "*.fk"), ("corpus", "*", "design.fk"), ("story", "*.fk"))
    out = []
    for p in pats:
        out += sorted(glob.glob(os.path.join(ROOT, *p)))
    return out


EVERY_FORM = '''import Assembler, Furnace from "machines.fk"
kind Gears = Assembler<recipe=iron-gear-wheel, entity=assembling-machine-2>
param columns
param depth = 3
box (0, 0) (20, 10)
module Cell<a, b = iron-plate, c = 2, d = "s t", e = $x> box (0, 0) ($a - 1, 2) {
  m = Stack<cell=X, n=$c, rate=($a * 0.9)/s, flag> @(0, 0, rot 1)
  lit = Literal<file="ents/cell.ent"> @(-1, -2) data { owner = "me" }
  port p, p3: in iron-plate@rare, copper-plate | $b @(0, 1, w) rate=2/min
  port p2: out $b @eR
  port q: out $b @cells (0, 0) (1, 0)
  port r: in x, y @cells box (0, 0) (1, 1) (3, 0) box (4, 0) (4, 2)
  port w: wire cc.red_out
  port pw: power pole.copper
  net n reach lane hold limited: m[0].o rate=1/s, m[-1].o -> m[*].i rate=0 intermittent duty=0.5 data { k = 1 }
  net bal balance belt: a.o -> b.i
  net free any: a.o -> b.i rate=(1 / 3)/h intermittent
  set cc: control_behavior = {decider_conditions: {first_signal: {type: "virtual", name: signal-A}, constant: $a}}, filters = [iron-plate, 2, -0.5, true, null]
  set lit/ins: direction = 4, recipe = $b
  signal s
  signal t = signal-T
  signal u = $sig
  wire w1 green: cc.red_out, a/b.wp -> d.x
  data { role = "cell", n.k = 2 }
}
g = Gears @(4, 5)
cells = Stack<cell=Cell, n=floor($columns / 2), a=3> @(0, 0)
net plates reach belt: g.take -> cells[0].p
power p: sw.right -> lab/field.power
seed cells/n: transport-belt 3,4 e
unroute cells/n
data { owner = "me" }
'''


class FilesAndNames(unittest.TestCase):
    def test_M1_file_holds_imports_kinds_params_modules_and_top_statements(self):
        """M1: a file holds module definitions, kinds, parameters and top-level statements."""
        f = parse(EVERY_FORM, "dir/every.fk")
        self.assertEqual([i.names for i in f.imports], [("Assembler", "Furnace")])
        self.assertEqual([k.name for k in f.kinds], ["Gears"])
        self.assertEqual([m.name for m in f.modules], ["Cell"])
        self.assertEqual([p.name for p in f.top.params], ["columns", "depth"])
        self.assertEqual([type(s).__name__ for s in f.top.body],
                         ["Inst", "Inst", "Net", "PowerNet", "Seed", "Unroute"])

    def test_M1_top_level_is_a_design_named_by_its_file(self):
        """M1: the top level is itself a design: a module named by the file, with its area."""
        f = parse(EVERY_FORM, "dir/every.fk")
        self.assertIsInstance(f.top, S.Module)
        self.assertEqual(f.top.name, "every")
        self.assertEqual(f.top.area.kind, "box")
        self.assertEqual(f.top.params[1].default.tree, ("num", 3))
        self.assertFalse(f.top.params[0].has_default)

    def test_M2_import_brings_names_from_a_quoted_file(self):
        """M2: `import NAME from "FILE"`, several names at once."""
        (imp,) = parse('import AsmCell, SmeltCell from "rows.fk"\n').imports
        self.assertEqual((imp.names, imp.file, imp.line), (("AsmCell", "SmeltCell"), "rows.fk", 1))
        e = refused(self, "import A from rows.fk\n")
        self.assertIn('"file.fk"', e.advice)

    def test_M2_import_is_written_at_the_top_not_in_a_module(self):
        """M2: an import inside a module is refused, saying where it goes."""
        e = refused(self, 'module M {\n  import A from "x.fk"\n}\n')
        self.assertEqual(e.line, 2)
        self.assertIn("top of the file", e.msg)

    def test_M3_path_is_names_then_index_then_port(self):
        """M3, M22: a path is instance names (each maybe indexed), then a port."""
        n = one("net n: a/b[2]/c.out -> d[-1].in, e[*].in\n")
        (d,), (c1, c2) = n.drivers, n.consumers
        self.assertEqual(d.ref.parts, (("a", None), ("b", 2), ("c", None)))
        self.assertEqual((d.ref.port, d.ref.path, str(d.ref)), ("out", "a/b[2]/c", "a/b[2]/c.out"))
        self.assertEqual(c1.ref.parts, (("d", -1),))
        self.assertEqual(c2.ref.parts, (("e", "*"),))

    def test_M3_a_name_has_no_dash_and_is_not_a_word_of_the_language(self):
        """M3: a name being made is letters, digits and _: a dashed name says the name to write."""
        e = refused(self, "iron-row = Foo @(0, 0)\n")
        self.assertEqual(e.advice, "iron_row")
        e = refused(self, "module port { }\n")
        self.assertIn("word of the language", e.msg)
        e = refused(self, "net wire: a.o -> b.i\n")
        self.assertIn("word of the language", e.msg)


class Refusals(unittest.TestCase):
    BAD = (
        "a = Foo<n=2>", "module M { ", "}", '"x"', "import A", "kind K Foo", "param 3",
        "data { a 1 }", "a = Foo @(0, 0, 1)", "a = Foo @(0 0)", "a = Foo<n=2 m=3> @(0,0)",
        "net : a -> b", "net n: a", "net n: -> b", "power p: a", "signal 3", "wire w red: a",
        "set a x = 1", "set a: x 1", "seed n transport-belt", "unroute",
        "module M { port p: in a @cells }", "module M { port p in a @w }",
        "module M { port p: wire a }", "module M { port p: in a b @w }", "a = Foo @(1/0, 0)",
        "net n: a[x].o -> b.i", "a = Foo @(3x3, 0)", "net n reach : a -> b",
        "module M { module N { } }", "module M { param p }", "a = Foo @(0, 0) rot",
        "a = Foo<n=[1 2]> @(0,0)", "shape (0,0) (1,0)", "a = Foo @(min(), 0)",
        "a = Foo @(1 +, 0)", "net n: a.o -> b.i\nnet m: c.o -> d.i junk",
    )

    def test_M4_every_refusal_carries_the_line_to_write_and_its_source_line(self):
        """M4: a line the parser refuses says the line to write instead, at the line it stands on."""
        for src in self.BAD:
            with self.subTest(src=src):
                e = refused(self, src)
                self.assertTrue(e.advice.strip(), e)
                self.assertIn("write:", str(e))
                self.assertGreaterEqual(e.line, 1)
                self.assertEqual(e.source, src.split("\n")[e.line - 1])
                self.assertTrue(str(e).startswith(f"t.fk:{e.line}: "))

    def test_M4_the_advice_is_a_line_that_parses(self):
        """M4: where the advice is a whole line, writing it instead parses."""
        cases = (
            ("module M size 3x3 { }", lambda a: a + " { }"),
            ("iron-row = Foo @(0, 0)", lambda a: f"{a} = Foo @(0, 0)"),
            ("a = Foo @(7 / 2, 0)", lambda a: f"a = Foo @({a.split(' or ')[0]}, 0)"),
            ("a = Foo @(7 / 2, 0)", lambda a: f"a = Foo @({a.split(' or ')[1]}, 0)"),
            ("net n: a.o -> b.i rate=2", lambda a: f"net n: a.o -> b.i {a}"),
            ("net n rate=2/s: a.out -> b.in", lambda a: a),
            ("net n: a.o -> b.i -> c.i", lambda a: a.split("   and   ")[0][len("two nets: "):]),
        )
        for src, fix in cases:
            with self.subTest(src=src):
                e = refused(self, src)
                parse(fix(e.advice), "t.fk")

    def test_M4_errors_carry_the_line_of_a_statement_on_a_later_line(self):
        """M4: the refusal names the line of the file it stands on."""
        e = refused(self, "a = Foo @(0, 0)\n\n# a comment\nnet n foo: a.o -> b.i\nb = Foo @(1, 1)\n")
        self.assertEqual(e.line, 4)
        e = refused(self, "module M {\n  a = Foo @(0, 0)\n  b = Foo<n=2>\n}\n")
        self.assertEqual(e.line, 3)

    def test_M4_old_statement_words_say_the_new_form(self):
        """M4: lines of older forms are refused with the line or the place to write instead."""
        cases = {
            "cover power all": "M31",
            "robots main: cover main": "make script",
            "assert red.rate >= 10/min": "make script",
            "lanes a | b": "make script",
            "settings straight": "make script",
            "size 3x3": "box (0, 0)",
        }
        for src, hint in cases.items():
            with self.subTest(src=src):
                e = refused(self, src + "\n")
                self.assertIn(hint, e.advice)

    def test_M4_M24_old_net_words_say_where_they_went(self):
        """M4, M24: `items`, `width`, `lane`, `each`, `split`, `straight` on a net are refused with
        the place they went to."""
        cases = {"items iron-plate": "ports", "width 2": "make script", "lane": "@wL",
                 "each": "[*]", "split": "make script", "straight": "make script"}
        for word, hint in cases.items():
            with self.subTest(word=word):
                e = refused(self, f"net n {word}: a.o -> b.i\n")
                self.assertIn("M24", e.msg)
                self.assertIn(hint, e.advice)

    def test_M4_Y5_when_after_a_statement_says_write_the_wire(self):
        """M4, Y5: `when` on an instance or a net is refused: the wire and a `set` are written."""
        for src in ("a = Foo @(0, 0) when x > 1\n", "net n: a.o -> b.i when w.x > 1\n"):
            with self.subTest(src=src):
                e = refused(self, src)
                self.assertIn("wire", e.advice)

    def test_M4_two_statements_on_one_line_are_refused(self):
        """M4: a statement ends at the end of its line unless a list continues."""
        e = refused(self, "a = Foo @(0, 0) b = Foo @(1, 1)\n")
        self.assertIn("after the end of the statement", e.msg)

    def test_M4_M10_a_rate_with_an_unknown_unit_names_the_units(self):
        """M4, M10: `rate=2/day` is refused with the line to write: a unit of s, min or h."""
        e = refused(self, "net n: a.o -> b.i rate=2/day\n")
        self.assertRegex(e.advice, r"2\)?/(s|min|h)")


class InstancesAndKinds(unittest.TestCase):
    def test_M5_G8_instance_is_kind_params_origin_and_turn(self):
        """M5, G8: `name = Kind<params> @(x, y, rot r)`."""
        i = one("gears = Gears<n=3, recipe=iron-gear-wheel, fast> @(9, -4, rot 1)\n")
        self.assertEqual((i.name, i.kind), ("gears", "Gears"))
        args = dict(i.args)
        self.assertEqual(args["n"].tree, ("num", 3))
        self.assertEqual(args["recipe"], S.Word("iron-gear-wheel"))
        self.assertIs(args["fast"], True)
        self.assertEqual(i.at.x.tree, ("num", 9))
        self.assertEqual(i.at.y.tree, ("neg", ("num", 4)))
        self.assertEqual(i.at.rot.tree, ("num", 1))
        self.assertIsNone(one("c = Chest @(0, 0)\n").at.rot)

    def test_M5_G8_an_instance_without_its_place_is_refused(self):
        """M5, G8: every instance says where its origin stands."""
        e = refused(self, "gears = Gears<n=3>\n")
        self.assertIn("no place", e.msg)
        self.assertEqual(e.advice, "gears = Gears<...> @(x, y)")

    def test_M5_G8_place_is_x_y_and_rot(self):
        """G8: the turn is written `rot r` after the cell."""
        e = refused(self, "a = Foo @(0, 0, 1)\n")
        self.assertEqual(e.advice, "@(x, y, rot 1)")

    def test_M6_core_machine_row_and_bus_kinds_are_refused(self):
        """M6, M29: a line of an old core kind says to import it from the library."""
        for k in ("Machine", "AsmRow", "Bus", "Chest"):
            with self.subTest(kind=k):
                e = refused(self, f"{k}<n=2>\n")
                self.assertIn("M6", e.msg)
                self.assertIn(f'import {k} from "machines.fk"', e.advice)

    def test_M7_kind_names_a_kind_with_parameters_filled(self):
        """M7: `kind Name = Kind<params>`."""
        (k,) = parse("kind Gears = Assembler<recipe=iron-gear-wheel, n=$x>\n").kinds
        self.assertEqual((k.name, k.kind), ("Gears", "Assembler"))
        self.assertEqual(dict(k.args)["recipe"], S.Word("iron-gear-wheel"))
        self.assertEqual(dict(k.args)["n"].tree, ("param", "x"))
        e = refused(self, "module M {\n  kind K = Foo\n}\n")
        self.assertIn("top level", e.msg)

    def test_M11_n_auto_is_refused(self):
        """M11: the toolkit never picks a value: `n=auto` is refused."""
        e = refused(self, "s = Stack<cell=C, n=auto> @(0, 0)\n")
        self.assertIn("M11", e.msg)
        self.assertIn("n=$count", e.advice)


class Parameters(unittest.TestCase):
    def test_M8_module_parameters_with_and_without_defaults(self):
        """M8: a module declares parameters, each with or without a default."""
        m = mod('module M<a, b=iron-plate, c=2, d="s t", e=$x> { }\n')
        got = [(p.name, p.has_default) for p in m.params]
        self.assertEqual(got, [("a", False), ("b", True), ("c", True), ("d", True), ("e", True)])
        d = {p.name: p.default for p in m.params}
        self.assertIsNone(d["a"])
        self.assertEqual(d["b"], S.Word("iron-plate"))
        self.assertEqual(d["c"].tree, ("num", 2))
        self.assertEqual(d["d"], "s t")
        self.assertEqual(d["e"].tree, ("param", "x"))
        self.assertEqual(mod("module M<> { }\n").params, ())

    def test_M8_file_parameters(self):
        """M8: a file declares parameters with `param`."""
        f = parse("param columns\nparam rate = 2/s\n")
        c, r = f.top.params
        self.assertEqual((c.name, c.has_default), ("columns", False))
        self.assertEqual(r.default, S.Rate(r.default.expr, "s"))

    def test_M8_dollar_name_stands_for_the_parameter_in_values(self):
        """M8: `$name` in an argument, an item, a cell and a `set` value is the parameter."""
        m = mod("module M<p, it, k> {\n"
                "  a = Foo<n=$p> @($p, $p * 2)\n"
                "  port x: in $it @(0, $k, w)\n"
                "  set a: v = $p\n}\n")
        inst, port, st = m.body
        self.assertEqual(dict(inst.args)["n"].tree, ("param", "p"))
        self.assertEqual(inst.at.y.tree, ("*", ("param", "p"), ("num", 2)))
        self.assertEqual(port.items[0][0].tree, ("param", "it"))
        self.assertEqual(port.at.cell[1].tree, ("param", "k"))
        self.assertEqual(dict(st.fields)["v"].tree, ("param", "p"))

    def test_M8_a_parameter_is_declared_in_the_modules_header(self):
        """M8: `param` inside a module body is refused, naming the header."""
        e = refused(self, "module M {\n  param p\n}\n")
        self.assertIn("module Name<param", e.msg)


class Areas(unittest.TestCase):
    def test_M13_G25_box_about_the_origin_with_expressions(self):
        """M13, G25: a module states its area as a box about its origin; cells may be expressions."""
        m = mod("module M<w> box (-1, -3) ($w - 1, 3) { }\n")
        self.assertEqual(m.area.kind, "box")
        (c0, c1) = m.area.cells
        self.assertEqual(nums(*c0), (("neg", ("num", 1)), ("neg", ("num", 3))))
        self.assertEqual(c1[0].tree, ("-", ("param", "w"), ("num", 1)))

    def test_M13_G25_shape_has_three_vertices_or_more(self):
        """M13, G25: a shape is its vertices, at least three."""
        m = mod("module M shape (0, 0) (4, 0) (4, 2) (0, 2) { }\n")
        self.assertEqual((m.area.kind, len(m.area.cells)), ("shape", 4))
        e = refused(self, "module M shape (0, 0) (1, 1) { }\n")
        self.assertIn("three", e.msg)

    def test_G25_size_no_longer_exists_and_says_the_box(self):
        """G25, M4: a `size WxH` is refused with the box to write."""
        e = refused(self, "module M size 3x2 { }\n")
        self.assertEqual(e.advice, "module M box (0, 0) (2, 1)")
        e = refused(self, "module M 4x4 { }\n")
        self.assertEqual(e.advice, "module M box (0, 0) (3, 3)")

    def test_G25_area_is_written_on_the_modules_first_line(self):
        """G25, M13: an area inside the body is refused, saying where it goes."""
        e = refused(self, "module M {\n  box (0, 0) (1, 1)\n}\n")
        self.assertIn("first line", e.msg)
        e = refused(self, "box (0, 0) (1, 1)\nbox (0, 0) (2, 2)\n")
        self.assertEqual(e.line, 2)


class Fractions(unittest.TestCase):
    def test_G23_M10_fraction_where_a_cell_is_expected_names_ceil_and_floor(self):
        """G23, M10: a fraction for a cell, a turn, a box corner or a port's cell is refused,
        naming ceil and floor."""
        for src in ("a = Foo @(7 / 2, 0)\n", "a = Foo @(0, 0.5)\n", "a = Foo @(0, 0, rot 1 / 2)\n",
                    "module M box (0, 0) (2.5, 1) { }\n",
                    "module M { port p: in a @(1.5, 0, w) }\n",
                    "module M { port p: in a @cells (0, 0.5) }\n"):
            with self.subTest(src=src):
                e = refused(self, src)
                self.assertIn("G23", e.msg)
                self.assertIn("ceil(", e.advice)
                self.assertIn("floor(", e.advice)

    def test_G23_exact_arithmetic_keeps_a_whole_number_whole(self):
        """G23, M9: `3 / 2 * 2` is the whole number 3, not a fraction."""
        i = one("a = Foo @(3 / 2 * 2, 0.5 + 0.5)\n")
        self.assertEqual(i.at.x.text, "3 / 2 * 2")

    def test_G23_M10_fraction_over_parameters_is_left_for_their_values(self):
        """M10: a cell expression with parameters is checked when its parameters are known."""
        m = mod("module M<n> {\n  a = Foo @($n / 2, 0)\n}\n")
        self.assertEqual(m.body[0].at.x.tree, ("/", ("param", "n"), ("num", 2)))

    def test_M22_G23_an_index_is_a_whole_number_or_star(self):
        """M22, G23: an index is a whole number, a negative one, or *."""
        for src in ("net n: s[1.5].o -> b.i\n", "net n: s[k].o -> b.i\n"):
            with self.subTest(src=src):
                e = refused(self, src)
                self.assertIn("s[-1]", e.advice)


class Ports(unittest.TestCase):
    def test_M16_G14_edge_port_forms(self):
        """M16, G14: `@w`, `@wL`, `@(x, y, w)` and `@(x, y, wL)` give the side, the lane and the
        pinned edge."""
        m = mod("module M {\n"
                "  port a: in i @w\n"
                "  port b: in i @eR\n"
                "  port c: out i @(2, -1, n)\n"
                "  port d: out i @(0, 3, sL)\n}\n")
        a, b, c, d = (p.at for p in m.body)
        self.assertEqual((a.side, a.lane, a.cell), ("w", None, None))
        self.assertEqual((b.side, b.lane, b.cell), ("e", "R", None))
        self.assertEqual((c.side, c.lane, nums(*c.cell)), ("n", None, (("num", 2), ("neg", ("num", 1)))))
        self.assertEqual((d.side, d.lane, nums(*d.cell)), ("s", "L", (("num", 0), ("num", 3))))
        self.assertTrue(all(p.kind == "edge" for p in m.body))

    def test_G14_a_pinned_port_is_written_as_its_edge(self):
        """G14: a pinned port without its side, or a side that is none, is refused."""
        e = refused(self, "module M { port p: in a @(0, 0) }\n")
        self.assertIn("G14", e.msg)
        self.assertEqual(e.advice, "@(x, y, side)")
        e = refused(self, "module M { port p: in a @q }\n")
        self.assertIn("not a side", e.msg)

    def test_M17_cell_port_is_a_set_of_cells_or_a_box(self):
        """M17: a cell port is `@cells` and any cells `(x, y)` and boxes `box (x0, y0) (x1, y1)`."""
        m = mod("module M {\n"
                "  port a: in i @cells (0, 0) (1, 0)\n"
                "  port b: out i @cells box (-1, -1) (1, 1) (3, 0)\n}\n")
        a, b = m.body
        self.assertEqual((a.kind, b.kind), ("cell", "cell"))
        self.assertEqual([nums(*c) for c in a.at.cells], [(("num", 0), ("num", 0)), (("num", 1), ("num", 0))])
        self.assertIsNone(a.at.side)
        box, cell = b.at.cells
        self.assertEqual((nums(*box[1]), nums(*cell)), ((("num", 1), ("num", 1)), (("num", 3), ("num", 0))))

    def test_M18_M19_wire_and_power_ports_name_an_entity_and_a_connector(self):
        """M18, M19: `port p: wire ENTITY.CONNECTOR`, `port p: power ENTITY.CONNECTOR`."""
        m = mod("module Sw {\n  port r: wire cc.red_out\n  port left: power sw.copper_l\n}\n")
        w, p = m.body
        self.assertEqual((w.kind, w.entity, w.connector, w.way, w.items), ("wire", "cc", "red_out", None, ()))
        self.assertEqual((p.kind, p.entity, p.connector), ("power", "sw", "copper_l"))

    def test_M20_port_states_direction_items_lanes_and_its_own_rate(self):
        """M20: an edge or cell port states its direction, its items (lanes split by |) and may
        carry its own rate."""
        m = mod("module M<b> {\n"
                "  port p: in iron-plate@rare, copper-plate | $b @w rate=2/min\n"
                "  port q: out coal @e\n"
                "  port r: in @n\n}\n")
        p, q, r = m.body
        self.assertEqual(p.way, "in")
        self.assertEqual(len(p.items), 2)
        self.assertEqual(p.items[0], (S.Word("iron-plate@rare"), S.Word("copper-plate")))
        self.assertEqual(p.items[1][0].tree, ("param", "b"))
        self.assertEqual((p.rate.expr.tree, p.rate.per), (("num", 2), "min"))
        self.assertEqual((q.way, q.items, q.rate), ("out", ((S.Word("coal"),),), None))
        self.assertEqual(r.items, ())

    def test_M20_one_item_on_both_lanes_is_kept_as_written(self):
        """M20: `in X | X` is two lanes of one item each in the syntax (elaboration asks it once)."""
        p = mod("module M { port p: in coal | coal @w }\n").body[0]
        self.assertEqual(p.items, ((S.Word("coal"),), (S.Word("coal"),)))

    def test_M20_a_port_has_at_most_two_lanes(self):
        """M20, G14: a belt has two lanes: three lists are refused."""
        e = refused(self, "module M { port p: in a | b | c @w }\n")
        self.assertIn("two lanes", e.msg)

    def test_M16_a_port_is_in_out_wire_or_power(self):
        """M16-M19: a port's first word is in, out, wire or power."""
        e = refused(self, "module M { port p: sideways a @w }\n")
        self.assertEqual(e.advice, "port p: in ITEMS @side")


class Stacks(unittest.TestCase):
    def test_M21_stack_is_a_kind_with_cell_n_and_along(self):
        """M21: `Stack<cell=Module, n=COUNT, along=PORT>` with the cell's parameters beside."""
        i = one("row = Stack<cell=AsmCell, n=$count, along=a_in, recipe=pipe> @(0, 0)\n")
        a = dict(i.args)
        self.assertEqual(i.kind, "Stack")
        self.assertEqual(a["cell"], S.Word("AsmCell"))
        self.assertEqual(a["n"].tree, ("param", "count"))
        self.assertEqual(a["along"], S.Word("a_in"))

    def test_M21_stack_arguments_continue_across_lines(self):
        """M21: `< >` holds its contents across lines."""
        i = one("row = Stack<cell=AsmCell, recipe=iron-gear-wheel,\n"
                "            out=iron-gear-wheel, n=6> @(0, 0)\n")
        self.assertEqual(dict(i.args)["n"].tree, ("num", 6))

    def test_M22_cell_ports_by_index_last_and_every(self):
        """M22: `s[k].p`, `s[-1].p` and `s[*].p` parse to indexed parts."""
        n = one("net n: s[0].out, s[-1].out -> s[*].in\n")
        self.assertEqual([c.ref.parts[0][1] for c in n.drivers + n.consumers], [0, -1, "*"])
        self.assertEqual([c.ref.port for c in n.drivers + n.consumers], ["out", "out", "in"])


class Nets(unittest.TestCase):
    def test_M23_net_is_drivers_arrow_consumers(self):
        """M23: `net name [words]: drivers -> consumers`; every connection a path."""
        n = one("net gears: a.take, b.take -> c.fill\n")
        self.assertEqual(n.name, "gears")
        self.assertEqual([str(c.ref) for c in n.drivers], ["a.take", "b.take"])
        self.assertEqual([str(c.ref) for c in n.consumers], ["c.fill"])
        self.assertEqual((n.reach, n.hold, n.limited), (None, False, False))

    def test_M23_a_list_continues_after_comma_and_arrow(self):
        """M23: a net's lists continue on the next line after `,` or `->`."""
        n = one("net n: a.o,\n       b.o ->\n       c.i, d.i\n")
        self.assertEqual((len(n.drivers), len(n.consumers)), (2, 2))

    def test_M23_a_net_has_one_arrow(self):
        """M23: drivers and consumers are split by one `->`; a chain says to write two nets."""
        e = refused(self, "net n: a.o -> b.i -> c.i\n")
        self.assertIn("M23", e.msg)
        self.assertIn("two nets", e.advice)

    def test_M24_N3_net_words_are_reach_mode_hold_and_limited(self):
        """M24, N3: a net carries a reach mode, `hold` and `limited`."""
        for mode in S.REACH_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(one(f"net n {mode}: a.o -> b.i\n").reach, mode)
        n = one("net n reach lane hold limited: a.o -> b.i\n")
        self.assertEqual((n.reach, n.hold, n.limited), ("reach lane", True, True))
        n = one("net n limited: a.o, b.o -> c.i\n")
        self.assertEqual((n.reach, n.hold, n.limited), (None, False, True))

    def test_M24_no_other_net_word_and_one_reach_mode(self):
        """M24: an unknown word is refused naming the words a net takes; two reach modes too."""
        e = refused(self, "net n foo: a.o -> b.i\n")
        self.assertIn("hold and limited", e.msg)
        e = refused(self, "net n reach belt any: a.o -> b.i\n")
        self.assertIn("two reach modes", e.msg)
        e = refused(self, "net n reach: a.o -> b.i\n")
        self.assertIn("belt or lane", e.msg)

    def test_M24_A5_a_net_has_no_rate_of_its_own(self):
        """M24, A5: `rate=` on the net is refused, saying it goes on a connection."""
        e = refused(self, "net fe rate=2/s: a.out -> b.in\n")
        self.assertIn("A5", e.msg)
        self.assertEqual(e.advice, "net fe: a.out -> b.in rate=2/s")

    def test_M24_M25_connection_rate_intermittent_and_duty(self):
        """M24, M25, A2: a connection may carry `rate=`, `intermittent` and `duty=`."""
        n = one("net n: a.o rate=1/s -> b.i rate=($k * 0.9)/min intermittent duty=0.5, c.i rate=0\n")
        (a,), (b, c) = n.drivers, n.consumers
        self.assertEqual((a.rate.expr.tree, a.rate.per, a.intermittent), (("num", 1), "s", False))
        self.assertEqual(b.rate.per, "min")
        self.assertEqual(b.rate.expr.tree, ("*", ("param", "k"), ("num", Fraction(9, 10))))
        self.assertTrue(b.intermittent)
        self.assertEqual(b.duty.text, "0.5")
        self.assertEqual(c.rate.expr.tree, ("num", 0))

    def test_M25_intermittent_requires_a_rate(self):
        """M25: `intermittent` without `rate=` is refused; `rate=0` is a rate."""
        e = refused(self, "net n: a.o -> b.i intermittent\n")
        self.assertIn("M25", e.msg)
        self.assertEqual(e.advice, "b.i rate=RATE intermittent")
        one("net n: a.o -> b.i rate=0 intermittent\n")

    def test_M10_a_rate_has_its_unit_outside_the_expression(self):
        """M10: a rate without its unit is refused with the unit written outside."""
        e = refused(self, "net n: a.o -> b.i rate=$c * 2\n")
        self.assertIn("M10", e.msg)
        self.assertEqual(e.advice, "rate=($c * 2)/s")

    def test_M26_power_net_reaches_a_switch_port(self):
        """M26: `power labs: sw.right -> labfield.power`."""
        p = one("power labs: sw.right -> lab/field.power\n")
        self.assertEqual((p.name, str(p.source), str(p.target)), ("labs", "sw.right", "lab/field.power"))
        e = refused(self, "power labs sw.right -> x.power\n")
        self.assertEqual(e.advice, "power labs: sw.right -> labfield.power")


class SettingsAndData(unittest.TestCase):
    def test_M28_Y8_set_keeps_fields_as_the_blueprint_has_them(self):
        """M28, Y8: `set ENTITY: field = value, ...` keeps objects, lists, words, numbers, strings
        and `$param` inside them as written."""
        s = one('set cc: control_behavior = {decider_conditions: {first_signal: {type: "virtual", '
                'name: $sig}, constant: 5}}, filters = [iron-plate, 2, -0.5, true, null], '
                'recipe = $r, player_description = "a b"\n')
        self.assertEqual(str(s.entity), "cc")
        f = dict(s.fields)
        cond = f["control_behavior"].value["decider_conditions"]
        self.assertEqual(cond["first_signal"]["type"], "virtual")
        self.assertEqual(cond["first_signal"]["name"].tree, ("param", "sig"))
        self.assertEqual(cond["constant"], 5)
        self.assertEqual(f["filters"].value, [S.Word("iron-plate"), 2, -0.5, True, None])
        self.assertEqual(f["recipe"].tree, ("param", "r"))
        self.assertEqual(f["player_description"], "a b")

    def test_M28_set_names_an_entity_with_dotted_fields(self):
        """M28: a field may be a dotted path; the target is an entity, not a port."""
        s = one("set lit/ins: control_behavior.circuit_enabled = true\n")
        self.assertEqual((str(s.entity), s.fields), ("lit/ins", (("control_behavior.circuit_enabled", True),)))
        e = refused(self, "set a.b: x = 1\n")
        self.assertEqual(e.advice, "set a: field = value")

    def test_M30_data_on_instance_net_port_module_and_file(self):
        """M30: an instance, a net, a port, a module and a file may carry `data { }`."""
        f = parse('module M {\n'
                  '  port p: in coal @w data { side = "west" }\n'
                  '  data { role = "cell", n.k = 2 }\n'
                  '}\n'
                  'a = M @(0, 0) data { owner = "me" }\n'
                  'net n: a.p -> b.q data { colour = red }\n'
                  'data { project = "x" }\n')
        (m,) = f.modules
        self.assertEqual(m.body[0].data.items, (("side", "west"),))
        self.assertEqual(m.data.items[0], ("role", "cell"))
        self.assertEqual(m.data.items[1][0], "n.k")
        inst, net = f.top.body
        self.assertEqual(inst.data.items, (("owner", "me"),))
        self.assertEqual(net.data.items, (("colour", S.Word("red")),))
        self.assertEqual(f.data.items, (("project", "x"),))

    def test_M30_one_data_block_per_module_and_file(self):
        """M30: a module or a file has one data block of its own."""
        e = refused(self, "module M {\n  data { a = 1 }\n  data { b = 2 }\n}\n")
        self.assertIn("two data blocks", e.msg)
        e = refused(self, "data { a = 1 }\ndata { b = 2 }\n")
        self.assertIn("one data block", e.msg)


class Circuits(unittest.TestCase):
    def test_Y1_signal_free_or_pinned(self):
        """Y1: `signal x` is assigned by the compile; `signal x = signal-T` pins it."""
        a, b, c = body("signal x\nsignal y = signal-T\nsignal z = iron-plate\n")
        self.assertEqual([(s.name, s.pinned) for s in (a, b, c)],
                         [("x", None), ("y", "signal-T"), ("z", "iron-plate")])
        e = refused(self, "signal s = 3\n")
        self.assertIn("game signal", e.msg)

    def test_Y3_Y4_wire_is_one_colour_from_drivers_to_readers(self):
        """Y3, Y4: `wire NAME red|green: drivers -> readers`, each end an entity's connector or an
        instance's wire port."""
        w = one("wire w1 green: cc.red_out, a/b.wp -> d.x\n")
        self.assertEqual((w.name, w.colour), ("w1", "green"))
        self.assertEqual([(e.ref.path, e.connector) for e in w.drivers],
                         [("cc", "red_out"), ("a/b", "wp")])
        self.assertEqual([(e.ref.path, e.connector) for e in w.readers], [("d", "x")])
        self.assertEqual(one("wire r red: a.x -> b.y\n").colour, "red")

    def test_Y3_a_wire_is_red_or_green(self):
        """Y3: a wire of another colour is refused with the line to write."""
        e = refused(self, "wire w blue: a.x -> b.y\n")
        self.assertEqual(e.advice, "wire w red: a.out -> b.in")


class Words(unittest.TestCase):
    def test_S4_seed_keeps_its_entity_line_as_written(self):
        """S4: `seed NET: <entity line>` names a net by path and keeps the piece's line."""
        s = one("seed fe_line/plates: splitter 11,30 s   # the west splitter\n")
        self.assertEqual((s.net, s.entity), ("fe_line/plates", "splitter 11,30 s"))

    def test_S4_seed_without_a_piece_is_refused(self):
        """S4: a seed names the piece that stands."""
        e = refused(self, "seed n:\n")
        self.assertIn("no entity line", e.msg)
        self.assertEqual(e.advice, "seed n: transport-belt 3,4 e")

    def test_S4_unroute_names_a_net_by_path(self):
        """S4: `unroute NET` discards the route."""
        self.assertEqual(one("unroute cells/a\n").net, "cells/a")

    def test_S5_hold_is_a_net_word(self):
        """S5, M24: `hold` marks the net's route as the player's."""
        self.assertTrue(one("net n hold: a.o -> b.i\n").hold)


class Tokens(unittest.TestCase):
    def test_M20_quality_is_part_of_the_item_and_normal_is_the_plain_item(self):
        """M20: `iron-plate@rare` is one item; `@normal` is the item itself; `x@(1, 2)` is a place."""
        texts = [t.text for t in tokenize("iron-plate@normal iron-plate@rare a@(1, 2)")]
        self.assertEqual(texts[:4], ["iron-plate", "iron-plate@rare", "a", "@"])

    def test_M23_dashes_belong_to_words_but_not_to_arrows(self):
        """M23: `a-b->c` is the word a-b, an arrow and c."""
        self.assertEqual([(t.kind, t.text) for t in tokenize("a-b->c")][:3],
                         [("word", "a-b"), ("op", "->"), ("word", "c")])


class Unparse(unittest.TestCase):
    def test_M4_round_trip_over_library_corpus_and_story(self):
        """M4: parse -> unparse -> parse gives the same tree for every shipped source."""
        files = source_files()
        self.assertGreater(len(files), 10)
        for p in files:
            with self.subTest(file=os.path.relpath(p, ROOT)):
                a = parse_file(p)
                b = parse(text_of(a), p)
                self.assertEqual(unlined(a), unlined(b))

    def test_M4_unparse_is_a_fixed_point(self):
        """M4: the canonical text of a parsed canonical text is the same text."""
        for p in source_files():
            with self.subTest(file=os.path.relpath(p, ROOT)):
                t = text_of(parse_file(p))
                self.assertEqual(text_of(parse(t, p)), t)

    def test_M4_round_trip_of_every_statement_form(self):
        """M4: every statement form comes back from its canonical text as the same tree."""
        a = parse(EVERY_FORM, "every.fk")
        t = text_of(a)
        self.assertEqual(unlined(parse(t, "every.fk")), unlined(a))
        self.assertEqual(text_of(parse(t, "every.fk")), t)

    def test_M4_each_statement_prints_on_its_own(self):
        """M4: one statement prints as one line that parses back to it."""
        for s in parse(EVERY_FORM, "every.fk").top.body:
            with self.subTest(stmt=type(s).__name__):
                line = text_of(s)
                self.assertNotIn("\n", line)
                self.assertEqual(unlined(one(line + "\n")), unlined(s))

    def test_M28_Y8_round_trip_of_a_small_number_inside_a_set_value(self):
        """M28, Y8: a number inside a `set` list comes back from its canonical text."""
        a = parse("set a: z = [0.00001]\n")
        self.assertEqual(unlined(parse(text_of(a))), unlined(a))


if __name__ == "__main__":
    unittest.main()


class LanePorts(unittest.TestCase):
    """G14, M17 (pass 37): an edge of two lanes is two ports; a cells port has no lanes."""

    def test_G14_two_names_are_the_two_lanes_in_order(self):
        """G14: `port ore, fuel: in a | b @(x, y, w)` names the left lane first."""
        p = mod("module M { port ore, fuel: in iron-ore | coal @(0, 0, w) }\n").body[0]
        self.assertEqual(p.names, ("ore", "fuel"))
        self.assertEqual(len(p.items), 2)
        self.assertEqual(text_of(p), "port ore, fuel: in iron-ore | coal @(0, 0, w)")

    def test_G14_two_names_need_two_lanes(self):
        """G14: two names with one lane of items are refused."""
        e = refused(self, "module M { port a, b: in iron-ore @(0, 0, w) }\n")
        self.assertIn("G14", str(e))

    def test_G14_a_port_of_two_lanes_names_no_lane_on_its_side(self):
        e = refused(self, "module M { port a: in x | y @(0, 0, wL) }\n")
        self.assertIn("G14", str(e))

    def test_G14_a_lane_of_a_pair_port_is_named_with_l_or_r(self):
        """G14: `s[0].ab.l` is the left lane's port of pair port `ab`."""
        n = one("net n: a.out -> s[0].ab.l\n")
        self.assertEqual(n.consumers[0].ref.port, "ab.l")
        self.assertEqual(str(n.consumers[0].ref), "s[0].ab.l")

    def test_M17_a_cells_port_is_never_written_with_a_bar(self):
        e = refused(self, "module M { port f: in a | b @cells box (0, 0) (1, 1) }\n")
        self.assertIn("M17", str(e))
