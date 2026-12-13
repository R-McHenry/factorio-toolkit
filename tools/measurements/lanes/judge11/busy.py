"""Measure what an inserter drops onto a lane that already carries a metered flow.

python busy.py RESEARCH OUTDIR [belt] [arms] [rates]

One design of many fixtures, each: a belt running east, its right lane fed at the
west edge at a written rate (lane feed), a chest with an inserter dropping across
the belt onto that same right lane, the belt ending at an east edge port sunk at 30/s.
"""
import json
import os
import sys

sys.path.insert(0, r"C:\fk")
from fk import api  # noqa: E402

research = sys.argv[1]
out = sys.argv[2]
belt = sys.argv[3] if len(sys.argv) > 3 else "transport-belt"
arms = (sys.argv[4].split(",") if len(sys.argv) > 4 else
        ["inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter"])
lane_rate = api.facts.rates.belt_lane_rate(belt) if hasattr(api, "facts") else None
if lane_rate is None:
    from fk.facts import rates
    lane_rate = rates.belt_lane_rate(belt)
fracs = ([float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else
         [0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
os.makedirs(out, exist_ok=True)

ents, ports, nets, cases = [], [], [], []
W = 12
k = 0
for arm in arms:
    for f in fracs:
        y0 = k * 6
        by = y0 + 4
        long = arm == "long-handed-inserter"
        ents.append(f"steel-chest 6,{y0 + (0 if long else 2)}")
        ents.append(f"{arm} 6,{y0 + 2 if long else y0 + 3} N")
        for x in range(W):
            ents.append(f"{belt} {x},{by} E")
        names = []
        if f > 0:
            r = round(f * lane_rate, 3)
            ports.append(f"port f{k}: in iron-plate @(0, {by}, wR) rate={r}/s")
            names.append(f"f{k}")
        else:
            r = 0.0
        ports.append(f"port t{k}: in iron-plate @cells ({6}, {y0 + (0 if long else 2)})")
        names.append(f"t{k}")
        ports.append(f"port o{k}: out iron-plate @({W - 1}, {by}, e) rate=30/s")
        nets.append(f"net n{k}: {', '.join(names)} -> o{k}")
        cases.append({"k": k, "arm": arm, "feed": r, "frac": f})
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
for line in m.lines:
    print(line)
print(f"{'arm':<22} {'feed':>6} {'feed got':>8} {'ins got':>8} {'judge':>7} {'out':>7}")
for c in cases:
    k = c["k"]
    c["feed_got"] = got.get(f".f{k}")
    c["ins_got"] = got.get(f".t{k}")
    c["judge_ins"] = jg.get(f".t{k}")
    c["out_got"] = got.get(f".o{k}")
    print(f"{c['arm']:<22} {c['feed']:>6.2f} {c['feed_got'] or 0:>8.3f} {c['ins_got'] or 0:>8.3f} "
          f"{c['judge_ins'] or 0:>7.3f} {c['out_got'] or 0:>7.3f}")
for f in m.findings:
    print("finding:", f.text() if hasattr(f, "text") else f)
with open(os.path.join(out, "result.json"), "w") as fh:
    json.dump({"research": research, "belt": belt, "cases": cases}, fh, indent=1)
