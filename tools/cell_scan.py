"""The source scan for files that are on cells (the geometry change): each line of a converted
file that still looks like half-cell arithmetic or the old record is listed.

    python tools/cell_scan.py                 # every file in tools/cells_converted.txt
    python tools/cell_scan.py FILE.py ...     # these files

What it flags:

    half      a literal 0.5 or .5, or a division by two of something named like a position
    rounding  floor(, ceil(, round(, // 1, int(...x...) of a position
    centre    the old record: e.x, e.y, e.dir (an entity by the names e, ent, entity),
              tiles_of(, cat.tiles(, drop_tile(, fluid_boxes_at(, water_tiles(
    half-open the bridges cells.half_open( and cells.from_half_open(
    private   a value's private parts read directly: ._x, ._y, ._d, ._node, ._cells

A flagged line that is not a position (a rate, a pixel, a distance for reach in doubled
integers) carries ``# scan: <why>`` at its end and is counted, not listed. Exit 1 when
anything is listed.
"""
import io
import os
import re
import sys
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, "tools", "cells_converted.txt")

RULES = (
    ("half", re.compile(r"(?<![\w.])0?\.5(?!\d)|(?<![\w.])/ ?2(?:\.0)?\b(?!\d)")),
    ("rounding", re.compile(r"\b(?:math\.)?(?:floor|ceil)\(|\bround\(|// ?1\b(?!\d)")),
    ("centre", re.compile(r"\b(?:e|ent|entity)\.(?:x|y|dir)\b(?!\s*\()|\btiles_of\(|"
                          r"\.tiles\(|\bdrop_tile\(|\bfluid_boxes_at\(|\bwater_tiles\(")),
    ("half-open", re.compile(r"\bhalf_open\(|\bfrom_half_open\(")),
    ("private", re.compile(r"\._(?:x|y|d|x0|y0|x1|y1|node|cells|side)\b")),
)
_MARK = re.compile(r"#\s*scan:\s*\S")


def _code_lines(text):
    """{line number: the line's code, with strings and comments blanked}, and the lines that
    carry a ``# scan:`` mark."""
    code, marked = {}, set()
    lines = text.splitlines()
    keep = [list(ln) for ln in lines]
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT and _MARK.search(tok.string):
                marked.add(tok.start[0])
            if tok.type in (tokenize.COMMENT, tokenize.STRING) or \
                    tok.type in (getattr(tokenize, "FSTRING_MIDDLE", -1),):
                (r0, c0), (r1, c1) = tok.start, tok.end
                for r in range(r0, r1 + 1):
                    row = keep[r - 1]
                    a = c0 if r == r0 else 0
                    b = c1 if r == r1 else len(row)
                    row[a:b] = " " * (b - a)
    except (tokenize.TokenError, IndentationError):
        pass
    for n, row in enumerate(keep, 1):
        code[n] = "".join(row)
    return code, marked


def scan(text):
    """-> ([(line number, rule, source line)], marked count)."""
    code, marked = _code_lines(text)
    src = text.splitlines()
    found, waived = [], 0
    for n in sorted(code):
        hits = [name for name, rx in RULES if rx.search(code[n])]
        if not hits:
            continue
        if n in marked:
            waived += 1
            continue
        found += [(n, name, src[n - 1].strip()) for name in hits]
    return found, waived


def converted():
    if not os.path.exists(LIST):
        return []
    with open(LIST, encoding="utf-8") as fh:
        return [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]


def main(argv):
    files = argv or [os.path.join(ROOT, f) for f in converted()]
    total = waived = 0
    for path in files:
        with open(path, encoding="utf-8") as fh:
            found, w = scan(fh.read())
        waived += w
        total += len(found)
        rel = os.path.relpath(path, ROOT)
        for n, name, line in found:
            print(f"{rel}:{n}: {name}: {line}")
    print(f"{len(files)} files, {total} lines listed, {waived} marked as not a position")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
