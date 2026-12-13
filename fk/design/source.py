"""Source files and what is in scope in each (M1, M2, M7, M29, B2).

A build reads source files only (B2). ``load`` reads a ``.fk`` file and follows its imports;
the library (``fk.library``) is found by name with no path (M29): ``import Assembler from
"machines.fk"`` looks beside the importing file first, then in the library. Nothing in the
library is known to the core by name.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..lang import syntax

__all__ = ["Scope", "Source", "load", "library_path"]


@dataclass(frozen=True)
class Scope:
    """The names a file can use as kinds: its own modules and kinds, and what it imported."""
    file: str
    modules: object        # name -> (file path, syntax.Module)
    kinds: object          # name -> (file path, syntax.KindDef)


@dataclass(frozen=True)
class Source:
    """Every file a design reads, parsed, with its content hash (U2)."""
    top: str               # the path of the file whose top level is the design
    files: object          # path -> syntax.File
    scopes: object         # path -> Scope
    shas: tuple            # ((path, sha256), ...), sorted


def library_path(name: str) -> str | None:
    """The path of a library file by name, or None."""
    import os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", name)
    return p if os.path.exists(p) else None


def load(path: str) -> Source:
    """A ``.fk`` file and everything it imports. Raises ``FkSyntaxError`` for source that cannot
    be read (J6): a refused line, an import of a file or a name that is not there, an import
    cycle."""
    # STUB: parse, follow imports (beside the file, then fk/library), build each file's Scope
    # TEST: M2 import NAME from "FILE" brings in a module or a kind of another file
    # TEST: M29 a library module is imported like a player's own; a copy beside the file wins
    raise NotImplementedError
