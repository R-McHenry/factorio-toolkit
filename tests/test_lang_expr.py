"""Number expressions over parameters (M8-M11, G23): fk.lang.expr.

Expressions are read from source text the way the parser reads them, then evaluated with
parameter values. Elaboration's use of them (reports, findings) is tests/test_design_elaborate.py.
"""
import unittest
from fractions import Fraction

from fk.lang import parse, FkSyntaxError
from fk.lang.expr import FUNCTIONS, Unset, evaluate, make, params_of, parse_expr, text_of_tree, whole
from fk.lang.tokens import tokenize


def E(text):
    """The expression of ``text`` (the whole text)."""
    toks = tokenize(text)
    e, pos = parse_expr(toks, 0)
    assert toks[pos].kind == "eof", f"{text!r} left {toks[pos].text!r}"
    return e


def val(text, **env):
    return evaluate(E(text), env)


class Arithmetic(unittest.TestCase):
    def test_M9_four_operators_with_precedence_and_parentheses(self):
        """M9: `+ - * /` with the usual precedence; parentheses group."""
        self.assertEqual(val("1 + 2 * 3"), 7)
        self.assertEqual(val("(1 + 2) * 3"), 9)
        self.assertEqual(val("$a - ($b - $c)", a=5, b=2, c=10), 13)
        self.assertEqual(val("$a / 2 / 2", a=5), Fraction(5, 4))
        self.assertEqual(val("2 - -3"), 5)
        self.assertEqual(val("-$a + 2", a=5), -3)

    def test_M9_ceil_floor_min_max(self):
        """M9: `ceil`, `floor`, `min` and `max`, also on negative numbers."""
        self.assertEqual(val("ceil(7 / 2)"), 4)
        self.assertEqual(val("floor(7 / 2)"), 3)
        self.assertEqual(val("ceil(-1.5)"), -1)
        self.assertEqual(val("floor(-1.5)"), -2)
        self.assertEqual(val("min($a, 3, 2)", a=5), 2)
        self.assertEqual(val("max($a, 3) + 1", a=5), 6)
        self.assertEqual(FUNCTIONS, ("ceil", "floor", "min", "max"))

    def test_M9_arithmetic_is_exact(self):
        """M9, G23: arithmetic is exact, so a whole number is known to be whole."""
        self.assertEqual(val("0.1 + 0.2"), Fraction(3, 10))
        self.assertEqual(val("1 / 3 * 3"), 1)
        self.assertEqual(whole(E("$n / 3 * 3"), {"n": 7}, "x"), 7)

    def test_M8_dollar_name_is_a_parameter(self):
        """M8: `$name` stands for the parameter's value."""
        e = E("$columns * 0.9")
        self.assertEqual(e.tree, ("*", ("param", "columns"), ("num", Fraction(9, 10))))
        self.assertEqual(evaluate(e, {"columns": 10}), 9)

    def test_M9_division_by_zero_is_an_error(self):
        """M9: a division by zero is refused, in source and when evaluated."""
        with self.assertRaises(ZeroDivisionError):
            val("1 / ($a - 2)", a=2)
        with self.assertRaises(FkSyntaxError) as cm:
            parse("a = Foo @(1 / 0, 0)\n")
        self.assertIn("division by zero", cm.exception.msg)


class WhatExpressionsAreNot(unittest.TestCase):
    def test_M9_no_call_but_the_four_functions(self):
        """M9: no conditions, no loops, no calls into a game or a catalog."""
        for text in ("if($a, 1)", "sum($a, $b)", "catalog(iron-plate)", "loop(3)"):
            with self.subTest(text=text), self.assertRaises(FkSyntaxError) as cm:
                E(text)
            self.assertIn("M9", cm.exception.msg)
            self.assertIn("no conditions, loops or calls", cm.exception.advice)

    def test_M9_a_bare_word_is_not_a_number(self):
        """M9, M4: a word in an expression is refused, suggesting the parameter."""
        with self.assertRaises(FkSyntaxError) as cm:
            E("columns * 2")
        self.assertEqual(cm.exception.advice, "$columns if it is a parameter")

    def test_M9_ceil_and_floor_take_one_number(self):
        """M9: `ceil(a, b)` is refused with the form to write."""
        for fn in ("ceil", "floor"):
            with self.subTest(fn=fn), self.assertRaises(FkSyntaxError) as cm:
                E(f"{fn}(1, 2)")
            self.assertEqual(cm.exception.advice, f"{fn}(EXPR)")

    def test_M9_an_unclosed_expression_is_refused(self):
        """M9: a parenthesis left open is refused."""
        for text in ("(1 + 2", "max(1, 2", "1 +"):
            with self.subTest(text=text), self.assertRaises(FkSyntaxError):
                E(text)


