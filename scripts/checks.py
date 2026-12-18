"""Turn and golden checks (the prototype's ``tools/isotropy.py`` and its golden step files).
Uses only ``fk.api`` (B18).

**Isotropy (G26).** A design turned a quarter turn routes the same, up to the turn. The check
compiles the design as written and as turned by each quarter turn, routes and judges each, turns
each result back with the api's ``turned`` and compares: the verdict, each net's grade, the
route pieces by name, and where every entity stands. It reports the first difference of each
turn in plain words.

The api turns a layout (``turned``) but has no call that turns a design; so the turned design is
made the way the prototype made it, from the source text: the top-level placements (``@(x, y)``,
``@(x, y, rot r)``, a port's ``@(x, y, side)``, ``@cells``, the top ``box``) are turned about the
origin and the source is elaborated again; module bodies stand in their own frames and follow.
The source folder is copied to a scratch folder first (its ``ents`` and imports come along), so
the original is never written. Before routing, the turned design's own entities are compared
with ``turned`` of the written design's: if they differ the text turn is wrong and the check
says so instead of blaming the router.

**Golden.** ``golden_write`` keeps a compile's step outputs in a JSON file: the layout's digest
and entity counts, the judge's verdict and per-net table, the route records. ``golden_compare``
compares a later compile's against it and names the first difference.

    from scripts.checks import isotropy, golden_record, golden_write, golden_compare
    rep = isotropy("corpus/hourglass-8to8/design.fk", options=opts)
    print(rep.lines)
    golden_write("golden.json", golden_record(design, routed, judged))
    print(golden_compare("golden.json", golden_record(design, routed2, judged2)))
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import (Options, Transform, asks, elaborate, judge, layout_dumps, route,
                    standing_layout, turned)

from scripts._common import entity_counts, is_piece, placed, shifted

# -- turning source text ---------------------------------------------------------------------

_SIDES = "nesw"
_NUM = r"(-?\d+)"
_AT = re.compile(r"@\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*(?:,\s*([^)]*?))?\s*\)")
_CELLS_BOX = re.compile(r"@cells\s+box\s*\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\)\s*\(\s*"
                        + _NUM + r"\s*,\s*" + _NUM + r"\s*\)")
_CELLS_ONE = re.compile(r"@cells\s*\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\)")
_BOX = re.compile(r"^(\s*box\s*)\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\)\s*\(\s*" + _NUM
                  + r"\s*,\s*" + _NUM + r"\s*\)")


def _cell(x, y, rot):
    return Transform(0, 0, rot).cell(int(x), int(y))


def _box(x0, y0, x1, y1, rot):
    a, b = _cell(x0, y0, rot), _cell(x1, y1, rot)
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def _turn_at(m, rot):
    x, y = _cell(m.group(1), m.group(2), rot)
    tail = (m.group(3) or "").strip()
    if not tail:
        return f"@({x}, {y})" if rot % 4 == 0 else f"@({x}, {y}, rot {rot % 4})"
    r = re.fullmatch(r"rot\s+(-?\d+)", tail)
    if r:
        return f"@({x}, {y}, rot {(int(r.group(1)) + rot) % 4})"
    s = re.fullmatch(r"([nesw])([LR]?)", tail)
    if s:                                           # an edge: its side turns, its lane stays
        side = _SIDES[(_SIDES.index(s.group(1)) + rot) % 4]
        return f"@({x}, {y}, {side}{s.group(2)})"
    raise ValueError(f"cannot turn the placement {m.group(0)!r}")


def turn_source(text: str, rot: int) -> str:
    """The source ``text`` with every top-level placement turned ``rot`` quarter turns
    clockwise about the origin (G26). Lines inside a module's braces are left as they are."""
    out, depth = [], 0
    for line in text.splitlines(keepends=True):
        code, sep, comment = line.partition("#")
        if depth == 0 and code.strip():
            m = _BOX.match(code)
            if m:
                b = _box(*m.groups()[1:], rot)
                code = f"{m.group(1)}({b[0]}, {b[1]}) ({b[2]}, {b[3]})" + code[m.end():]
            code = _CELLS_BOX.sub(lambda m: "@cells box ({}, {}) ({}, {})".format(
                *_box(*m.groups(), rot)), code)
            code = _CELLS_ONE.sub(lambda m: "@cells ({}, {})".format(
                *_cell(m.group(1), m.group(2), rot)), code)
            if "{" not in code:                     # a module's own @ is in its own frame
                code = _AT.sub(lambda m: _turn_at(m, rot), code)
        depth += code.count("{") - code.count("}")
        out.append(code + sep + comment)
    return "".join(out)


