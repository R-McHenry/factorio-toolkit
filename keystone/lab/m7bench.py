"""m7_bench.plan: m7.plan's landing from the save m6s with every trip's goods, the military science and the reactor's cells lent. python3.12 keystone/lab/m7bench.py"""
import re, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(H + "/m7.plan").read().split("\n"); src = open(H + "/out/cargo_vulcanus.lua").read()
trips = {m[1]: {a: int(b) for a, b in re.findall(r'\["([\w-]+)"\] = (\d+)', m[2])} for m in re.finditer(r'\["(\w+)"\] = \{((?:\["[\w-]+"\] = \d+(?:, )?)+)\}', src)}
def lend(tr, chests=("109,13", "109,18", "113,8", "98,85")):
    it = list(trips[tr].items()); k = -(-len(it) // len(chests))
    return [f"  game --file lua/lend.lua {c} " + " ".join(f"{a}={n}" for a, n in it[i * k:(i + 1) * k]) for i, c in enumerate(chests) if it[i * k:(i + 1) * k]]
i = next(k for k, l in enumerate(t) if "ship asks for its own" in l); j = next(k for k, l in enumerate(t) if l.startswith("on keep"))
out = ["# bench: Vulcanus from the save m6s, goods and military science lent (written by lab/m7bench.py)", "from m6s", "game --file lua/know.lua physical-projectile-damage-3 weapon-shooting-speed-4 physical-projectile-damage-4 logistic-system"] + [l.strip() for l in lend("own") + lend("1")]
for l in t[i:j]:
    out.append(l)
    for n in "234":
        if f"pad=-10,-42 trip={n}" in l: out += lend(n)
open(H + "/m7_bench.plan", "w").write("\n".join(out + ["on parts repeat 1m when time > 0 do game --file lua/rockets.lua"] + t[j:]))
