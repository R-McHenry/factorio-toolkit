"""Which items the base's requester chests ask for that no provider chest is given, and what is offered: python lab/offers.py"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_all import ORDER
ARM = {"inserter": 1, "fast-inserter": 1, "bulk-inserter": 1, "burner-inserter": 1, "long-handed-inserter": 2}
at, hands, asks = {}, [], {}
for f in ORDER:
    p = os.path.join(OUT, f + ".fkp")
    if not os.path.exists(p):
        continue
    l = read_layout(p)
    for k, e in l.entities.items():
        a = dict(e.attrs)
        for c in l.cells(CAT, e):
            at[tuple(c)] = (e.name, a)
        if e.name in ARM:
            hands.append((l.xy(e), l.dir(e), ARM[e.name], a))
        if e.name == "requester-chest":
            v = a.get("request_filters")
            for s in (json.loads(v) if isinstance(v, str) else v or {"sections": []})["sections"]:
                for q in s["filters"]:
                    asks.setdefault(q["name"], []).append((f, l.xy(e)))
offers = {}
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
for (x, y), d, n, a in hands:
    dx, dy = STEP[(d or 0) % 16]
    put, take = at.get((x - n * dx, y - n * dy)), at.get((x + n * dx, y + n * dy))
    if a.get("logistic_condition") and "logistic" not in (put or ("",))[0] or put and put[0] == "passive-provider-chest":
        for key in ("logistic_condition",):
            v = a.get(key)
            v = json.loads(v) if isinstance(v, str) else v
            if v:
                offers.setdefault(v["first_signal"]["name"], []).append((x, y))
        if take and take[1].get("recipe"):
            offers.setdefault(take[1]["recipe"], []).append((x, y))
print("asked for, offered by nobody:", {k: v for k, v in sorted(asks.items()) if k not in offers})
print("offered:", *sorted(offers))