def turned_copy(source: str, rot: int, scratch: str) -> str:
    """A copy of ``source``'s folder in ``scratch`` with the source turned ``rot``: the path of
    the turned source (the same file name, so the design keeps its name)."""
    dst = os.path.join(scratch, f"rot{rot}")
    shutil.copytree(os.path.dirname(os.path.abspath(source)), dst,
                    ignore=shutil.ignore_patterns("out", "*.fkp", "__pycache__"))
    path = os.path.join(dst, os.path.basename(source))
    with open(source, encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(turn_source(text, rot))
    return path


# -- one compile's figures ---------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Compile:
    """One routed and judged compile, the figures a check compares."""
    label: str
    design: object
    routed: object
    judged: object


def compile(source, *, options: Options = Options(), params=None, label="") -> Compile:
    """Elaborate, take the asks, route on the design's own entities, judge."""
    d = elaborate(source, params)
    t = asks(d)
    r = route(d, standing_layout(d, None), t, options=options)
    j = judge(d, r.layout, t, routed=r, options=options)
    return Compile(label or os.path.basename(source), d, r, j)


def _verdict(j) -> tuple:
    v = j.verdict
    return (v.complete, v.unrouted, v.leaking, v.design_bound, v.limited, v.unresolved)


def _net_table(j) -> dict:
    return {n.net: (n.routed, n.connected, n.met, round(n.asked, 6), round(n.got, 6))
            for n in j.nets}


def first_failure(j) -> str:
    """The first net the judge did not pass, in words, or ``""``."""
    for n in j.nets:
        if not (n.routed and n.connected and n.met):
            why = "unrouted" if not n.routed else "not connected" if not n.connected else \
                f"short: asked {n.asked:.3f}/s, carries {n.got:.3f}/s"
            return f"{n.net}: {why}{' (' + n.reason + ')' if n.reason else ''}"
    return ""


def _diff_dict(a: dict, b: dict, what: str) -> str:
    for k in sorted(set(a) | set(b), key=str):
        if k not in b:
            return f"{what} {k}: only in the first ({a[k]})"
        if k not in a:
            return f"{what} {k}: only in the second ({b[k]})"
        if a[k] != b[k]:
            return f"{what} {k}: {a[k]} against {b[k]}"
    return ""


# -- isotropy (G26) ----------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Isotropy:
    """``isotropy``'s result: for each turn, ``""`` when it routed the same as the design as
    written, else the first difference in words."""
    turns: dict
    lines: tuple

    @property
    def same(self) -> bool:
        return not any(self.turns.values())


def compare_turn(base: Compile, other: Compile, rot: int) -> str:
    """The first difference between ``base`` and ``other`` (the design turned ``rot``) once the
    other is turned back, in words; ``""`` when they are the same up to the turn (G26)."""
    if _verdict(base.judged) != _verdict(other.judged):
        return (f"verdict {_verdict(base.judged)} against {_verdict(other.judged)}; first failure "
                f"turned: {first_failure(other.judged) or '-'}; as written: "
                f"{first_failure(base.judged) or '-'}")
    d = _diff_dict(_net_table(base.judged), _net_table(other.judged), "net")
    if d:
        return d
    a = entity_counts(base.routed.layout, pieces_only=True)
    b = entity_counts(other.routed.layout, pieces_only=True)
    d = _diff_dict(a, b, "route pieces of")
    if d:
        return d
    back = turned(other.routed.layout, (4 - rot) % 4)
    pa = shifted(placed(base.routed.layout, pieces_only=True))
    pb = shifted(placed(back, pieces_only=True))
    if pa != pb:
        miss = sorted((pa - pb).elements())[:3]
        extra = sorted((pb - pa).elements())[:3]
        return (f"the same pieces stand elsewhere (an equal-cost route?): as written only "
                f"{miss}, turned only {extra}")
    return ""


def isotropy(source, *, options: Options = Options(), rots=(1, 2, 3), scratch=None) -> Isotropy:
    """Route ``source`` as written and turned by each of ``rots``; compare each turn with the
    design as written (G26). ``scratch``: where the turned copies are written (default a fresh
    temporary folder, removed afterwards)."""
    # TEST: G26 a corpus design turned by each quarter turn has the same verdict, the same net
    #       table and the same route pieces as written
    own = scratch is None
    scratch = scratch or tempfile.mkdtemp(prefix="fk-isotropy-")
    lines, turns = [], {}
    try:
        base = compile(source, options=options, label="rot 0")
        lines.append(f"rot 0: {'complete' if base.judged.verdict.complete else 'not complete'}, "
                     f"{len(base.routed.layout.entities)} entities, "
                     f"{sum(entity_counts(base.routed.layout, pieces_only=True).values())} "
                     f"route pieces")
        for rot in rots:
            path = turned_copy(source, rot, scratch)
            dr = elaborate(path)
            want = shifted(placed(turned(base.design.layout, rot)))
            if shifted(placed(dr.layout)) != want:
                turns[rot] = ("the turned source does not stand as the written one turned: the "
                              "text turn is wrong for this design (not a router difference)")
                lines.append(f"rot {rot}: {turns[rot]}")
                continue
            b = compile(path, options=options, label=f"rot {rot}")
            turns[rot] = compare_turn(base, b, rot)
            lines.append(f"rot {rot}: " + (turns[rot] or "the same up to the turn"))
    finally:
        if own:
            shutil.rmtree(scratch, ignore_errors=True)
    return Isotropy(turns, tuple(lines))


# -- golden step outputs -----------------------------------------------------------------------

def golden_record(design, routed, judged) -> dict:
    """One compile's step outputs as plain data: the layout's digest (of its canonical text) and
    entity counts, the verdict, each net's judged figures, each route record."""
    text = layout_dumps(routed.layout)
    return {
        "design": design.name,
        "layout": {"sha": hashlib.sha256(text.encode()).hexdigest()[:16],
                   "entities": len(routed.layout.entities),
                   "counts": entity_counts(routed.layout)},
        "verdict": dict(zip(("complete", "unrouted", "leaking", "design_bound", "limited",
                             "unresolved"), _verdict(judged))),
        "judge": {n: list(v) for n, v in sorted(_net_table(judged).items())},
        "routes": {r.net: {"state": r.state, "pieces": len(r.keys), "reason": r.reason}
                   for r in sorted(routed.routes, key=lambda r: r.net)},
    }


def golden_write(path, record: dict) -> str:
    """Keep ``record`` (``golden_record``) in ``path`` as JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=1, sort_keys=True)
        f.write("\n")
    return path


def golden_compare(path, record: dict) -> str:
    """The first difference between the golden file ``path`` and ``record``, in plain words;
    ``""`` when they agree. The verdict is compared first, then the judge's table, the route
    records, the entity counts and last the layout's digest (a moved piece and nothing else)."""
    # TEST: B13 a compile compared with its own golden file has no difference; one net changed
    #       is named by that net
    with open(path, encoding="utf-8") as f:
        want = json.load(f)
    got = json.loads(json.dumps(record))            # the same shapes as read back
    if want.get("design") != got.get("design"):
        return f"another design: {want.get('design')} against {got.get('design')}"
    for key, what in (("verdict", "verdict"), ("judge", "net"), ("routes", "route of"),
                      ):
        d = _diff_dict(want[key], got[key], what)
        if d:
            return d
    d = _diff_dict(want["layout"]["counts"], got["layout"]["counts"], "entities named")
    if d:
        return d
    if want["layout"]["sha"] != got["layout"]["sha"]:
        return ("the layout differs though every count agrees: the same pieces stand "
                "elsewhere (layout digest " f"{want['layout']['sha']} against "
                f"{got['layout']['sha']})")
    return ""


# -- the example ---------------------------------------------------------------------------------

def _example():
    from fk.api import force
    from scripts._common import EXPRESS, corpus
    force("none")
    src = corpus("hourglass-8to8")
    rep = isotropy(src, options=EXPRESS)
    for ln in rep.lines:
        print(ln)
    # golden: keep a compile, compare the same compile and a compile with another effort
    b = compile(src, options=EXPRESS)
    tmp = tempfile.mkdtemp(prefix="fk-golden-")
    try:
        g = golden_write(os.path.join(tmp, "golden.json"), golden_record(b.design, b.routed,
                                                                         b.judged))
        again = compile(src, options=EXPRESS)
        print("golden, the same compile:",
              golden_compare(g, golden_record(again.design, again.routed, again.judged))
              or "no difference")
        low = compile(src, options=Options())
        print("golden, inserters-only effort:",
              golden_compare(g, golden_record(low.design, low.routed, low.judged))
              or "no difference")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    _example()
