import json
base = {"none": {"inserter": .857, "long-handed-inserter": 1.2, "fast-inserter": 2.5, "bulk-inserter": 2.5},
        "all": {"inserter": 2.791, "long-handed-inserter": 3.636, "fast-inserter": 6.0, "bulk-inserter": 6.923}}
rows = []
for d in ("none2", "all2"):
    j = json.load(open(d + "/result.json"))
    for c in j["cases"]:
        if c["load"] <= 0: continue
        rows.append((j["research"], c["arm"], c["load"], c["ins_got"], 7.5 - c["load"]))
def model(b, f, p): 
    if f <= 0: return 0
    return (b ** -p + f ** -p) ** (-1 / p)
for p in (2, 2.5, 3, 3.5, 4, 5, 6, 8, 100):
    errs = [(model(base[r][a], f, p) - g) / g for r, a, L, g, f in rows]
    import statistics
    print(p, "mean", round(statistics.mean(errs), 3), "rms", round((sum(e*e for e in errs)/len(errs))**.5, 3), "max", round(max(errs, key=abs), 3))
p = 3
for r, a, L, g, f in rows:
    print(f"{r:<5}{a:<22}{L:6.2f} got {g:6.3f} model {model(base[r][a], f, p):6.3f} min {min(base[r][a], f):6.3f}")
