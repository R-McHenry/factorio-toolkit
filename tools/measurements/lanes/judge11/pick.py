"""(pick variant) Inserter picking from a lane loaded by other inserters upstream (realistic traffic).

python busy2.py RESEARCH OUTDIR [belt] [arms] [configs]

configs: "F.B;F.B;..." fast and basic upstream inserter counts (free supply, full pace).
Each fixture: belt east, upstream inserters at x=0.. dropping south onto the right lane,
the test inserter at x=9 dropping onto the same lane, the belt ending at an east port sunk at 30/s.
"""
import json
import os
import sys

sys.path.insert(0, r"C:\fk")
from fk import api  # noqa: E402

research = sys.argv[1]
out = sys.argv[2]
belt = sys.argv[3] if len(sys.argv) > 3 else "transport-belt"
arms = (sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] else
        ["inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter"])
cfg_text = (sys.argv[5] if len(sys.argv) > 5 else
            "0.0;0.1;0.2;0.3;0.4;0.5;0.6;0.7;1.0;2.0;1.2;1.3;1.4;2.1;2.2")
configs = [tuple(int(v) for v in c.split(".")) for c in cfg_text.split(";")]
os.makedirs(out, exist_ok=True)

ents, ports, nets, cases = [], [], [], []
W, TX = 14, 9
CAPS = {"inserter": 0.8, "long-handed-inserter": 1.15, "fast-inserter": 2.3, "bulk-inserter": 2.3}
if research == "all": CAPS = {"inserter": 2.5, "long-handed-inserter": 3.3, "fast-inserter": 5.4, "bulk-inserter": 6.2}
k = 0
for arm in arms:
    for nf, nb in configs:
        y0 = k * 9
        by = y0 + 4
        long = arm == "long-handed-inserter"
        cy = by + (4 if long else 2)
        ents.append(f"steel-chest {TX},{cy}")
        ents.append(f"{arm} {TX},{by + 2 if long else by + 1} N")
        for x in range(W):
            ents.append(f"{belt} {x},{by} E")
        names = []
        ups = ["fast-inserter"] * nf + ["inserter"] * nb
        for j, u in enumerate(ups):
            x = 1 + j
            ents.append(f"steel-chest {x},{y0 + 2}")
            ents.append(f"{u} {x},{y0 + 3} N")
            ports.append(f"port u{k}_{j}: in iron-plate @cells ({x}, {y0 + 2})")
            names.append(f"u{k}_{j}")
        ports.append(f"port t{k}: out iron-plate @cells ({TX}, {cy}) rate={CAPS[arm]}/s")
        ports.append(f"port o{k}: out iron-plate @({W - 1}, {by}, e) rate=30/s")
        nets.append(f"net n{k}: {', '.join(names)} -> t{k}, o{k}")
        cases.append({"k": k, "arm": arm, "nf": nf, "nb": nb, "ups": len(ups)})
        k += 1

with open(os.path.join(out, "fix.ent"), "w") as fh:
    fh.write("\n".join(ents) + "\n")
with open(os.path.join(out, "design.fk"), "w") as fh:
    fh.write('l = Literal<file="fix.ent"> @(0, 0)\n\n' + "\n".join(ports) + "\n\n"
             + "\n".join(nets) + "\n")

api.force(research=research)
design = api.elaborate(os.path.join(out, "design.fk"))
table = api.asks(design)
routed = api.route(design, api.standing_layout(design, None), table)
judged = api.judge(design, routed.layout, table, routed=routed)
jg = {r.port: r.got for r in judged.rows}
m = api.measure(design, routed.layout, table, research=research, ticks=3600, warmup=1800)
got = {r.port: r.got for r in m.rows}
for line in m.lines[:3]:
    print(line)
print(f"{'arm':<22} {'F.B':>4} {'load':>7} {'ins got':>8} {'judge':>7} {'out':>7}")
for c in cases:
    k = c["k"]
    c["load"] = sum(got.get(f".u{k}_{j}") or 0.0 for j in range(c["ups"]))
    c["ins_got"] = got.get(f".t{k}")
    c["judge_ins"] = jg.get(f".t{k}")
    c["out_got"] = got.get(f".o{k}")
    print(f"{c['arm']:<22} {c['nf']}.{c['nb']:<2} {c['load']:>7.3f} {c['ins_got'] or 0:>8.3f} "
          f"{c['judge_ins'] or 0:>7.3f} {c['out_got'] or 0:>7.3f}")
for f in m.findings:
    print("finding:", f.text() if hasattr(f, "text") else f)
with open(os.path.join(out, "result.json"), "w") as fh:
    json.dump({"research": research, "belt": belt, "cases": cases}, fh, indent=1)
