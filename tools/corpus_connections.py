"""Corpus files that say "end" for a connection (SPEC part 1), rewritten to say "connection".

    python tools/corpus_connections.py [DIR ...]           # rewrite (default: <repo>/corpus)
    python tools/corpus_connections.py --check [DIR ...]   # write nothing; list the files

- ``asks.json``: its ``ends`` table becomes ``connections``, in the same place.
- an oracle record (``admitted.json``, ``oracle-last.json``, ``oracle-try.json``, a candidate's
  ``*.oracle.json``): each row's ``end`` becomes ``connection`` and ``oracle_end`` becomes
  ``oracle_connection``.

Every other key, the order of keys, the figures, the indent and the last newline (or none) are
kept. A file in the new form is left as it is. ``tools/corpus.py`` refuses a file in the old form.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENAME = {"end": "connection", "oracle_end": "oracle_connection"}


def _renamed(d, names):
    return {names.get(k, k): v for k, v in d.items()}


def convert(data):
    """The data in the new form, or None when there is nothing to change."""
    if not isinstance(data, dict):
        return None
    if "ends" in data:
        return _renamed(data, {"ends": "connections"})
    rows = data.get("rows")
    if isinstance(rows, list) and any(isinstance(r, dict) and set(r) & set(RENAME)
                                      for r in rows):
        out = dict(data)
        out["rows"] = [_renamed(r, RENAME) if isinstance(r, dict) else r for r in rows]
        return out
    return None


def files(root):
    for here, _dirs, names in os.walk(root):
        for n in sorted(names):
            if n.endswith(".json"):
                yield os.path.join(here, n)


def main(argv):
    check = "--check" in argv
    roots = [a for a in argv if a != "--check"] or [os.path.join(REPO, "corpus")]
    changed = 0
    for root in roots:
        for path in files(root):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            try:
                data = json.loads(text)
            except ValueError:
                continue
            new = convert(data)
            if new is None:
                continue
            changed += 1
            print(("old form: " if check else "converted: ") + os.path.relpath(path, REPO))
            if not check:
                indent = 1 if text.startswith("{\n ") and not text.startswith("{\n  ") else 2
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    json.dump(new, fh, indent=indent)
                    if text.endswith("\n"):
                        fh.write("\n")
    print(f"{changed} file{'' if changed == 1 else 's'} {'in the old form' if check else 'converted'}")
    return 1 if check and changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
