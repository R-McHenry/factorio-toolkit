"""spec_status: every promise of SPEC.md, the tests that name it, and their state (SPEC D2).

    python tools/spec_status.py [--spec PATH] [--tests DIR] [--results FILE.jsonl] [--json OUT]
                                [--untested] [--ids]

SPEC D2: "Every promise has an id. A test that checks a promise names its id. A promise with no
test is counted as untested."

**The promises** are read from SPEC.md: every ``- **<ID>.** text`` item (and ``- **<ID>. Title.**
text``, as part 11 writes them) above the ``## 13.`` status part. An id is a capital letter and a
number (T1, R1, N1, A1, J1, S1, H1, U1, B1, O1, P1, C1, D1 ...). SPEC.md is a draft kept untracked
in the main checkout, so ``--spec`` defaults to this tree's ``SPEC.md`` when it has one, else the
main checkout's (the first worktree ``git worktree list`` names).

**The convention for tests.** A test names a promise by writing the word ``SPEC`` and then the
id or ids, in a docstring or a comment:

    def test_a_normal_build_is_a_fresh_build(self):
        \"\"\"SPEC U1: a build on its own history lays what a fresh one lays.\"\"\"

    class StepsAreFunctions(unittest.TestCase):
        \"\"\"SPEC B7, B8 and B16: ...\"\"\"       # every test of the class names all three

The word is needed because bare ids are taken: the tests already say R1, A2, P4, B8, D3 for the
items of older plans (PLAN-ORGANIC, PLAN-POWER, 67-router-keep ...). Ids after ``SPEC`` are
separated by commas, ``and``, ``/`` or ``to`` (``SPEC B1 to B5`` names B1, B2, B3, B4, B5). Where
the word stands decides which tests it covers: in a test function (its docstring or body), that
test; in a class docstring or the class body outside its methods, every test of the class; in the
module docstring, every test of the module. An id SPEC.md does not have is listed as unknown.

**State.** With ``--results`` (the lines ``assessment-20261206\\compare\\fullsuite.py`` writes: one
json object a test module, with ``ran``, ``code`` and ``bad``, the failing test ids) each test is
``green``, ``red`` or ``not run``; without it, ``named``. A promise is ``tested`` when every test
naming it is green (or named, with no results), ``red`` when one is red, ``untested`` with none.

Prints promise -> tests -> state, then the counts. Exit status 0 always: it is a report.
Stdlib only.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

_ID = r"[A-Z]\d{1,2}"
_PROMISE = re.compile(rf"^- \*\*({_ID})\.(?: [^*]*)?\*\*\s*(.*)$")
_NAMES = re.compile(rf"\bSPEC\s*:?\s+({_ID}(?:\s*(?:,|/|\band\b|\bto\b|,\s*and\b)\s*{_ID})*)")
_STATUS_PART = re.compile(r"^## 13\.")


def main_checkout():
    """The main checkout's folder (the first worktree git names), or None."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "worktree", "list", "--porcelain"],
                             capture_output=True, text=True,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except OSError:
        return None
    for line in out.splitlines():
        if line.startswith("worktree "):
            return line[len("worktree "):].strip()
    return None


def default_spec():
    here = os.path.join(ROOT, "SPEC.md")
    if os.path.exists(here):
        return here
    main = main_checkout()
    return os.path.join(main, "SPEC.md") if main else here


def promises(text):
    """SPEC.md's promises in the order written: [(id, part heading, first line of its text)].
    Reading stops at part 13 (status, not normative)."""
    out, part, seen = [], "", set()
    for line in text.splitlines():
        if _STATUS_PART.match(line):
            break
        if line.startswith("## "):
            part = line[3:].strip()
            continue
        m = _PROMISE.match(line)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            title = re.match(rf"^- \*\*{_ID}\. ([^*]+)\*\*", line)
            out.append((m.group(1), part, (title.group(1) + " " if title else "") + m.group(2)))
    return out


def ids_in(text):
    """The promise ids a text names after the word SPEC, in order, ranges opened."""
    out = []
    for m in _NAMES.finditer(text or ""):
        toks = re.findall(rf"{_ID}|\bto\b", m.group(1))
        i = 0
        while i < len(toks):
            if toks[i] == "to" and out and i + 1 < len(toks):
                a, b = out[-1], toks[i + 1]
                if a[0] == b[0]:
                    out += [f"{a[0]}{k}" for k in range(int(a[1:]) + 1, int(b[1:]))]
                i += 1
                continue
            if toks[i] != "to":
                out.append(toks[i])
            i += 1
    return list(dict.fromkeys(out))


def _comments(path):
    """{line number: comment text} of a source file."""
    out = {}
    try:
        with open(path, "rb") as fh:
            for tok in tokenize.tokenize(fh.readline):
                if tok.type == tokenize.COMMENT:
                    out[tok.start[0]] = tok.string
    except (tokenize.TokenError, SyntaxError, OSError):
        pass
    return out


