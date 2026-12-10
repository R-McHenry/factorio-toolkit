"""An ``fkp 1`` layout file (game centres, half-open boxes) rewritten as ``fkp 2`` (origin cells,
first-and-last boxes). The text is changed in place, line by line: the header, the factory's
``box``, each ``claim`` box and each ``e`` line's position; everything else is left as written.

    python tools/fkp_cells.py FILE.fkp [FILE.fkp ...]      # rewrite
    python tools/fkp_cells.py --check FILE.fkp ...         # say what would change, write nothing

An entity line with no direction whose centre only fits its prototype turned (a splitter facing
east written without ``E``) is given the turn its centre shows, as the old reader guessed it.
A file is left untouched when any of its lines cannot be converted; the line is reported.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import catalog as catalogmod, fkp                    # noqa: E402

_DIR = {d: i for i, d in enumerate(fkp.DIRS)}


def _num(s):
    v = float(s)
    return int(v) if v == int(v) else v


def _pair(s):
    a, b = s.split(",")
    return _num(a), _num(b)


def _closed(a, b):
    (x0, y0), (x1, y1) = _pair(a), _pair(b)
    if any(v != int(v) for v in (x0, y0, x1, y1)):
        raise ValueError(f"box {a} {b} is not whole")
    return f"{x0},{y0}", f"{x1 - 1},{y1 - 1}"


def convert_line(line, cat, level):
    """One ``fkp 1`` line -> its ``fkp 2`` form."""
    parts = re.split(r"(\s+)", line.rstrip("\n"))
    tok = [p for p in parts if p and not p.isspace()]
    if not tok or tok[0].startswith("#"):
        return line
    idx = [i for i, p in enumerate(parts) if p and not p.isspace()]

    def put(n, text):
        parts[idx[n]] = text

    head = tok[0]
    if head == "box" and level == "factory":
        a, b = _closed(tok[1], tok[2])
        put(1, a), put(2, b)
    elif head == "claim" and tok[2] == "box":
        a, b = _closed(tok[3], tok[4])
        put(3, a), put(4, b)
    elif head == "e":
        name = tok[2]
        gx, gy = _pair(tok[3])
        d = _DIR.get(tok[4]) if len(tok) > 4 else None
        try:
            x, y = cat.origin_of(name, gx, gy, d)
        except ValueError:
            if d is not None:
                raise
            x, y = cat.origin_of(name, gx, gy, 4)             # the old reader's guess: turned
        put(3, f"{x},{y}")
    return "".join(parts) + ("\n" if line.endswith("\n") else "")


def convert(text, cat, path="<fkp>"):
    """``fkp 1`` text -> (``fkp 2`` text, [problem lines])."""
    out, problems, level = [], [], None
    for n, line in enumerate(text.splitlines(keepends=True), 1):
        if level is None:
            t = line.split()
            if not t:
                out.append(line)
                continue
            if t[:2] == ["fkp", "2"]:
                return text, []
            if t[:2] != ["fkp", "1"]:
                return text, [f"{path}:{n}: not an fkp file"]
            level = t[2]
            out.append(line.replace("fkp 1", "fkp 2", 1))
            continue
        try:
            out.append(convert_line(line, cat, level))
        except (ValueError, KeyError, IndexError) as exc:
            problems.append(f"{path}:{n}: {exc}")
            out.append(line)
    return "".join(out), problems


def main(argv):
    check = "--check" in argv
    files = [a for a in argv if not a.startswith("--")]
    cat = catalogmod.Catalog.load()
    bad = 0
    for path in files:
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        new, problems = convert(text, cat, path)
        if problems:
            bad += 1
            print("\n".join(problems[:5]))
            if len(problems) > 5:
                print(f"{path}: {len(problems) - 5} more")
            continue
        if new != text:
            print(f"{'would convert' if check else 'converted'} {path}")
            if not check:
                with open(path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(new)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
