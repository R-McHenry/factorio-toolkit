"""promises: every promise of SPEC.md with the places in the code that name it (D2).

    python tools/promises.py            # ids with no place, and the counts
    python tools/promises.py --all      # every id with its places
    python tools/promises.py --tests    # ids with no `# TEST:` line
    python tools/promises.py --stubs    # the `# STUB:` lines, by file
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: a letter and a number; two letters where the alphabet ran out (RL1)
ID = re.compile(r"\*\*([A-Z]{1,2}\d+)\.")
USE = re.compile(r"(?<![A-Za-z0-9_])([A-Z]{1,2}\d{1,2})(?:-([A-Z]{0,2})(\d{1,2}))?(?![A-Za-z0-9_])")


def spec_ids():
    with open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8") as f:
        return [m.group(1) for m in ID.finditer(f.read())]


def files():
    for base in ("fk", "tools", "scripts"):
        for d, dirs, names in os.walk(os.path.join(ROOT, base)):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", "search", "data", "target")]
            for n in names:
                if n.endswith((".py", ".fk", ".lua")) and n != "promises.py":
                    yield os.path.join(d, n)


def mentions(text, ids):
    out = set()
    for m in USE.finditer(text):
        a = m.group(1)
        if a in ids:
            out.add(a)
        if m.group(3):                       # a range: K10-K13
            letter = a.rstrip("0123456789")
            lo, hi = int(a[len(letter):]), int(m.group(3))
            for k in range(lo, hi + 1):
                if f"{letter}{k}" in ids:
                    out.add(f"{letter}{k}")
    return out


def main(argv):
    ids = spec_ids()
    idset = set(ids)
    places = {i: [] for i in ids}
    tests = set()
    stubs = []
    for path in files():
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for i in sorted(mentions(text, idset)):
            places[i].append(rel)
        for n, line in enumerate(text.splitlines(), 1):
            if "# TEST:" in line:
                tests |= mentions(line, idset)
            if "# STUB" in line:
                stubs.append(f"{rel}:{n}: {line.strip()}")
    if "--stubs" in argv:
        print("\n".join(stubs))
        print(f"{len(stubs)} stubs")
        return 0
    if "--all" in argv:
        for i in ids:
            print(f"{i:4} {', '.join(places[i]) or '-'}")
    if "--tests" in argv:
        print("no TEST line:", " ".join(i for i in ids if i not in tests) or "none")
    missing = [i for i in ids if not places[i]]
    print(f"{len(ids)} promises, {len(ids) - len(missing)} placed, {len(stubs)} stubs")
    if missing:
        print("no place:", " ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