def tests_naming(tests_dir):
    """{promise id: [test id]} over ``tests_dir``'s ``test_*.py``; a test id is
    ``module.Class.test_name`` (``module.test_name`` for a bare function)."""
    out = {}
    for name in sorted(os.listdir(tests_dir)):
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        path = os.path.join(tests_dir, name)
        try:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            tree = ast.parse(src)
        except (OSError, SyntaxError):
            continue
        if "SPEC" not in src:
            continue
        mod = name[:-3]
        comments = _comments(path)

        def text_of(node, skip=()):
            """The node's docstring and the comments on its lines, without the lines of the
            ``skip`` child nodes (other strings are not read: a test's data may say SPEC)."""
            lines = set(range(node.lineno, (node.end_lineno or node.lineno) + 1))
            for s in skip:
                lines -= set(range(s.lineno, (s.end_lineno or s.lineno) + 1))
            parts = [ast.get_docstring(node) or ""]
            parts += [c for ln, c in comments.items() if ln in lines]
            return "\n".join(parts)

        def is_test(n):
            return isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and n.name.startswith("test")

        mod_ids = ids_in(ast.get_docstring(tree) or "")
        for node in tree.body:
            if is_test(node):
                for i in dict.fromkeys(mod_ids + ids_in(text_of(node))):
                    out.setdefault(i, []).append(f"{mod}.{node.name}")
            elif isinstance(node, ast.ClassDef):
                methods = [n for n in node.body
                           if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                cls_ids = ids_in(text_of(node, skip=methods))
                for fn in methods:
                    if not is_test(fn):
                        continue
                    for i in dict.fromkeys(mod_ids + cls_ids + ids_in(text_of(fn))):
                        out.setdefault(i, []).append(f"{mod}.{node.name}.{fn.name}")
    return out


def load_results(path):
    """{module: (ran or None, clean, {failing "Class.test" or "test"})} of a fullsuite jsonl."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            bad = set()
            for b in rec.get("bad", ()):
                # "test_x (tests.test_mod.Class.test_x)" -> "Class.test_x"
                m = re.match(r"(\S+) \(tests\.[^.]+\.(.+)\)", b)
                bad.add(m.group(2) if m else b)
            out[rec["module"]] = (rec.get("ran"), rec.get("code") == 0, bad)
    return out


def state_of(test, results):
    if results is None:
        return "named"
    mod, _, rest = test.partition(".")
    got = results.get(mod)
    if got is None or got[0] is None and not got[2]:
        # a module that did not report its tests (a crash at import, a timeout) is red when it
        # ran at all: nothing of it passed
        return "red" if got is not None and not got[1] else "not run"
    return "red" if rest in got[2] else "green" if (got[1] or got[0]) else "not run"


def status(spec_text, tests_dir, results=None):
    """-> (rows, unknown): rows [(id, part, text, [(test, state)], promise state)]; unknown
    {id: [test]} for ids the tests name that SPEC.md does not have."""
    named = tests_naming(tests_dir)
    rows, known = [], set()
    for pid, part, text in promises(spec_text):
        known.add(pid)
        tests = [(t, state_of(t, results)) for t in named.get(pid, ())]
        states = {s for _t, s in tests}
        st = "untested" if not tests else "red" if "red" in states \
            else "not run" if states == {"not run"} else "tested"
        rows.append((pid, part, text, tests, st))
    return rows, {i: ts for i, ts in named.items() if i not in known}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spec", default=None, help="SPEC.md (default: this tree's, else the main "
                                                 "checkout's)")
    ap.add_argument("--tests", default=os.path.join(ROOT, "tests"))
    ap.add_argument("--results", help="a fullsuite.py jsonl: the tests' state")
    ap.add_argument("--json", help="write the table as json")
    ap.add_argument("--untested", action="store_true", help="only the promises with no test")
    ap.add_argument("--ids", action="store_true", help="only the ids, one a line")
    a = ap.parse_args(argv)
    spec = a.spec or default_spec()
    try:
        with open(spec, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"no SPEC.md at {spec}: {exc}", file=sys.stderr)
        return 2
    results = load_results(a.results) if a.results else None
    rows, unknown = status(text, a.tests, results)
    if a.ids:
        print("\n".join(r[0] for r in rows))
        return 0
    print(f"SPEC {spec}: {len(rows)} promises; tests {a.tests}"
          + (f"; results {a.results}" if a.results else "; no results file (tests are `named`)"))
    part = None
    for pid, p, text_, tests, st in rows:
        if a.untested and st != "untested":
            continue
        if p != part:
            part = p
            print(f"\n{p}")
        print(f"  {pid:<4} {st:<9} {text_[:84]}")
        for t, s in tests:
            print(f"         {s:<8} {t}")
    count = {}
    for r in rows:
        count[r[4]] = count.get(r[4], 0) + 1
    print(f"\n{len(rows)} promises: " + ", ".join(
        f"{count.get(k, 0)} {k}" for k in ("tested", "red", "not run", "untested")))
    by = {}
    for pid, _p, _t, _tests, st in rows:
        by.setdefault(pid[0], [0, 0])
        by[pid[0]][0] += 1
        by[pid[0]][1] += st == "untested"
    print("untested by letter: " + ", ".join(f"{k} {u}/{n}" for k, (n, u) in by.items()))
    for i, ts in sorted(unknown.items()):
        print(f"unknown id SPEC {i} (not in SPEC.md), named by: {', '.join(ts)}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"spec": spec, "counts": count, "unknown": unknown,
                       "promises": [{"id": pid, "part": p, "text": t, "state": st,
                                     "tests": [{"test": x, "state": s} for x, s in tests]}
                                    for pid, p, t, tests, st in rows]}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
