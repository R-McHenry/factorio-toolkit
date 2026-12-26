"""The whole run as one plan: run.plan, out of the stages' own. A stage is a group that opens when the save it started from in its own play has been made; its labels get its name in front, so nothing meets another stage's.
    python3.12 keystone/make_run.py [FIRST [LAST]]     e.g. l1 m6: from the save l1 starts from, for a rehearsal of that stretch"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = ["opening", "shelf", "mall", "shelf2", "science", "steel", "blue", "m1", "l1", "r1", "arms", "m3", "north", "m4", "m5a", "react", "m8", "guard", "m6", "ship", "m7", "fulgora", "gleba", "m10", "m11", "albatross", "aquilo", "ram"]
def stage(name):
    t = open(os.path.join(HERE, name + ".plan")).read().replace("../spine/lua/route.lua", "lua/route.lua"); start, out, ons = None, [], []
    labels = set(re.findall(r"(?m)^[ \t\[(]*([A-Za-z_]\w*): ", t))
    ren = lambda c: re.sub(r"\b(built|done) (\w+)", lambda m: f"{m[1]} {name}_{m[2]}" if m[2] in labels else m[0], c)
    for l in t.split("\n"):
        code, _, note = l.partition("#") if not re.search(r"game --file.*#", l) else (l, "", "")
        if re.match(r"from ", l): start = l.split()[1]; continue
        if re.match(r"end ", l) or not l.strip() or l.startswith("#"): continue
        l = re.sub(r"^([ \t\[(]*)([A-Za-z_]\w*): ", lambda m: f"{m[1]}{name}_{m[2]}: ", l)
        l = re.sub(r"^([ \t\[(]*)save (\w+)", r"\1sv_\2: save \2", l); l = re.sub(r"^([ \t\[(]*)when (.*)", lambda m: m[1] + "when " + ren(m[2]), l)
        if l.startswith("on "): ons.append(ren(re.sub(r"^on (\w+)", rf"on {name}_\1", l)).replace(" do ", f" and built sv_{start} do ", 1) if start else l)
        else: out.append(l)
    return start, out, ons
STACK = dict((a, int(b)) for a, b in (l.split() for l in open(os.path.join(HERE, "ents", "stacks.txt")) if l.strip()))      # ents/stacks.txt: how many of an item lie in one slot, read from the game
SLOTS = {"steel-chest": 48, "passive-provider-chest": 48, "iron-chest": 32}
def slots(L):
    """Every order into a chest gets slots of its own. Two orders under way to one chest are given the same slots by the game, and what comes second does not fit and goes home: 55 of 500 circuits, half of an ore order."""
    at, out = {}, []
    for l in L:
        m = re.match(r"([ \t\[(]*)carry (\S+) (\d+) in @(\S+) --name (\S+)(.*)$", l)
        if not m or m[5] not in SLOTS or "on " in m[6].split("#")[0] or "--slot" in l: out.append(l); continue
        pre, item, n, cell, box, rest = m[1], m[2], int(m[3]), m[4], m[5], m[6]; k = at.get(cell, 0)
        while n > 0:
            q = min(n, STACK[item]); out.append(f"{pre}carry {item} {q} in @{cell} --name {box} --slot {k}{rest}"); n -= q; k = (k + 1) % SLOTS[box]
            pre = re.sub(r"[^ \t]", " ", pre); rest = ""
        at[cell] = k
    return out
def settle(L):
    """Half a minute between a count that is full and the next recipe on the bench: the last piece still lies in its hands, and a change of recipe throws it out. One boiler of four, at hour 17.8, and Fulgora waited eight hours for it."""
    out = []
    for i, l in enumerate(L):
        out.append(l)
        if re.match(r"\s*when made \S+ >= \d+\s*(#.*)?$", l) and i + 1 < len(L) and re.match(r"\s*recipe @", L[i + 1]): out.append(re.match(r"\s*", l)[0] + "at +30s")
    return out
def run(first, last):
    names = STAGES[STAGES.index(first):STAGES.index(last) + 1]; L, O, begin = [], [], None
    for n in names:
        start, out, ons = stage(n); ons = [o for o in ons if "_tour " not in o or not any("_tour " in x for x in O)]; L.append(f"# ---- {n}")
        if n == first: begin = start; L += out; O += [o.replace(f" and built sv_{start}", "") for o in ons]
        elif start == begin: L += out; O += [o.replace(f" and built sv_{start}", "") for o in ons]      # two stages from one save run side by side
        else: L += [f"[ when built sv_{start}", "  ("] + ["    " + l for l in out] + ["  )", "]"]; O += ons
    return begin, L, O
if __name__ == "__main__":
    a = sys.argv[1:] or ["opening"]; first, last = a[0], (a + [STAGES[-1]])[1] if len(a) > 1 else STAGES[-1]
    begin, L, O = run(first, last); head = f"# The run, {first} to {last}, in one plan (written by make_run.py)"
    f = os.path.join(HERE, "run.plan" if first == "opening" else f"run_{first}.plan")
    open(f, "w").write("\n".join([head] + ([f"from {begin}"] if begin else []) + slots(settle(L)) + O + ["end +9600m", ""])); print(f, len(L), "lines", len(O), "standing orders")
