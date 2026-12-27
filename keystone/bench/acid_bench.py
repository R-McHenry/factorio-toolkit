"""The acid, lubricant, battery and robot blocks on bare ground in one game: acid_bench.py FOLDER (under .game/) setup|steady|joined|cuts|grow"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/" + sys.argv[1]
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", *[str(v) for v in a], "--sim", "--folder", B)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def make(kind, n):
    p = subprocess.run(["python3.12", "keystone/bench/acid_make.py", kind, str(n)], capture_output=True, text=True)
    print([l for l in p.stdout.splitlines() if "complete" in l or "ERR" in l], p.stderr[-500:], flush=True)
def paste(kind, n, x, y):
    print(f"paste {kind}-{n}: " + fk("paste", f".game/mod/acid-{kind}-{n}.fkp", f"@{x},{y}", "--sim", "--folder", B).strip().splitlines()[-1][:200], flush=True)
# name: kind, sizes (first, grown), x, y, box of the grown one
BLOCKS = {"A": ("acid", 1, 2, 40, 40, 12, 11), "L": ("lube", 1, 2, 40, 64, 12, 7), "B": ("battery", 1, 5, 40, 84, 22, 16), "R": ("robots", 1, 3, 40, 112, 57, 17)}
JOIN = {"JA": ("acid", 1, 40, 150, 6, 11), "JB": ("battery", 1, 40, 175, 6, 16), "JL": ("lube", 1, 40, 195, 6, 7), "JR": ("robots", 3, 40, 215, 57, 17)}
def box(k):
    if k in BLOCKS: b = BLOCKS[k]; return f"{b[3]},{b[4]}", b[5], b[6]
    b = JOIN[k]; return f"{b[2]},{b[3]}", b[4], b[5]
def ports(kind, x, y, joined=False):
    p = {"acid": [("pipe", "water", 0), ("belt", "sulfur", 2), ("belt", "iron-plate", 8), ("drain", "sulfuric-acid", 10)],
         "lube": [("pipe", "heavy-oil", 0), ("drain", "lubricant", 6)],
         "battery": [("pipe", "sulfuric-acid", 0), ("out", "-", 2), ("belt", "copper-plate", 8), ("belt", "iron-plate", 9)],
         "robots": [("belt", "steel-plate", 0), ("pipe", "lubricant", 6), ("belt", "iron-plate", 7), ("belt", "advanced-circuit", 10), ("belt", "electronic-circuit", 12), ("belt", "battery", 16)]}[kind]
    skip = {"acid": ["sulfuric-acid"], "lube": ["lubricant"], "battery": ["sulfuric-acid", "-"], "robots": ["lubricant", "battery"]}[kind] if joined else []
    return [f"{k}:{'' if k == 'out' else i}@{x},{y + r}" for k, i, r in p if i not in skip]
def feed(tag, kind, x, y, joined=False):
    extra = [f"power:{x},{y}"] + ([f"port:{x + 10},{y + 24}"] if kind == "robots" else [])
    print(lua("acid_feed", tag, *ports(kind, x, y, joined), *extra).strip(), flush=True)
def count(k):
    at, w, h = box(k)
    d = {}
    for t in lua("acid_count", k, at, w, h).split()[1:]:
        a, b = t.split("=", 1); d[a] = int(b)
    return d
def take(*ks):
    for k in ks:
        if k in ("R", "JR"):
            for r in ("construction-robot", "logistic-robot"): lua("acid_mode", "take", r, box(k)[0])
def show(k, a, b, label):
    m = (b["tick"] - a["tick"]) / 3600
    made = " ".join(f"{n[5:]}={(b[n] - a.get(n, 0)) / m:.2f}/min" for n in sorted(b) if n.startswith("made."))
    st = " ".join(f"{n[3:]}x{b[n]}" for n in sorted(b) if n.startswith("st."))
    ch = " ".join(f"{n[6:]}={b[n]}" for n in sorted(b) if n.startswith("chest."))
    print(f"{label} {k} {m:.2f}min | {made} | kW {b.get('kW')} {ch}\n    {st}", flush=True)
def window(label, minutes, ks):
    a = {k: count(k) for k in ks}
    for _ in range(int(minutes)): run(60)
    for k in ks: show(k, a[k], count(k), label)
def stamp(k):
    at, w, h = box(k)
    return set(l for l in lua("stamp", at, w, h).splitlines() if l.strip())
step = sys.argv[2]
if step == "setup":
    for kind, n in (("acid", 1), ("acid", 2), ("lube", 1), ("lube", 2), ("battery", 1), ("battery", 5), ("robots", 1), ("robots", 3)): make(kind, n)
    if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    for k, (kind, n, g, x, y, w, h) in BLOCKS.items():
        lua("ground", f"{x},{y}", w, h); paste(kind, n, x, y); feed(k, kind, x, y)
    lua("ground", "40,150", 57, 85)
    for k, (kind, n, x, y, w, h) in JOIN.items():
        paste(kind, n, x, y); feed(k, kind, x, y, True)
    print(lua("acid_link").strip())
elif step == "steady":
    run(240); take("R", "JR")
    ks = ["A", "L", "B", "R", "JA", "JB", "JL", "JR"]
    window("one/joined", 7, ks); take("R", "JR")
elif step == "grow":
    for k, (kind, n, g, *_) in BLOCKS.items():
        old = stamp(k); paste(kind, g, BLOCKS[k][3], BLOCKS[k][4]); now = stamp(k)
        print(f"grow {kind} {n}->{g} running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}", flush=True)
    run(300); take("R", "JR"); window("grown", 7, list(BLOCKS)); take("R", "JR")
elif step == "cuts":
    ks = ["JA", "JB", "JL", "JR"]
    for label, cut, give, what in (("acid", ("acid", "cut"), ("acid", "give"), "sulfuric-acid"), ("battery", ("batt", "cut"), ("batt", "give"), "battery"), ("red", ("cut", "advanced-circuit@40,225"), ("give", "advanced-circuit@40,225"), "advanced-circuit")):
        take("JR"); lua("acid_mode", *cut)
        # the acid's own stock lasts a few minutes; the belts hold far more, so theirs is taken away and said
        if what != "sulfuric-acid": print(label, "cut:", lua("acid_mode", "flush", what).strip(), flush=True)
        window(f"{label} cut, first 3", 3, ks); take("JR"); window(f"{label} cut, next 3", 3, ks)
        take("JR"); lua("acid_mode", *give); window(f"{label} back, first 2", 2, ks); window(f"{label} back, next 5", 5, ks)
elif step == "full":
    ks = ["JA", "JB", "JL", "JR"]
    take("JR"); lua("acid_mode", "full", "construction-robot", "40,215"); run(60); window("construction full", 5, ["JR"])
    take("JR"); lua("acid_mode", "full", "logistic-robot", "40,215"); run(60); window("logistic full", 5, ["JR"])
    take("JR"); lua("acid_mode", "full", "construction-robot", "40,215"); lua("acid_mode", "full", "logistic-robot", "40,215")
    lua("acid_mode", "shut", "sulfuric-acid@40,50"); lua("acid_mode", "shut", "lubricant@40,70"); lua("acid_mode", "stop", "40,86")
    window("all outputs full, first 5", 5, ks + ["A", "L", "B"]); window("all outputs full, next 5", 5, ks + ["A", "L", "B"])
    take("JR"); lua("acid_mode", "open", "sulfuric-acid@40,50"); lua("acid_mode", "open", "lubricant@40,70"); lua("acid_mode", "go", "40,86")
    window("back, first 1", 1, ks + ["A", "L", "B"]); window("back, next 6", 6, ks + ["A", "L", "B"]); take("JR")
elif step == "stop":
    fk("sim", "stop", "--folder", B)
