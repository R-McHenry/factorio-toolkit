"""python lab/techs.py: recipes and machines in the files the plan pastes that no research the plan asks for unlocks. A maker of such a thing stands for ever with "recipe not
researched", and nothing says so: the far ship waited for four combinators, one tech of a hundred packs."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
TECH = json.load(open(os.path.join(HERE, "..", "fk", "facts", "data", "research.json"), encoding="utf8"))["technologies"]
plan = "\n".join(l.split("#")[0] for l in open(os.path.join(HERE, "spine.plan"), encoding="utf8"))
known, todo = set(), [t for t in re.findall(r"[a-z][\w-]+", " ".join(re.findall(r"\bdo research (.*)|^\s*(?:\w+: )?research (.*)", plan, re.M) and
        [a or b for a, b in re.findall(r"\bdo research (.*)|^\s*(?:\w+: )?research (.*)", plan, re.M)])) if t in TECH]
while todo:
    t = todo.pop()
    if t not in known:
        known.add(t)
        todo += TECH[t].get("prerequisites", ())
while True:                                    # a deed opens it: whatever can be done by then is
    more = {n for n, t in TECH.items() if n not in known and not t.get("unit") and set(t.get("prerequisites", ())) <= known}
    if not more:
        break
    known |= more
by = {}
for n, t in TECH.items():
    for r in t.get("unlocks", ()):
        by.setdefault(r, set()).add(n)
seen = {}
for f in sorted(set(re.findall(r"paste out/([\w.]+)\.fkp", plan))):
    for k, e in read_layout(os.path.join(OUT, f + ".fkp")).entities.items():
        for r in {e.name, dict(e.attrs).get("recipe")} - {None}:
            if r in by and not by[r] & known and not k.startswith("+stands"):
                seen.setdefault(r, set()).add(f)
for r, fs in sorted(seen.items()):
    print(f"   {r}: {', '.join(sorted(by[r]))} is never asked for; in {', '.join(sorted(fs))}")
print("  ", len(seen), "things no research of the plan unlocks,", len(known), "techs known by its end")
