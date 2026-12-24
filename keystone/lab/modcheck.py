"""Compile a module's test at given sizes: python3.12 keystone/lab/modcheck.py NAME KEY=V,V,...   -> out in .game/mod/NAME-KEYV.fkp"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
name, (key, vals) = sys.argv[1], sys.argv[2].split("=")
force(research="all" if os.environ.get("KNOW") == "all" else os.environ.get("KNOW", "logistics").split(",")); os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True); bad = 0
for v in vals.split(","):
    d = elaborate(os.path.join(HERE, "modules", "tests", name + ".fk"), {key: int(v)}); t = asks(d)
    H = ("inserter", "long-handed-inserter", "fast-inserter")
    alone = tuple((n, Effort(lanes=False, ground=True, inserters=H, tier=os.environ.get("TIER", "transport-belt"))) for n in os.environ.get("ALONE", "").split(",") if n)      # ALONE=s/pi,s/ba: nets kept off shared belts (friction.md)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(nets=alone, default=Effort(lanes=True, ground=True, inserters=("inserter", "long-handed-inserter", "fast-inserter") + (("bulk-inserter", "stack-inserter") if os.environ.get("KNOW") == "all" else ()), tier=os.environ.get("TIER", "transport-belt"))))); j = judge(d, r.layout, t, routed=r)
    f = [x for x in (*d.findings, *j.findings) if not x.warning]; bad += bool(f) or not j.verdict.complete
    w = place_wires(d, r.layout, pole=POLE); f += [x for x in w.findings if not x.warning]; bad += bool(w.findings and f)
    c = place_poles(w.layout, pole=POLE, standing=[k for k, e in w.layout.entities.items() if is_pole(e)]); lay = plain_names(merge(w.layout, c.layout))
    write_layout(lay, os.path.join(ROOT, ".game", "mod", f"{name}-{key}{v}.fkp"))
    print(name, key, v, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces"); [print("   ", x.code, x.where, x.msg[:300]) for x in f if not (x.code == 'leak' and os.environ.get('NOLEAK'))][:12]
sys.exit(bool(bad))
