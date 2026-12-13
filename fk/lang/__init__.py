"""fk.lang: ``.fk`` text -> syntax (SPEC part 17, part 19, and the words of S4, S5).

- ``tokens``  the tokenizer
- ``syntax``  the syntax tree: one dataclass for each statement the language has
- ``parser``  text -> ``syntax.File``; a refused line says the line to write instead (M4)
- ``expr``    number expressions over parameters (M8-M10)

``.fk`` only declares (R3): instances, connections, rates, and settings on entities the player
placed. Nothing here is procedural, and nothing here knows a machine, a row or a bus (M6).
"""
from .parser import parse, parse_file, FkSyntaxError
from . import syntax

__all__ = ["parse", "parse_file", "FkSyntaxError", "syntax"]
