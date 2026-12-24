"""Number expressions over parameters (M8-M12).

An expression has ``+ - * /``, parentheses, ``ceil``, ``floor``, ``min``, ``max``, ``$name`` and
``width($name)``, the tiles an interface takes (M50) (M9). It has no conditions, no loops and no calls into a game or a catalog. Arithmetic is exact
(``fractions.Fraction``), so a whole number is known to be whole.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .syntax import Expr

__all__ = ["numbers", "FUNCTIONS", "UNITS", "make", "text_of_tree", "Unset", "Value", "parse_expr", "evaluate", "whole", "params_of"]

FUNCTIONS = ("ceil", "floor", "min", "max")


@dataclass(frozen=True)
class Unset:
    """The value of an expression that depends on a parameter with no value (M11): it names the
    parameters. The toolkit never picks a value."""
    params: tuple


@dataclass(frozen=True)
class Value:
    """One line of the compile's parameter report (M12): where, the text as written, and the
    value it came to (a number, a word, or :class:`Unset`)."""
    where: str         # an instance path, then the parameter's or the field's name
    text: str
    value: object
    line: int = 0


#: the words that may follow ``/`` to make a rate (M10): the unit is written outside the expression
UNITS = ("s", "min", "h")

_PREC = {"+": 1, "-": 1, "*": 2, "/": 2}


def _num_text(v) -> str:
    v = Fraction(v)
    if v.denominator == 1:
        return str(v.numerator)
    d, k = v.denominator, 0
    while d % 10 == 0:
        d //= 10
    while d % 2 == 0:
        d //= 2
        k += 1
    while d % 5 == 0:
        d //= 5
        k += 1
    if d == 1:                                   # a finite decimal
        digits = 1
        while (v * 10 ** digits).denominator != 1:
            digits += 1
        return f"{float(v):.{digits}f}"
    return f"{v.numerator}/{v.denominator}"


def text_of_tree(t, parent: int = 0) -> str:
    """The canonical text of an expression tree (what ``Expr.text`` holds)."""
    k = t[0]
    if k == "num":
        return _num_text(t[1])
    if k == "param":
        return "$" + t[1]
    if k == "width":
        return f"width(${t[1]})"
    if k == "neg":
        inner = text_of_tree(t[1], 3)
        return "-" + inner
    if k == "call":
        return f"{t[1]}(" + ", ".join(text_of_tree(a) for a in t[2]) + ")"
    p = _PREC[k]
    s = f"{text_of_tree(t[1], p)} {k} {text_of_tree(t[2], p + 1)}"
    return f"({s})" if p < parent else s


def make(tree, line: int = 0) -> Expr:
    """An :class:`Expr` for a tree, with its canonical text."""
    return Expr(text_of_tree(tree), tree, line)


def parse_expr(tokens, pos: int = 0):
    """Tokens -> (Expr, next position). Raises ``FkSyntaxError`` for what M9 does not have."""
    from .tokens import fail
    first = tokens[pos]

    def peek(i=0):
        return tokens[min(pos + i, len(tokens) - 1)]

    def next_():
        nonlocal pos
        t = tokens[pos]
        if t.kind != "eof":
            pos += 1
        return t

    def is_unit_slash():
        return peek().text == "/" and peek().kind == "op" and peek(1).kind == "word" \
            and peek(1).text in UNITS

    def primary():
        t = peek()
        if t.kind == "num":
            next_()
            v = Fraction(t.text)
            return ("num", int(v) if v.denominator == 1 else v)
        if t.kind == "param":
            next_()
            return ("param", t.text[1:])
        if t.kind == "op" and t.text == "(":
            next_()
            e = add()
            if peek().text != ")" or peek().kind != "op":
                fail(tokens, peek(), f"expected ')' in the expression, got {peek().text or 'the end'!r}")
            next_()
            return e
        if t.kind == "word":
            if peek(1).text == "(" and peek(1).kind == "op":
                if t.text == "width":                           # M50
                    next_()
                    next_()
                    p = next_()
                    if p.kind != "param" or peek().text != ")":
                        fail(tokens, p, "width( ) takes the parameter that names an interface (M50)", "width($of)")
                    next_()
                    return ("width", p.text[1:])
                if t.text not in FUNCTIONS:
                    fail(tokens, t, f"{t.text}(...) is not a function of an expression (M9)",
                         "an expression has + - * /, parentheses, ceil, floor, min, max and width($param); "
                         "no conditions, loops or calls")
                next_()
                next_()
                args = [add()]
                while peek().text == "," and peek().kind == "op":
                    next_()
                    args.append(add())
                if peek().text != ")":
                    fail(tokens, peek(), f"expected ')' closing {t.text}(, got "
                         f"{peek().text or 'the end'!r}")
                next_()
                n = len(args)
                if t.text in ("ceil", "floor") and n != 1:
                    fail(tokens, t, f"{t.text} takes one number, got {n}", f"{t.text}(EXPR)")
                return ("call", t.text, tuple(args))
            fail(tokens, t, f"{t.text!r} stands in an expression where a number or $name is expected",
                 f"${t.text} if it is a parameter")
        if t.kind == "dim":
            fail(tokens, t, f"{t.text} is a size, which no longer exists (G25)",
                 _dim_advice(t.text))
        fail(tokens, t, f"expected a number, $name or '(' in the expression, got "
             f"{t.text or 'the end of the file'!r}")

    def unary():
        if peek().kind == "op" and peek().text == "-":
            next_()
            return ("neg", unary())
        if peek().kind == "op" and peek().text == "+":
            next_()
            return unary()
        return primary()

    def mul():
        a = unary()
        while peek().kind == "op" and peek().text in ("*", "/") and not is_unit_slash():
            if peek().text == "/" and peek(1).kind == "word" and not (
                    peek(2).kind == "op" and peek(2).text == "("):
                # a bare word after '/' is a unit the rate does not have (M10), or a parameter
                # written without its '$' (M4): the advice gives both lines
                u = peek(1)
                lhs = text_of_tree(a)
                lhs = lhs if a[0] in ("num", "param", "call") else f"({lhs})"
                fail(tokens, u, f"{u.text!r} is not a unit of a rate: a rate is written per "
                     + ", ".join(UNITS),
                     f"{lhs}/s, {lhs}/min or {lhs}/h; ${u.text} if it is a parameter")
            op = next_().text
            a = (op, a, unary())
        return a

    def add():
        a = mul()
        while peek().kind == "op" and peek().text in ("+", "-"):
            op = next_().text
            a = (op, a, mul())
        return a

    tree = add()
    return make(tree, first.line), pos


def _dim_advice(text: str) -> str:
    w, h = (int(x) for x in text.split("x"))
    return f"box (0, 0) ({w - 1}, {h - 1})"


def params_of(expr: Expr) -> tuple:
    """The parameter names an expression depends on."""
    out = []

    def walk(t):
        if t[0] in ("param", "width"):
            if t[1] not in out:
                out.append(t[1])
        elif t[0] == "call":
            for a in t[2]:
                walk(a)
        elif t[0] != "num":
            for a in t[1:]:
                walk(a)
    walk(expr.tree)
    return tuple(out)


def numbers(env) -> dict:
    """What of an environment an expression can use: its numbers, its interfaces (``width($of)``, M50), and what has no value."""
    return {k: v for k, v in env.items() if isinstance(v, (int, float, Fraction, Unset)) or hasattr(v, "tiles")}


def evaluate(expr: Expr, env: dict):
    """An expression's value under ``env`` (parameter name -> number): a Fraction, or
    :class:`Unset` naming the parameters that have no value (M11)."""
    missing = tuple(p for p in params_of(expr) if p not in env or isinstance(env[p], Unset))
    if missing:
        return Unset(missing)

    def ev(t):
        k = t[0]
        if k == "num":
            return Fraction(t[1])
        if k == "param":
            return Fraction(env[t[1]])
        if k == "width":
            return Fraction(env[t[1]].tiles)
        if k == "neg":
            return -ev(t[1])
        if k == "call":
            args = [ev(a) for a in t[2]]
            if t[1] == "ceil":
                return Fraction(-(-args[0].numerator // args[0].denominator))
            if t[1] == "floor":
                return Fraction(args[0].numerator // args[0].denominator)
            return min(args) if t[1] == "min" else max(args)
        a, b = ev(t[1]), ev(t[2])
        if k == "+":
            return a + b
        if k == "-":
            return a - b
        if k == "*":
            return a * b
        if k == "/":
            if b == 0:
                raise ZeroDivisionError(f"{expr.text}: division by zero")
            return a / b
        raise ValueError(f"{expr.text}: unknown operator {k}")
    return ev(expr.tree)


def whole(expr: Expr, env: dict, what: str):
    """An expression where a whole number is expected: an int, or :class:`Unset`. A fraction is
    an error that names ``ceil`` and ``floor`` (M10, G23); it is never rounded."""
    v = evaluate(expr, env)
    if isinstance(v, Unset):
        return v
    if v.denominator != 1:
        raise ValueError(f"{what} is {expr.text} = {float(v):g}, not a whole number: "
                         f"write ceil({expr.text}) or floor({expr.text})")
    return int(v)

# TEST: M9 an expression with a condition, a loop or an unknown call is refused
# TEST: M10 `rate=($columns * 0.9)/s` evaluates; `@($n / 2, 0)` with odd n names ceil and floor
# TEST: M11 a parameter with no default and no value is reported by name with every expression
#       that depends on it
# TEST: M12 every compile reports each parameter and expression with its value
