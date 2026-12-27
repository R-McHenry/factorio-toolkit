"""A play, five minutes a row: made a minute, power, pollution, idle stock in chests, share of the first piece's bill and
the studies; then the first minute the bill is whole and the studies are all in.   python3.12 keystone/opening/report.py RECORD.jsonl
Idle stock: everything in chests but the requester chests, unfolded to iron plates, copper plates, steel, circuits and brick
(bill_share.py's way). MW given: what all the steam turbines and solar panels of the kit's grid could make (20 MW + solar)."""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(HERE, "..", "bench"))
from bill import unfold, _recipes

BILL = {"iron-plate": 21159, "copper-plate": 154, "steel-plate": 1418, "electronic-circuit": 1638, "stone-brick": 1920, "stone": 215}
WORTH = {"iron-plate": 1, "copper-plate": 1, "steel-plate": 5, "electronic-circuit": 2.5, "stone-brick": 2, "stone": 1}
STUDIES = ("automation", "electric-mining-drill", "logistic-science-pack", "steel-processing", "logistics", "fast-inserter",
           "advanced-material-processing", "electric-energy-distribution-1", "logistics-2")
COLS = (("iron", "iron-plate"), ("cu", "copper-plate"), ("steel", "steel-plate"), ("brick", "stone-brick"),
        ("red", "automation-science-pack"), ("green", "logistic-science-pack"))


def rows(path):
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r.get("row") in ("interval", "capital"):
            yield r


def main(path, step=5):
    rec = _recipes()
    total = sum(BILL[k] * WORTH[k] for k in BILL)
    have = {}
    iv, cap = {}, {}
    for r in rows(path):
        m = round(r["tick"] / 3600)
        (iv if r["row"] == "interval" else cap)[m] = r
    bill_at = studies_at = None
    share = 0
    done = set()
    study_min = {}
    for m in sorted(iv):
        for s in iv[m]["research"][2]:
            study_min.setdefault(s, m)
    for m in sorted(cap):
        h = Counter()
        for kind, items in cap[m]["items"].get("chests", {}).items():
            if kind != "requester-chest":
                for item, n in items.items():
                    unfold(item, n, h, rec)
        have[m] = h
        share = sum(min(h[k], BILL[k]) * WORTH[k] for k in BILL) / total
        if bill_at is None and all(h[k] >= BILL[k] for k in BILL):
            bill_at = m
    if all(s in study_min for s in STUDIES):
        studies_at = max(study_min[s] for s in STUDIES)
    print("min |" + "".join(f" {c:>5}" for c, _ in COLS) + " |   MW  met | idle: iron    cu steel  circ brick | bill | pollution evo | studies done")
    prev = None
    for m in sorted(iv):
        if m % step:
            continue
        r, p = iv[m], iv.get(m - step)
        made = lambda i: (r["made"].get(i, 0) - (p["made"].get(i, 0) if p else 0)) / step
        grid = lambda x: sum(g["used"] for g in x["power"].values())
        mw = (grid(r) - (grid(p) if p else 0)) / (step * 60) / 1e6
        met = min((g["met"] for g in r["power"].values() if g["used"]), default=1)
        h = have.get(m) or have.get(max((k for k in have if k <= m), default=0), Counter())
        share = sum(min(h[k], BILL[k]) * WORTH[k] for k in BILL) / total
        new = [s for s, t in sorted(study_min.items(), key=lambda x: x[1]) if m - step < t <= m]
        print(f"{m:3d} |" + "".join(f" {made(i):5.0f}" for _, i in COLS) + f" | {mw:4.1f} {met:4.2f} | "
              + f"{h['iron-plate']:10,.0f} {h['copper-plate']:5,.0f} {h['steel-plate']:5,.0f} {h['electronic-circuit']:5,.0f} {h['stone-brick']:5,.0f} | {share:4.0%} | "
              + f"{r['pollution']:8,.0f} {r['evolution']:.3f} | " + " ".join(("*" if s in STUDIES else "") + s for s in new))
    print(f"bill whole in chests: {bill_at}    last needed study: {studies_at}    goal: {max(bill_at, studies_at) if bill_at and studies_at else None}")
    missing = [s for s in STUDIES if s not in study_min]
    print("studies missing:", missing, " studies at:", {s: study_min.get(s) for s in STUDIES})


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