class WholeNumbers(unittest.TestCase):
    def test_M10_G23_fraction_where_a_whole_number_is_expected_names_ceil_and_floor(self):
        """M10, G23: `$n / 2` with an odd n is an error naming ceil and floor; it is never
        rounded."""
        e = E("$n / 2")
        self.assertEqual(whole(e, {"n": 4}, "x"), 2)
        with self.assertRaises(ValueError) as cm:
            whole(e, {"n": 5}, "x")
        msg = str(cm.exception)
        self.assertIn("ceil($n / 2)", msg)
        self.assertIn("floor($n / 2)", msg)
        self.assertIn("2.5", msg)

    def test_M10_ceil_or_floor_makes_it_whole(self):
        """M10: the expression the error names gives a whole number."""
        self.assertEqual(whole(E("ceil($n / 2)"), {"n": 5}, "x"), 3)
        self.assertEqual(whole(E("floor($n / 2)"), {"n": 5}, "x"), 2)
        self.assertIsInstance(whole(E("$n * 2"), {"n": 5}, "x"), int)

    def test_M10_G23_place_with_parameters_is_checked_with_their_values(self):
        """M10: `@($n / 2, 0)` parses; evaluated with an odd n it names ceil and floor."""
        (m,) = parse("module M<n> {\n  a = Foo @($n / 2, 0)\n}\n").modules
        x = m.body[0].at.x
        self.assertEqual(whole(x, {"n": 6}, "x"), 3)
        with self.assertRaises(ValueError) as cm:
            whole(x, {"n": 7}, "x")
        self.assertIn("ceil", str(cm.exception))


class Rates(unittest.TestCase):
    def test_M10_unit_is_written_outside_the_expression(self):
        """M10: `rate=($columns * 0.9)/s` is an expression and its unit, and evaluates."""
        (n,) = parse("net n: a.o -> b.i rate=($columns * 0.9)/s\n").top.body
        r = n.consumers[0].rate
        self.assertEqual(r.per, "s")
        self.assertEqual(r.expr.text, "$columns * 0.9")
        self.assertEqual(evaluate(r.expr, {"columns": 10}), 9)

    def test_M10_units_are_s_min_and_h(self):
        """M10: a rate's unit is /s, /min or /h; `X/Y/s` is (X/Y) per second."""
        for unit in ("s", "min", "h"):
            with self.subTest(unit=unit):
                (n,) = parse(f"net n: a.o -> b.i rate=3/{unit}\n").top.body
                self.assertEqual(n.consumers[0].rate.per, unit)
        (n,) = parse("net n: a.o -> b.i rate=1/3/s\n").top.body
        r = n.consumers[0].rate
        self.assertEqual((evaluate(r.expr, {}), r.per), (Fraction(1, 3), "s"))


class Unset_(unittest.TestCase):
    def test_M11_an_unset_parameter_is_named_by_every_expression_on_it(self):
        """M11: an expression on a parameter with no value is Unset and names the parameter; no
        value is picked."""
        self.assertEqual(val("$a + $b * 2", a=1), Unset(("b",)))
        self.assertEqual(val("max($a, $b) + $c"), Unset(("a", "b", "c")))
        self.assertEqual(evaluate(E("$b - 1"), {"b": Unset(("b",))}), Unset(("b",)))
        self.assertEqual(whole(E("$n / 2"), {}, "x"), Unset(("n",)))

    def test_M11_params_of_names_each_parameter_once_in_order(self):
        """M11: the parameters an expression depends on, each once."""
        self.assertEqual(params_of(E("max($a, $b) + $a * ceil($c / $b)")), ("a", "b", "c"))
        self.assertEqual(params_of(E("3 * 2")), ())


class CanonicalText(unittest.TestCase):
    def test_M4_canonical_text_has_the_parentheses_it_needs(self):
        """M4: an expression's text is canonical: spaced operators, only the parentheses it needs."""
        cases = {"1+2*3": "1 + 2 * 3", "(1+2)*3": "(1 + 2) * 3", "((($a)))": "$a",
                 "$a-($b-$c)": "$a - ($b - $c)", "($a-$b)-$c": "$a - $b - $c",
                 "-(1+$p)": "-(1 + $p)", "ceil($n/2)": "ceil($n / 2)", "min($a,1,2)": "min($a, 1, 2)"}
        for src, text in cases.items():
            with self.subTest(src=src):
                e = E(src)
                self.assertEqual(e.text, text)
                self.assertEqual(E(e.text).tree, e.tree)

    def test_M4_numbers_print_as_decimals_or_fractions(self):
        """M4: a number prints so that reading it gives the same value."""
        for v, text in ((Fraction(9, 10), "0.9"), (Fraction(1, 8), "0.125"), (7, "7"),
                        (Fraction(1, 3), "1/3")):
            with self.subTest(v=v):
                self.assertEqual(text_of_tree(("num", v)), text)
                self.assertEqual(evaluate(E(text), {}), v)
        self.assertEqual(make(("+", ("param", "a"), ("num", 1))).text, "$a + 1")


if __name__ == "__main__":
    unittest.main()
