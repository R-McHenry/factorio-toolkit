"""python lab/hang.py [PLANET]: wires that may be lost. A file joins poles of other files, and a wire is made only if its far pole is there, a ghost at least, when
the file is pasted. For every such wire: does the plan paste the other file first for certain (above it in its own branch or an outer one, or behind a `built` or `done`
that it waits for), or does the other file bring the wire too? If neither, the race of two branches decides. Told are the poles that are on the grid by such wires alone, for they may stand dark for good."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
planet = (sys.argv[1:] or ["nauvis"])[0]
root = {"kind": "par", "items": [], "up": None, "pos": 0}      # the plan's tracks run side by side
stack, label, pastes = [root], {}, []


def add(node):
    top = stack[-1]
    node["up"], node["pos"] = top, len(top["items"])
    top["items"].append(node)
    return node


for i, raw in enumerate(open(os.path.join(HERE, "spine.plan"), encoding="utf8"), 1):
    s = re.sub(r"(^|\s)#.*", "", raw).strip()
    if not s:
        continue
    while s and s[0] in "()[]" and (len(s) == 1 or s[1] == " "):
        c, s = s[0], s[1:].strip()
        if c in "([":
            stack.append(add({"kind": "par" if c == "(" else "seq", "items": []}))
        else:
            stack.pop()
    if not s:
        continue
    close = 0
    while s.endswith(" ]") or s.endswith(" )"):
        s, close = s[:-2].strip(), close + 1
    m = re.match(r"on (\w+) (?:repeat \S+ )?when (.*?) do (.*)", s)
    if m:
        on = add({"kind": "on", "items": [], "cond": m[2], "line": i})
        label[m[1]] = on
        stack.append(on)
        if m[3] != "[":
            s = m[3]
        else:
            continue                      # its `]` closes it
    m2 = re.match(r"(\w+): (.*)", s)
    st = add({"kind": "do", "line": i, "text": m2[2] if m2 else s})
    if m2:
        label.setdefault(m2[1], st)
    p = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", st["text"])
    if p:
        st["file"] = p[1]
        if (p[2] or "nauvis") == planet:
            pastes.append(st)
    if m:
        stack.pop()
    for _ in range(close):
        stack.pop()
assert stack == [root], "the plan's brackets"


def within(n):
    out = {n["file"]} if n.get("file") else set()
    for k in n.get("items", ()) if n["kind"] != "on" else ():
        out |= within(k)
    return out


def named(cond):
    out = set()
    if " or " not in cond:
        for w, l in re.findall(r"(built|done) (\w+)", cond):
            n = label.get(l)
            if n:
                out |= (set().union(*map(within, n["items"])) if n["kind"] == "on" else within(n)) | before(n)
    return out


known = {}


def before(n):
    """The files that are pasted for certain by the time this statement runs."""
    if id(n) in known:
        return known[id(n)]
    known[id(n)] = out = set()            # what waits for itself adds nothing
    if n["kind"] == "on":
        out |= named(n["cond"])
    up = n["up"]
    if up:
        out |= before(up) if up["up"] or up["kind"] == "on" else set()
        if up["kind"] != "par":
            for k in up["items"][:n["pos"]]:
                out |= within(k)
                if k["kind"] == "do" and k["text"].startswith("when "):
                    out |= named(k["text"])
    return out


lays = {p["file"]: read_layout(os.path.join(OUT, p["file"] + ".fkp")) for p in pastes}
own, has = {}, {}
for f, l in lays.items():
    at = {k: tuple(l.xy(e)) for k, e in l.entities.items() if is_pole(e)}
    for k, c in at.items():
        if not k.startswith("+stands"):
            own.setdefault(c, set()).add(f)
    has[f] = {frozenset((at[w.a], at[w.b])) for w in l.wires if w.colour == "copper" and w.a in at and w.b in at}
kit = set(Stands(["kit"]).poles) if planet == "nauvis" else set()
kit |= {c for c, fs in own.items() if fs & {"plant", "chain1"}}       # the first minutes go by the clock
runs = {}
for p in pastes:                           # a file pasted twice does it the second time with all that stands by then
    runs.setdefault(p["file"], []).append(before(p) | {p["file"]})
sure, link = {}, {c: set() for c in set(own) | kit}
for f, l in lays.items():
    for pair in has[f]:
        for first in runs[f]:
            if all(c in kit or own.get(c, set()) & first for c in pair):
                a, b = (*pair, *pair)[:2]
                link[a].add(b); link[b].add(a); sure.setdefault(pair, f)
todo, nets = set(link), []
while todo:
    seen, go = set(), [next(iter(todo))]
    while go:
        c = go.pop()
        if c not in seen:
            seen.add(c); go += link[c]
    nets.append(seen); todo -= seen
nets.sort(key=len, reverse=True)
for n in nets[1:]:
    fs = sorted({f for c in n for f in own.get(c, ("kit",))})
    ties = sorted({(f, tuple(sorted(pair))) for f in lays for pair in has[f] if len(pair & n) == 1 and pair not in sure})
    print(f"{len(n)} poles of {'/'.join(fs)} at {sorted(n)[:2]} hang by: " + "; ".join(f"{f} {a}-{b} ({'/'.join(sorted(own.get(a if b in n else b, ('nobody',))))})" for f, (a, b) in ties[:4]))
stale = 0
for f in lays:
    gone = sorted({c for pair in has[f] for c in pair if c not in own and c not in kit})
    if gone:
        stale += 1
        print(f"{f}: joins poles that no file has now, compile it again: {gone[:6]}")
print(f"{len(nets) - 1} groups of poles that a race may leave dark, {stale} files compiled before a neighbour moved")
