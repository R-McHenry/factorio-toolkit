"""The launch blocks on bare ground in one game of their own: launch_bench.py FOLDER (under .game/) STEP
  setup   compile n=1 of each block, paste, feed      steady   what each makes and draws
  cuts    one input of each cut and given back         grow     each grown to full size where it stands (stamp: 0 changed)
  full    the same measures at full size (steady, cuts)          stop"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/" + sys.argv[1]
def fk(*a, ok=False):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode and not ok: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", *[str(v) for v in a], "--sim", "--folder", B)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def make(kind, n, prev=None):
    a = ["python3.12", "keystone/bench/launch_make.py", kind, str(n)] + ([prev] if prev else [])
    p = subprocess.run(a, capture_output=True, text=True)
    print([l for l in p.stdout.splitlines() if "complete" in l or "ERR" in l or "wire" in l], p.stderr[-500:], flush=True)
    return f".game/mod/launch-{kind}-{n}.fkp"
# name: kind, sizes (first, full), x, y, width and height of the full one
BLOCKS = {"P": ("processors", 1, 6, 40, 40, 18, 9), "S": ("structures", 1, 9, 40, 70, 30, 9), "F": ("rocketfuel", 1, 5, 40, 100, 80, 10)}
FEEDS = {"processors": [("belt", "advanced-circuit", 0), ("belt", "electronic-circuit", 1), ("pipe", "sulfuric-acid", 7), ("out", "", 8)],
         "structures": [("belt", "plastic-bar", 0), ("belt", "copper-plate", 2), ("belt", "steel-plate", 3), ("out", "", 8)],
         "rocketfuel": [("pipe", "light-oil", 0), ("out", "", 7), ("pipe", "petroleum-gas", 9)]}
EACH = {"processing-unit": {"green": 20, "red": 2, "acid": 5}, "low-density-structure": {"copper": 20, "steel": 2, "plastic": 5},
        "rocket-fuel": {"solid": 10, "light": 10}, "solid-fuel-from-petroleum-gas": {"gas": 20}, "solid-fuel-from-light-oil": {"light": 10}}
def at(k): b = BLOCKS[k]; return f"{b[3]},{b[4]}", b[5], b[6]
def paste(path, k): print(f"paste {path}: " + fk("paste", path, "@" + at(k)[0], "--sim", "--folder", B).strip().splitlines()[-1][:160], flush=True)
def count(k):
    a, w, h = at(k)
    return {t.split("=")[0]: int(t.split("=")[1]) for t in lua("launch_count", k, a, w, h).split()[1:]}
def show(k, a, b, label):
    m = (b["tick"] - a["tick"]) / 3600
    made = {n[5:]: (b[n] - a.get(n, 0)) / m for n in b if n.startswith("made.")}
    draw = {}
    for r, q in made.items():
        for i, v in EACH.get(r, {}).items(): draw[i] = draw.get(i, 0) + v * q
    st = " ".join(f"{n[3:]}x{b[n]}" for n in sorted(b) if n.startswith("st."))
    print(f"{label} {k} {m:.2f}min | made/min " + " ".join(f"{r}={v:.1f}" for r, v in sorted(made.items())) + " | draw/min " +
          " ".join(f"{i}={v:.0f}" for i, v in sorted(draw.items())) + f" | MW {b.get('kW', 0) / 1000:.2f} | " + " ".join(f"{n}={b[n]}" for n in b if n.startswith("tank.")) + f"\n    {st}", flush=True)
def window(label, minutes, ks):
    a = {k: count(k) for k in ks}
    for _ in range(int(minutes)): run(60)
    for k in ks: show(k, a[k], count(k), label)
def stamp(k):
    a, w, h = at(k)
    return set(l for l in lua("stamp", a, w, h).splitlines() if l.strip())
def mode(k, what, item, *extra):
    b = BLOCKS[k]
    row = [r for kd, i, r in FEEDS[b[0]] if i == item][0]
    lua("launch_mode", what, f"{item}@{b[3]},{b[4] + row}", *extra)
def cut_test(k, item, label):
    mode(k, "cut", item); window(f"{label} cut, first 1", 1, [k]); window(f"{label} cut, next 3", 3, [k])
    mode(k, "give", item); window(f"{label} back, first 1", 1, [k]); window(f"{label} back, next 3", 3, [k])
step = sys.argv[2]
if step == "setup":
    paths = {k: make(b[0], b[1]) for k, b in BLOCKS.items()}
    if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    lua("launch_tech")
    for k, b in BLOCKS.items():
        kind, n, g, x, y, w, h = b
        print(lua("ground", f"{x},{y}", w, h).strip(), flush=True)
        paste(paths[k], k)
        feeds = [f"{t}:{'-' if t == 'out' else i}@{x},{y + r}" for t, i, r in FEEDS[kind]]
        print(lua("acid_feed", k, *feeds, f"power:{x},{y}").strip(), flush=True)
elif step == "steady":
    run(120); window("n=1" if len(sys.argv) < 4 else sys.argv[3], 5, list(BLOCKS))
elif step == "cuts1":
    cut_test("P", "electronic-circuit", "green"); cut_test("S", "copper-plate", "copper")
elif step == "grow":
    for k, (kind, n, g, x, y, w, h) in BLOCKS.items():
        path = make(kind, g, f".game/mod/launch-{kind}-{n}.fkp")
        old = stamp(k); paste(path, k); now = stamp(k)
        print(f"grow {kind} {n}->{g} running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}", flush=True)
    run(180); window("full", 5, list(BLOCKS))
elif step == "cuts":
    cut_test("P", "electronic-circuit", "green"); cut_test("P", "sulfuric-acid", "acid"); cut_test("S", "steel-plate", "steel")
    cut_test("F", "light-oil", "light")
elif step == "fuel":   # both regimes: gas held high, then low (light oil), then none, then high again
    for label, pct in (("gas 90%", 90), ("gas 50% (under the mark)", 50), ("gas 100%", 100)):
        mode("F", "level", "petroleum-gas", pct); run(60); window(label, 4, ["F"])
    mode("F", "cut", "petroleum-gas"); window("gas cut, 4", 4, ["F"]); mode("F", "give", "petroleum-gas"); run(30); window("gas back", 4, ["F"])
elif step.startswith("yard"):
    Y = "40,130"
    BLOCKS = {"Y": ("yard", 1, 3, 40, 130, 42, 17)}
    FEEDS["yard"] = [("belt", "processing-unit", 0), ("belt", "rocket-fuel", 2), ("belt", "low-density-structure", 3), ("out", "", 13)]
    CARGO = "space-platform-foundation"
    def yard_stock(): lua("launch_space", "stock", Y, BLOCKS["Y"][5], 17, CARGO, 2000)
    def ywindow(label, minutes):
        a = count("Y")
        for _ in range(int(minutes)): yard_stock(); run(60)
        b = count("Y"); m = (b["tick"] - a["tick"]) / 3600
        launched = b["launched"] - a["launched"]; parts = (b["parts"] - a["parts"]) / m
        st = " ".join(f"{n[3:]}x{b[n]}" for n in sorted(b) if n.startswith("st."))
        print(f"{label} {m:.2f}min | rockets {launched} = {launched * 60 / m:.1f}/h | parts/min {parts:.1f} | MW {b.get('kW', 0) / 1000:.2f} | {lua('launch_space', 'read', CARGO).strip()}\n    {st}", flush=True)
    if step == "yardsetup":
        path = make("yard", 1)
        print(lua("ground", Y, 42, 17).strip()); paste(path, "Y")
        feeds = [f"{t}:{'-' if t == 'out' else i}@40,{130 + r}" for t, i, r in FEEDS["yard"]]
        print(lua("acid_feed", "Y", *feeds, "power:40,130").strip())
        print(lua("launch_space", "robots", Y, 42, 17, 20).strip()); yard_stock()
        print(lua("launch_space", "make", CARGO).strip())
    elif step == "yardrun":
        run(120); ywindow(sys.argv[3], int(sys.argv[4]))
    elif step == "yardgrow":
        n, g = int(sys.argv[3]), int(sys.argv[4])
        path = make("yard", g, f".game/mod/launch-yard-{n}.fkp")
        old = stamp("Y"); paste(path, "Y"); now = stamp("Y")
        print(f"grow yard {n}->{g} running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}", flush=True)
        lua("launch_space", "robots", Y, 42, 17, 10)
    elif step == "yardcut":
        for item, name in (("rocket-fuel", "fuel"), ("processing-unit", "units")):
            mode("Y", "cut", item); ywindow(f"{name} cut, first 3", 3); ywindow(f"{name} cut, next 5", 5)
            mode("Y", "give", item); ywindow(f"{name} back, first 3", 3); ywindow(f"{name} back, next 7", 7)
elif step.startswith("joined"):
    X, Y0 = 40, 40
    BLOCKS = {"J": ("all", 1, 1, 40, 40, 96, 64)}
    FEEDS["all"] = [("belt", "advanced-circuit", 15), ("belt", "electronic-circuit", 16), ("pipe", "sulfuric-acid", 22), ("belt", "plastic-bar", 30), ("belt", "copper-plate", 32),
                    ("belt", "steel-plate", 33), ("pipe", "light-oil", 0), ("pipe", "petroleum-gas", 9), ("out", "", 59)]
    YD = "56,86"
    CARGO = "space-platform-foundation"
    def stock(): lua("launch_space", "stock", YD, 32, 17, CARGO, 2000)
    def jwindow(label, minutes):
        a = count("J")
        for _ in range(int(minutes)): stock(); run(60)
        b = count("J"); m = (b["tick"] - a["tick"]) / 3600
        show("J", a, b, label)
        print(f"    rockets {b['launched'] - a['launched']} = {(b['launched'] - a['launched']) * 60 / m:.1f}/h, parts/min {(b['parts'] - a['parts']) / m:.1f}; {lua('launch_space', 'read', CARGO).strip()}", flush=True)
    if step == "joinedsetup":
        path = make("all", 1)
        fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
        lua("launch_tech")
        print(lua("ground", "56,40", 80, 64).strip()); print(fk("paste", path, "@40,40", "--sim", "--folder", B).strip().splitlines()[-1][:160])
        feeds = [f"{t}:{'-' if t == 'out' else i}@40,{Y0 + r}" for t, i, r in FEEDS["all"]]
        print(lua("acid_feed", "J", *feeds, "power:54,50").strip())
        print(lua("launch_space", "robots", YD, 32, 17, 20).strip()); stock()
        print(lua("launch_space", "make", CARGO).strip())
    elif step == "joinedrun":
        jwindow("first 10", 10); jwindow("then 20", 20); jwindow("then 30", 30)
    elif step == "joinedcut":
        mode("J", "level", "petroleum-gas", 50); jwindow("gas low (light oil) 10", 10); mode("J", "give", "petroleum-gas")
        mode("J", "cut", "copper-plate"); jwindow("copper cut 10", 10); mode("J", "give", "copper-plate"); jwindow("copper back, first 5", 5); jwindow("then 10", 10)
elif step.startswith("gas"):
    AREA = ("40,40", 100, 45)
    def read(): return {t.split("=")[0]: int(t.split("=")[1]) for t in lua("launch_gas", *AREA).split()}
    def gwindow(label, minutes, each=False):
        a = read(); lv = []
        for i in range(int(minutes * 6)):
            run(10); b = read(); lv.append((b["petroleum-gas"], b["light-oil"]))
        m = (b["tick"] - a["tick"]) / 3600
        made = " ".join(f"{n[5:]}={(b[n] - a.get(n, 0)) / m:.1f}" for n in sorted(b) if n.startswith("made."))
        st = " ".join(f"{n[3:]}x{b[n]}" for n in sorted(b) if n.startswith("st."))
        g, l = [v for v, _ in lv], [v for _, v in lv]
        print(f"{label} {m:.1f}min | per min: {made} | gas tank % min {min(g)} mean {sum(g) / len(g):.0f} max {max(g)} | light % min {min(l)} mean {sum(l) / len(l):.0f} max {max(l)}\n    now {st}", flush=True)
    if step == "gassetup":
        path = make("gas", 1)
        fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
        lua("launch_tech"); lua("ground", "44,40", 96, 45)
        print(fk("paste", path, "@40,40", "--sim", "--folder", B).strip().splitlines()[-1][:160])
        print(lua("acid_feed", "G", "pipe:water@40,58", "pipe:crude-oil@40,60", "out:-@40,77").strip()); print(lua("launch_power", "38,37", "41,39", "47,39", "52,39").strip())
    elif step == "gasrun":
        for i in range(int(sys.argv[3]) if len(sys.argv) > 3 else 3): gwindow("fuel taking", 10)
        lua("launch_mode", "cut", "space-science-pack@40,0")  if False else None
    elif step == "gasstop":
        lua("launch_stopfuel", "40,77", "stop"); [gwindow("fuel not taken (nothing else takes gas)", 10) for _ in range(3)]
        lua("launch_stopfuel", "40,77", "go"); gwindow("fuel taken again", 2); gwindow("then", 5)
elif step == "stop":
    fk("sim", "stop", "--folder", B)
