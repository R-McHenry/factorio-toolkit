"""Surface ``place`` lines that name the plot's first cell, rewritten with the plot placed by its
``origin`` as the ``.fkp`` plot line holds it (SPEC G8, G17): the surface cell the factory's own
cell (0, 0) stands on, its turn about that cell, and the columns and rows it covers.

    place F = M plot X,Y WxH [rot R] [more]  ->  place F = M origin X',Y' rot R size WxH [more]

The text is changed in place, line by line; every other line is left as written. An unturned
plot's origin is its first cell, so the line changes its words only, and a line with ``{...}``
fields (a Python f-string) is rewritten as text. A turned plot's origin is worked out from its
box: its first cell less where a quarter turn puts the first cell of its frame. A turned line
whose numbers are not plain whole numbers is reported and left.

    python tools/surface_origins.py FILE [FILE ...]          # rewrite
    python tools/surface_origins.py --check FILE ...         # write nothing
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore.transform import Transform                           # noqa: E402

#: an old place line: its head, the first cell, the size, and what follows
_OLD = re.compile(r"(?P<head>place\s+\S+\s+=\s+\S+\s+)plot\s+(?P<x>[^,\s]+),(?P<y>\S+)\s+"
                  r"(?:(?P<size>\{[^}]*\})(?!x)|(?P<w>[^x\s]+)x(?P<h>[^\s\"'\\]+))(?P<rest>.*)$")
_ROT = re.compile(r"(\s+)rot\s+(-?\d+|\{[^}]*\})")


def convert_line(line):
    """-> (new line, problem or None): every old place line in ``line`` rewritten (a Python
    string may hold several); the line unchanged when it holds none."""
    while True:
        new, problem = _one(line)
        if problem or new == line:
            return new, problem
        line = new


def _one(line):
    """The first old place line in ``line`` rewritten."""
    m = _OLD.search(line)
    if not m:
        return line, None
    rest = m.group("rest")
    rot = "0"
    # the place line's own options: up to the end of a Python string's line
    own = re.split(r"\\n|[\"']", rest, maxsplit=1)[0]
    r = _ROT.search(own)
    if r:
        rot = r.group(2)
        rest = rest[:r.start()] + rest[r.end():]
    x, y, w, h = m.group("x"), m.group("y"), m.group("w"), m.group("h")
    size = m.group("size") or f"{w}x{h}"
    if rot not in ("0", "4") and m.group("size"):
        return line, f"a turned plot whose size is a field: {line.strip()}"
    if rot not in ("0", "4"):
        try:
            ix, iy, iw, ih, ir = (int(v) for v in (x, y, w, h, rot))
        except ValueError:
            return line, f"a turned plot whose numbers are not whole numbers: {line.strip()}"
        ir %= 4
        if ir:
            fw, fh = (iw, ih) if ir % 2 == 0 else (ih, iw)
            low = Transform(0, 0, ir).box((0, 0, fw - 1, fh - 1))
            x, y = str(ix - low[0]), str(iy - low[1])
        rot = str(ir)
    else:
        rot = "0"
    new = (line[:m.start()] + f"{m.group('head')}origin {x},{y} rot {rot} size {size}" + rest)
    return new, None


def convert(text):
    """-> (new text, [problem lines])."""
    out, problems = [], []
    for n, line in enumerate(text.split("\n"), 1):
        new, problem = convert_line(line)
        if problem:
            problems.append(f"line {n}: {problem}")
        out.append(new)
    return "\n".join(out), problems


def main(argv):
    check = "--check" in argv
    files = [a for a in argv if not a.startswith("--")]
    bad = 0
    for path in files:
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        new, problems = convert(text)
        for p in problems:
            print(f"{path}: {p}")
        bad += bool(problems)
        if new == text:
            continue
        print(f"{path}: {'would change' if check else 'rewritten'}")
        if not check:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
