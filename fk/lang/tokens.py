"""The tokenizer of ``.fk`` source.

Words may contain dashes (item names); instance, module and net names may not. ``$name`` is a
parameter (M8). Newlines are kept as line numbers on tokens: a statement is the tokens of its
lines up to the next statement keyword.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Tok", "tokenize"]


@dataclass(frozen=True)
class Tok:
    kind: str      # "word" | "num" | "str" | "param" | "op"
    text: str
    line: int
    col: int = 0


def tokenize(text: str, path: str = "<text>") -> list:
    # STUB: the prototype's tokenizer (fkcore/lang.py tokenize), with `$name` as one token and
    # the expression operators + - * / ( ) kept apart from words
    raise NotImplementedError
