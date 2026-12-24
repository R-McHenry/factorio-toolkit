"""run_scout.plan: Fulgora's second half and all of Gleba by their plans' own lines, from raid2's last save (Fulgora's yard standing); what home's benches make for the trips is lent. To find what is wrong with these stages before the chain gets there. python3.12 keystone/lab/scout.py"""
import os, re
from collections import Counter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = lambda f: open(os.path.join(H, f)).read()
lend = Counter()
for planet, trips in (("fulgora", "234"), ("gleba", "1234")):
    t = R(f"out/cargo_{planet}.lua"); far = set(re.findall(r'\["([\w-]+)"\] = "(?!nauvis)', t[t.index("local FROM = "):t.index("\n", t.index("local FROM = "))]))
    for k in trips:
        m = re.search(r'\["%s"\] = \{([^}]*)\}' % k, t)
        for item, n in re.findall(r'\["([\w-]+)"\] = (\d+)', m[1]):
            if item not in far: lend[item] += int(n)
f = R("fulgora.plan").split("\n"); a = next(i for i, l in enumerate(f) if "carry logistic-robot 10 in @14,-6" in l); b = next(i for i, l in enumerate(f) if l.strip() == "save fulgora")
g = R("gleba.plan").split("\n"); c = next(i for i, l in enumerate(g) if l.startswith("[ when research planet-discovery-gleba")); d = next(i for i, l in enumerate(g) if i > c and l == "]")
G = [g[c].replace("[ when", "[ when built scoutf and")] + g[c + 1:d + 1]
i = b; f[b:b] = ["  scoutf: paste out/iron_share.fkp @0,0 ghosts force"]
out = ["# scout (written by lab/scout.py)", "from r2end", "game --file lua/benchstore.lua 209,10 " + " ".join(f"{k}={int(n * 1.2) + 2}" for k, n in lend.items()), "[", *f[a:b + 2], "]", *G, *[l for l in g if l.startswith("on ") and not l.startswith("on tour")], "end +2400m", ""]
open(f"{H}/run_scout.plan", "w").write("\n".join(out)); print(len(out), "lines", sum(lend.values()), "goods")
