"""Which design a layout was compiled from (L6).

A layout file a compile writes says so on its second line, as a comment::

    fkp 3 fe1
    # from ../column.fk research=inserter-capacity-bonus-2 params='{"x": 100}'

``from`` is the source's path as seen from the layout's own folder; ``params`` the parameters the
script gave (JSON), ``module`` the module kind compiled alone (B9), ``research`` the force the
script stated (F2), ``edited`` that the script changed the design after it was read (B12). With
it anything that holds the file can read the design again: ``fk atlas`` judges a whole base that
way. It is a comment, so a reader of the layout (L3) sees none of it.

The script passes nothing for it. A design's entities and the layouts made from it stand in the
design's own coordinate system (G21), so the record is kept here by that system's root, from
``elaborate`` (``note``) and from a layout file that is read (``read``) until ``write_layout``
writes it (``line``).
"""
from __future__ import annotations

import dataclasses
import json
import os
import shlex
import weakref
from dataclasses import dataclass

__all__ = ["Made", "note", "edited", "of", "line", "parse", "read", "WORD"]

WORD = "# from "
_known: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()      # root Node -> Made


@dataclass(frozen=True)
class Made:
    """The design a layout came from. ``source`` is a full path."""
    source: str
    params: object = None           # {name: value} as the script gave them, or None
    module: str | None = None
    research: object = None         # as ``fk.force.Force.research``; None: none was stated
    edited: bool = False


def note(root, made: Made):
    """Remember that what stands in ``root``'s system comes from ``made``."""
    if root is not None:
        _known[root.root] = made


def edited(root):
    """Remember that a script changed the design whose system is ``root`` (B12)."""
    got = of(root)
    if got is not None and not got.edited:
        _known[root.root] = dataclasses.replace(got, edited=True)


def of(node) -> Made | None:
    """The design whose coordinate system ``node`` is in, where that is known."""
    return _known.get(node.root) if node is not None else None


def _word(name, value) -> str:
    return f"{name}={shlex.quote(value)}"


def line(made: Made, folder: str) -> str:
    """The line for a layout written into ``folder``."""
    try:
        source = os.path.relpath(made.source, folder)
    except ValueError:                          # another drive
        source = os.path.abspath(made.source)
    words = [WORD + shlex.quote(source.replace("\\", "/"))]
    if made.module:
        words.append(_word("module", made.module))
    if made.research is not None:
        r = made.research
        words.append(_word("research", r if isinstance(r, str) else ",".join(r)))
    if made.params:
        words.append(_word("params", json.dumps(made.params, sort_keys=True, default=str)))
    return " ".join(words + (["edited"] if made.edited else []))


def parse(text: str, folder: str) -> Made | None:
    """The record a layout file's text holds, read as a file of ``folder``; None without one."""
    for raw in text.split("\n", 3)[:3]:
        if raw.startswith(WORD):
            break
    else:
        return None
    try:
        source, *words = shlex.split(raw[len(WORD):])
        kv = dict(w.partition("=")[::2] for w in words)
        params = json.loads(kv["params"]) if "params" in kv else None
    except ValueError:                          # a comment of the player's own that begins so
        return None
    research = kv.get("research")
    if research not in (None, "none", "all"):
        research = tuple(research.split(","))
    return Made(os.path.normpath(os.path.join(folder, source)), params, kv.get("module"), research,
                "edited" in kv)


def read(path: str) -> Made | None:
    """The record of the layout file at ``path``; None without one."""
    with open(path, encoding="utf-8") as f:
        head = "".join(f.readline() for _ in range(3))
    return parse(head, os.path.dirname(os.path.abspath(path)))

# TEST: L6 tests/test_layout_made.py a compiled layout says its source, params and research; a
#       layout read and written again keeps them; the text read back is the canonical text
