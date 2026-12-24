"""The design a layout file came from (AT5).

A layout a compile writes names its source, parameters and research on its second line (L6). An
older one does not: its name is its source's file name (B4), so ``find`` looks for that file near
it, and ``fits`` says whether the design it gives, with its default parameters, is the one the
layout holds.
"""
from __future__ import annotations

import os

from ..layout import made
from ..layout.record import owner_kind

__all__ = ["find", "fits", "named_by", "SAME"]

#: the share of a layout's own entities that stand in the design for the two to be one: a script
#: may change a few pieces of a layout after its design is read
SAME = 0.7
_SKIP = {"store", ".git", ".game", "node_modules", "__pycache__", "atlas"}


def named_by(path: str) -> str:
    """The name a layout file's first line gives it: its design's."""
    with open(path, encoding="utf-8") as f:
        words = f.readline().split()
    return words[2] if len(words) > 2 and words[0] == "fkp" else ""


def _below(folder: str, name: str, deep: int):
    try:
        with os.scandir(folder) as it:
            rows = sorted(it, key=lambda e: e.name)
    except OSError:
        return None
    for e in rows:
        if e.name == name and e.is_file():
            return e.path
    if deep:
        for e in rows:
            if e.is_dir() and e.name not in _SKIP:
                got = _below(e.path, name, deep - 1)
                if got:
                    return got
    return None


def find(path: str, given=()) -> tuple:
    """``(Made or None, why)`` for a layout file: what its own line says, else a source named as
    it is among ``given`` (paths of ``.fk`` files), in its folder or up to two folders above it,
    or one folder below any of those."""
    came = made.read(path)
    if came is not None:
        if os.path.isfile(came.source):
            return came, ""
        same = [g for g in given if os.path.basename(g) == os.path.basename(came.source)]
        if same:
            import dataclasses
            return dataclasses.replace(came, source=os.path.abspath(same[0])), ""
        return None, f"its source {came.source} is not there"
    name = named_by(path)
    if not name:
        return None, "the layout names no design"
    want = name + ".fk"
    for g in given:
        if os.path.basename(g) == want:
            return made.Made(os.path.abspath(g)), ""
    folder = os.path.dirname(os.path.abspath(path))
    for _up in range(3):
        got = _below(folder, want, 1)
        if got:
            return made.Made(got), ""
        folder = os.path.dirname(folder)
    return None, (f"no {want} is near it, and the layout does not say where its source is "
                  "(a layout compiled now does: `# from FILE.fk params='{...}'` on its second line)")


def fits(design, layout) -> tuple:
    """``(whether the layout is one of this design, why not, pieces that differ)``: every instance
    of the layout stands where the design has it, and its own entities with it."""
    have = design.layout
    for p, r in layout.insts.items():
        q = have.insts.get(p)
        if q is None:
            return False, f"the design has no {p}", 0
        if (q.kind, q.x, q.y, q.rot) != (r.kind, r.x, r.y, r.rot):
            return False, f"{p} stands at {r.x},{r.y} and in the design at {q.x},{q.y}", 0
    there = {(have.xy(e), e.name) for e in have.entities.values()}
    own = [(layout.xy(e), e.name) for e in layout.entities.values()
           if owner_kind(e.owner) == "instance"]
    same = sum(e in there for e in own)
    if own and same < SAME * len(own):
        return False, f"{same} of its {len(own)} machines stand in the design", len(own) - same
    return True, "", len(own) - same

# TEST: AT5 tests/test_atlas_base.py a layout with no line of its source finds NAME.fk beside or
#       above it; one whose instances stand elsewhere than the design's is not taken for it
