"""The tokenizer of ``.fk`` source.

Words may contain dashes (item names); instance, module and net names may not (the parser checks
where a name is made). ``$name`` is a parameter (M8). A word may end in ``@QUALITY``, written
with no space (``iron-plate@rare``): the quality is part of the item's identity. Newlines are
kept as line numbers on tokens: a statement is the tokens of its lines up to the next statement
keyword. A character the language has no use for becomes an ``op`` token of its own, so the
parser says what it expected there, and so an entity line of a ``seed`` can be read back as text.

Every refusal is an :class:`FkSyntaxError` (M4): it carries the line to write instead, and the
source line it stands on.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..facts import quality as _quality

__all__ = ["Tok", "TokenList", "FkSyntaxError", "tokenize", "NAME", "is_name", "fail"]

#: the shape of an instance, module, net, port, signal or wire name (M3)
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
#: the set names (N12, fk.facts.sets.SET_WORDS)
_SETS = ("all", "fuel")


def is_name(text: str) -> bool:
    return bool(NAME.match(text))


class FkSyntaxError(Exception):
    """Source that cannot be read: one of the two things that stop a compile (J6). ``advice`` is
    the line to write instead (M4); ``source`` is the text of the line it stands on."""

    def __init__(self, path, line, msg, advice="", source=""):
        text = f"{path}:{line}: {msg}"
        if source:
            text += f"\n    {source.strip()}"
        if advice:
            text += f"\n  write: {advice}"
        super().__init__(text)
        self.path, self.line, self.msg, self.advice, self.source = path, line, msg, advice, source


@dataclass(frozen=True)
class Tok:
    kind: str      # "word" | "num" | "str" | "param" | "dim" | "op" | "eof"
    text: str
    line: int
    col: int = 0   # offset in its line
    end: int = 0   # offset past its last character in its line


class TokenList(list):
    """The tokens of one source, with the path and the source lines errors are reported with."""

    def __init__(self, items=(), path="<text>", lines=()):
        super().__init__(items)
        self.path = path
        self.lines = list(lines)


def fail(tokens, where, msg, advice=""):
    """Raise an :class:`FkSyntaxError` at a token (or a line number) of ``tokens``."""
    line = where.line if isinstance(where, Tok) else int(where)
    lines = getattr(tokens, "lines", [])
    src = lines[line - 1] if 0 < line <= len(lines) else ""
    raise FkSyntaxError(getattr(tokens, "path", "<text>"), line, msg, advice, src)


#: a word may end in ``@QUALITY`` (``iron-plate@rare``); ``x@(1, 2)`` and ``@w`` are not qualities
_TOKEN = re.compile(r"""
    (?P<ws>[ \t\r]+) | (?P<nl>\n) | (?P<comment>\#[^\n]*)
  | (?P<str>"[^"\n]*")
  | (?P<dim>\d+x\d+)(?![A-Za-z0-9_])
  | (?P<num>\d+(?:\.\d+)?)
  | (?P<param>\$[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>->|[{}()\[\]<>,:=|@./*+-])
  | (?P<word>[A-Za-z_](?:[A-Za-z0-9_]|-(?!>))*(?:@(?:%s)(?![A-Za-z0-9_\-]))?)
  | (?P<other>\S)
""" % "|".join(sorted(_quality.names(), key=len, reverse=True)), re.X)


def tokenize(text: str, path: str = "<text>") -> TokenList:
    """Source text -> tokens, ending in one ``eof`` token."""
    lines = text.split("\n")
    toks = TokenList(path=path, lines=lines)
    line, pos, bol = 1, 0, 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        kind = m.lastgroup
        if kind == "nl":
            line += 1
            bol = m.end()
        elif kind not in ("ws", "comment"):
            t = m.group()
            if kind == "word" and _quality.SEP in t and t.split(_quality.SEP)[0] not in _SETS:
                t = _quality.canon(t)            # iron-plate@normal is iron-plate
            # a set name keeps @normal: bare `all` is every quality, `all@normal` normal only (N12)
            if kind == "other":
                kind = "op"
            toks.append(Tok(kind, t, line, pos - bol, m.end() - bol))
        pos = m.end()
    toks.append(Tok("eof", "", line, 0, 0))
    return toks
