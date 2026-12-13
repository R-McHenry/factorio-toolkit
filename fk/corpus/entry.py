"""A corpus entry: a design and its layout (C2, C4)."""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Entry", "entries", "load", "save"]


@dataclass(frozen=True)
class Entry:
    name: str
    source: str                     # the path of its .fk
    layout: str | None              # the path of its admitted .fkp, None until admitted
    script: str | None = None       # its build script, where it has one
    round: int | None = None        # the round it passed at (C6)
    own: tuple = ()                 # ((port, items per second), ...): its Lua-mode figures (O7)
    game_version: str = ""          # the version it was measured on (C3)
    reasons: tuple = ()             # ((date, what changed, why), ...) (C4)


def entries(root: str | None = None) -> tuple:
    """Every entry of the corpus, by name."""
    # STUB: one folder for each entry under fk/corpus/entries (or root)
    raise NotImplementedError


def load(folder: str) -> Entry:
    # STUB: entry.txt
    raise NotImplementedError


def save(entry: Entry, folder: str):
    """Write an entry. A change to its design, asks or round needs a reason (C4)."""
    # STUB
    # TEST: C4 saving a changed design, ask or round with no new reason is refused
    raise NotImplementedError
