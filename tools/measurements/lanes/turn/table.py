"""table.py: the README table from plain_*/result.json (delivered/s and share of the plain bound)."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
ARMS = [("fast-inserter", "fast"), ("inserter", "basic"), ("burner-inserter", "burner")]
COLS = [("straight", "straight"), ("turnR_N", "turn R, p0 side"), ("turnR_E", "turn R, far side"),
        ("turnL_S", "turn L"), ("before", "before turn"), ("after", "after turn")]
res = {a: json.load(open(os.path.join(D, f"plain_{a}", "result.json"))) for a, _ in ARMS}
def key(c):
    return (c["kind"], tuple(c["rates"]))
order = []
for c in res["fast-inserter"]:
    if key(c) not in order:
        order.append(key(c))
for a, an in ARMS:
    print(f"\n{an} (alone {res[a][0]['alone']:.3f}/s):\n")
    print("| traffic on the lane | made by | room | " + " | ".join(n for _, n in COLS) + " |")
    print("|---|---|---|" + "---|" * len(COLS))
    for kd in order:
        row = {c["pos"]: c for c in res[a] if key(c) == kd}
        c0 = row["straight"]
        made = {"none": "-", "ins": "fast hands " + "+".join(f"{r:g}" for r in kd[1]),
                "run": "packed run"}[kd[0]]
        cells = []
        for p, _ in COLS:
            c = row[p]
            cells.append(f"{c['drop']:.3f} ({100 * c['share']:.0f}%)")
        print(f"| {c0['traffic']:.3f} | {made} | {7.5 - c0['traffic']:.2f} | " + " | ".join(cells) + " |")
