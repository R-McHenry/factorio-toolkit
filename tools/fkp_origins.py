"""An ``fkp 2`` layout whose ``inst`` and ``plot`` lines are placed ``at`` a corner, rewritten
with each placed by its ``origin`` (SPEC G8): the cell the instance's or the factory's own cell
(0, 0) stands on. The text is changed in place, line by line; every other line is left as
written, and no entity moves.

    python tools/fkp_origins.py FILE.fkp [FILE.fkp ...] [--fk DESIGN.fk]   # rewrite
    python tools/fkp_origins.py --check FILE.fkp ...                      # write nothing
    python tools/fkp_origins.py FILE.fkp --size PATH=WxH                  # a frame said by hand

An unturned line changes its word only. A turned ``plot`` line holds its size. A turned ``inst``
line needs the instance's own frame, which the layout does not hold: it is read from the design
(``--fk``, else ``<name>.fk`` or ``design.fk`` beside the file). A file is left untouched when a
turned instance's frame cannot be read, or when the design's frame does not hold the instance's
entities as the layout has them (the design changed since); the line is reported, and a build
writes the file again.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import catalog as catalogmod, fkp                    # noqa: E402
from fkcore.transform import Transform                           # noqa: E402


def _origin(x, y, rot, w, h):
    """The origin of a frame of w x h (unturned) whose turned box has (x, y) as its first cell."""
    low = Transform(0, 0, rot).box((0, 0, w - 1, h - 1))
    return x - low[0], y - low[1]


def _sizes(fk, cat):
    """path -> (w, h) of the design's placed instances, read as asked."""
    from fkcore import elaborate, expand
    flat = elaborate.elaborate_file(fk, cat)
    return lambda path: expand.own_size(flat, path, cat) if path in flat.insts else None


def _design(path, given):
    if given:
        return given
    d, stem = os.path.dirname(os.path.abspath(path)), os.path.splitext(os.path.basename(path))[0]
    for cand in (os.path.join(d, stem + ".fk"), os.path.join(d, "design.fk")):
        if os.path.isfile(cand):
            return cand
    return None


def convert(text, cat, size_of=None):
    """-> (new text, [problem lines]). ``size_of(path)`` -> (w, h) or None for a turned inst."""
    out, problems = [], []
    for n, line in enumerate(text.split("\n"), 1):
        parts = re.split(r"(\s+)", line)
        idx = [i for i, p in enumerate(parts) if p and not p.isspace()]
        tok = [parts[i] for i in idx]
        if tok and tok[0] == "inst" and "at" in tok and "origin" not in tok:
            i = len(tok) - 6
            if i < 3 or tok[i] != "at" or tok[i + 2] != "rot" or tok[i + 4] != "sig":
                problems.append(f"line {n}: not an inst line: {line}")
            else:
                rot = int(tok[i + 3]) % 4
                x, y = (int(float(v)) for v in tok[i + 1].split(","))
                if rot:
                    size = None
                    try:
                        size = size_of(tok[1]) if size_of is not None else None
                    except Exception as exc:          # noqa: BLE001 - reported
                        problems.append(f"line {n}: {tok[1]}: {exc}")
                    if size is None:
                        problems.append(f"line {n}: {tok[1]} is turned and its frame is not "
                                        "known (give --fk DESIGN.fk)")
                        out.append(line)
                        continue
                    x, y = _origin(x, y, rot, int(size[0]), int(size[1]))
                parts[idx[i]], parts[idx[i + 1]] = "origin", f"{x},{y}"
                line = "".join(parts)
        elif tok and tok[0] == "plot" and len(tok) >= 8 and tok[2] == "at":
            rot = int(tok[5]) % 4
            x, y = (int(v) for v in tok[3].split(","))
            w, h = (int(v) for v in tok[7].split("x"))
            if rot:
                fw, fh = (w, h) if rot % 2 == 0 else (h, w)
                x, y = _origin(x, y, rot, fw, fh)
            parts[idx[2]], parts[idx[3]] = "origin", f"{x},{y}"
            line = "".join(parts)
        out.append(line)
    return "\n".join(out), problems


def _outside(lay, cat, size_of):
    """The turned instances whose own entities, read back through the new record, do not lie in
    the frame the design gives: a design that no longer matches the stored layout."""
    off = []
    for path, rec in lay.insts.items():
        if not rec.rot % 4 or size_of is None:
            continue
        size = size_of(path)
        if size is None:
            continue
        back = rec.transform().inverse()
        for e in lay.entities.values():
            if e.owner != path or not cat.has_entity(e.name):
                continue
            if any(not (0 <= x < size[0] and 0 <= y < size[1])
                   for x, y in (back.cell(*c) for c in lay.cells(cat, e))):
                off.append(path)
                break
    return off


def main(argv):
    check = "--check" in argv
    fk, given = None, {}
    if "--fk" in argv:
        fk = argv[argv.index("--fk") + 1]
        argv = [a for a in argv if a not in ("--fk", fk)]
    while "--size" in argv:                           # --size PATH=WxH: a frame said by hand
        i = argv.index("--size")
        name, _eq, wh = argv[i + 1].partition("=")
        given[name] = tuple(int(v) for v in wh.split("x"))
        argv = argv[:i] + argv[i + 2:]
    files = [a for a in argv if not a.startswith("--")]
    cat = catalogmod.Catalog.load()
    bad = 0
    for path in files:
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        size_of = None
        turned = re.search(r"^inst .* at \S+ rot [123] ", text, re.M)
        design = _design(path, fk) if turned else None
        if design:
            try:
                size_of = _sizes(design, cat)
            except Exception as exc:                  # noqa: BLE001 - reported
                print(f"{path}: {design} does not elaborate: {exc}")
        if given:
            found = size_of
            size_of = lambda p, found=found: given.get(p) or (found(p) if found else None)  # noqa: E731
        new, problems = convert(text, cat, size_of)
        if problems:
            bad += 1
            print(f"{path}: left as it is")
            for p in problems[:8]:
                print(f"  {p}")
            continue
        if new == text:
            continue
        try:
            lay = fkp.loads(new, path)
            off = _outside(lay, cat, size_of)
        except Exception as exc:                      # noqa: BLE001 - reported
            bad += 1
            print(f"{path}: left as it is: the new text does not read: {exc}")
            continue
        if off:
            bad += 1
            print(f"{path}: left as it is: the design's frames do not hold the layout's "
                  f"entities ({', '.join(off[:6])}): the design has changed since")
            continue
        print(f"{path}: {'would change' if check else 'rewritten'}"
              + (f" (frames from {design})" if design else ""))
        if not check:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
