"""What ``strips.jsonl`` says: which depths of mines alone held, and what a wave took. A held size is one that all three seeds held."""
import collections, json, os
G = collections.defaultdict(list)
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strips.jsonl")):
    r = json.loads(l); G[r["evo"], r["stage"], int(r["ammo"].split()[1]), r["n"]].append(r)
for evo, st in sorted({k[:2] for k in G}):
    for rows in sorted({k[2] for k in G}):
        held = [n for n in (50, 100, 200, 400, 800) if G[evo, st, rows, n] and all(x["held"] for x in G[evo, st, rows, n])]
        if not G[evo, st, rows, 200]: continue
        gone = sum(x["lost"].get("land-mine", 0) for x in G[evo, st, rows, 200]) / 3
        stand = G[evo, st, rows, 200][0]["stands"]
        print(f"evolution {evo} research {st:5} {rows:2d} rows, {stand} mines, {1.5 * stand / 64:4.1f} raw a tile: holds {max(held, default=0):3d}; 200 took {gone:4.0f} mines, {1.5 * gone:4.0f} raw")
