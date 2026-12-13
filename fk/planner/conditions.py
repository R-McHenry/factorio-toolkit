"""Conditions of a plan (K3, K7, K9, K16).

A condition is tests joined by ``and`` / ``or`` with parentheses. A test reads the game: an
item's count made or held, research done, the game's time, a named action being done, or what a
named action pasted being built (K16). Each test keeps what the game read at its last look, for
the line a statement never done gets (K9).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Test", "Cond", "parse_cond", "holds"]


@dataclass(frozen=True)
class Test:
    subject: str                    # "made iron-plate", "have iron-plate", "research automation",
                                    # "done NAME", "built NAME", "ghosts", "time"
    op: str = ">="
    value: float = 1


@dataclass(frozen=True)
class Cond:
    tree: tuple                     # ("test", Test) | ("and", a, b) | ("or", a, b)
    text: str = ""


def parse_cond(tokens, pos: int = 0):
    """Tokens -> (Cond, next position). A ``(`` here belongs to the condition (K2)."""
    # STUB
    raise NotImplementedError


def holds(cond: Cond, look) -> tuple:
    """(does it hold, ((test, what the game read, held), ...)) at one look."""
    # STUB
    # TEST: K16 a condition waits on a named action being done, or on its paste being built
    raise NotImplementedError
