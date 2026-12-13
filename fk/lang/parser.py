"""The parser: ``.fk`` text -> ``syntax.File`` (M1-M5, M7, M13, M16-M19, M21-M28, M30, Y1, Y3).

A line the parser refuses says the line to write instead (M4): every :class:`FkSyntaxError`
carries ``advice``. The words of older forms are refused that way: a ``size WxH`` (write the
``box``), a core machine, row or bus kind (import it from the library, M6, M29), ``lanes``,
``width`` and ``lane`` on a net (asked in the build script, H3, P2), a ``cover`` or ``copper``
line (covers are build steps, M31; a power net is ``power``, M26), ``when`` on a net or an
instance (a wire is written, Y5), ``n=auto`` (the toolkit never picks a value, M11).
"""
from __future__ import annotations

from . import syntax

__all__ = ["FkSyntaxError", "parse", "parse_file"]


class FkSyntaxError(Exception):
    """Source that cannot be read: one of the two things that stop a build (J6)."""

    def __init__(self, path, line, msg, advice=""):
        super().__init__(f"{path}:{line}: {msg}" + (f" (write: {advice})" if advice else ""))
        self.path, self.line, self.msg, self.advice = path, line, msg, advice


def parse(text: str, path: str = "<text>") -> syntax.File:
    """Source text -> its syntax tree."""
    # STUB: recursive descent over fk.lang.tokens, one function per statement of syntax.py
    # TEST: M1 a file holds modules, kinds, parameters and top-level statements
    # TEST: M4 every refusal carries the line to write instead
    # TEST: M5 an instance line without @(x, y) is refused (G8: placed by its origin)
    # TEST: M6 `Machine<...>`, `AsmRow<...>`, `Bus<...>` are not core kinds
    # TEST: G14 @(x, y, side), @(x, y, wL), @w and @wL parse to the same PortAt fields
    # TEST: G23 M10 a fraction where a cell is expected is refused, naming ceil and floor
    # TEST: M24 a net takes a reach mode, hold and limited and no other word
    # TEST: M25 intermittent without rate= is refused
    raise NotImplementedError


def parse_file(path: str) -> syntax.File:
    """A ``.fk`` file -> its syntax tree. Imports are not followed here (``fk.design.source``)."""
    with open(path, encoding="utf-8") as f:
        return parse(f.read(), path)
