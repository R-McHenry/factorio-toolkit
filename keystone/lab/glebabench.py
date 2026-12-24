"""gleba_bench.plan: gleba.plan from the spider's landing on, on the kit's bare start with what the run knows by then (ents/known.txt); what the pad asks for lands by itself. python3.12 keystone/lab/glebabench.py"""
import os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(H + "/gleba.plan").read().split("\n"); i = next(k for k, l in enumerate(t) if "yard1g: paste" in l); j = next(k for k, l in enumerate(t) if l.strip() == "save gleba")
trip = dict(re.findall(r'\["([\w-]+)"\] = (\d+)', next(l for l in open(H + "/out/cargo_gleba.lua") if l.strip().startswith('["1"]'))[8:])); trip["construction-robot"] = trip["logistic-robot"] = "0"
keep = [l for l in t[i:j] if not re.search(r"hub=swallow|route\.lua", l)]
saves = {"when built heat1g": "gl_yard", "when built works1g": "gl_clear", "when research biochamber": "gl_fields", "when built first1g": "gl_eggs", "when built cells1g": "gl_cells"}
out = ["# bench: Gleba from the landing on (written by lab/glebabench.py)", "from start", "game --file lua/glebaland.lua ready construction-robot=50 logistic-robot=10 " + open(H + "/ents/known.txt").read().strip(), "[ at +2s", "  game --file spider.lua deploy surface=gleba x=-102 y=-292 radius=6 label=spider-g", "  at +5s",
    "  game --file lua/glebaland.lua trunk " + " ".join(f"{a}={n}" for a, n in trip.items() if n != "0") + " logistic-robot=10"]
for l in keep:
    out.append(l)
    for k, n in saves.items():
        if l.strip().startswith(k): out.append("  save " + n)
open(H + "/gleba_bench.plan", "w").write("\n".join(out + ["  save gl_end", "]", "on fly repeat 1m when time > 0 do game --file lua/glebaland.lua fill", "end +600m", ""]))
