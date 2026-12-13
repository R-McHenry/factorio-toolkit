"""Number expressions over parameters (M8-M12).

An expression has ``+ - * /``, parentheses, ``ceil``, ``floor``, ``min``, ``max`` and ``$name``
(M9). It has no conditions, no loops and no calls into a game or a catalog. Arithmetic is exact
(``fractions.Fraction``), so a whole number is known to be whole.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .syntax import Expr

__all__ = ["FUNCTIONS", "Unset", "Value", "parse_expr", "evaluate", "whole", "params_of"]

FUNCTIONS = ("ceil", "floor", "min", "max")


@dataclass(frozen=True)
class Unset:
    """The value of an expression that depends on a parameter with no value (M11): it names the
    parameters. The toolkit never picks a value."""
    params: tuple


@dataclass(frozen=True)
class Value:
    """One line of the build's parameter report (M12): where, the text as written, and the
    value it came to (a number, a word, or :class:`Unset`)."""
    where: str         # an instance path, then the parameter's or the field's name
    text: str
    value: object
    line: int = 0


def parse_expr(tokens, pos: int = 0):
    """Tokens -> (Expr, next position)."""
    # STUB: precedence climbing over + - * /, unary minus, calls of FUNCTIONS, $name
    raise NotImplementedError


def params_of(expr: Expr) -> tuple:
    """The parameter names an expression depends on."""
    out = []

    def walk(t):
        if t[0] == "param":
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
# TEST: M12 every build reports each parameter and expression with its value
