"""Studies, iron a minute and idle stock of a play record:  python3.12 keystone/opening/east/report.py RECORD [EVERY]"""
import json, sys
from collections import Counter

def rows(path):
    for line in open(path, encoding="utf-8"):
        try:
            yield json.loads(line)
        except ValueError:
            return

def main(path, step=5):
    iv, cap = {}, {}
    for r in rows(path):
        if r.get("row") in ("interval", "capital"):
            (iv if r["row"] == "interval" else cap)[round(r["tick"] / 3600)] = r
    study = {}
    for m in sorted(iv):
        for s in iv[m]["research"][2]:
            study.setdefault(s, m)
    print("studies:", ", ".join(f"{s} {m}" for s, m in sorted(study.items(), key=lambda x: x[1])))
    print("min | iron/min copper steel | red green mil | rocket | idle iron copper steel brick coal | res")
    prev = 0
    for m in sorted(iv):
        if m % step:
            continue
        a, p = iv[m]["made"], iv.get(m - step, {}).get("made", {})
        d = lambda i: (a.get(i, 0) - p.get(i, 0)) / step
        h = Counter()
        c = cap.get(m) or cap.get(max((k for k in cap if k <= m), default=0), None)
        for kind, items in (c["items"].get("chests", {}) if c else {}).items():
            if kind != "requester-chest":
                h.update(items)
        print(f"{m:3d} | {d('iron-plate'):6.0f} {d('copper-plate'):5.0f} {d('steel-plate'):4.0f} | {d('automation-science-pack'):3.0f} {d('logistic-science-pack'):3.0f} {d('military-science-pack'):3.0f} | "
              f"{a.get('rocket',0):4.0f} | {h['iron-plate']:6.0f} {h['copper-plate']:5.0f} {h['steel-plate']:4.0f} {h['stone-brick']:5.0f} {h['coal']:4.0f} | {iv[m]['research'][0]}")

if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
