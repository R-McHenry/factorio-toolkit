"""Strength beside price, from the rows of a screen: report.py NAME [STAGE ...] -> a markdown table a stage, cheapest first.

``holds``: the largest wave every seed held, at every smaller size too. ``unhurt``: the largest in which at most one turret fell in all the seeds together.
``toll``: raw units one wave of the size takes, rounds, fire, energy, repair and what is put back, on average over the seeds that held."""
import json, os, sys
from bench import HERE, STAGES
from price import build, toll


def load(name): return [json.loads(l) for l in open(os.path.join(HERE, "results", name + ".jsonl"))]


def lines(rows, at=(100, 200, 400)):
    out = []
    for nm in dict.fromkeys(r["name"] for r in rows):
        mine = [r for r in rows if r["name"] == nm]
        sizes = sorted({r["n"] for r in mine})
        holds = unhurt = 0
        ok = clean = True
        for n in sizes:
            g = [r for r in mine if r["n"] == n]
            ok = ok and all(r["held"] for r in g)
            clean = clean and ok and sum(r["turrets"] for r in g) <= 1
            if ok: holds = n
            if clean: unhurt = n
        tolls = []
        for n in at:
            g = [toll(r, STAGES[r["stage"]]["ammo"]) for r in mine if r["n"] == n and r["held"]]
            tolls.append(round(sum(sum(t.values()) for t in g) / len(g)) if g else None)
        out.append(dict(name=nm, price=build(mine[0]), holds=holds, top=holds == sizes[-1], unhurt=unhurt, tolls=tolls))
    return sorted(out, key=lambda l: l["price"])


def markdown(ls, at=(100, 200, 400)):
    out = ["| Wall | Raw a tile | Unhurt by | Holds | " + " | ".join(f"Toll of {n}" for n in at) + " |", "|---" * (4 + len(at)) + "|"]
    for l in ls:
        out.append(f"| {l['name']} | {l['price']:.0f} | {l['unhurt'] or '-'} | {l['holds'] or '-'}{'+' if l['top'] else ''} | " + " | ".join("-" if t is None else str(t) for t in l["tolls"]) + " |")
    return "\n".join(out)


if __name__ == "__main__":
    rows = load(sys.argv[1])
    for st in sys.argv[2:] or list(dict.fromkeys(r["stage"] for r in rows)):
        print(f"\n**{st}** (evolution {STAGES[st]['evo']})\n"); print(markdown(lines([r for r in rows if r["stage"] == st])))
