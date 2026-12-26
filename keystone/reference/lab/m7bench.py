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
# the same from the save m7ready of that bench: rounds and guns aboard, the ship over Nauvis; the spider lies in a pod at home (a rehearsal's mishap) and is unfolded first
b = "\n".join(out + ["on parts repeat 1m when time > 0 do game --file lua/rockets.lua"] + t[j:]).split("\n"); k = next(i for i, l in enumerate(b) if l.startswith("[ when research physical"))
b[k] = "[ at +10s"; open(H + "/m7_late.plan", "w").write("\n".join(["# bench: the landing alone, from m7ready (written by lab/m7bench.py)", "from m7ready", "game --file spider.lua deploy surface=nauvis x=0 y=-10 radius=6 label=kit-spider"] + b[k:]).replace("  at +5m\n  at +2m\n  game --file spider.lua trash unrequested=yes", "  at +9m\n  game --file spider.lua trash unrequested=yes", 1).replace("firearm-magazine=750", "firearm-magazine=630"))

# and the fight alone, from the save m7block (the back rows stand loaded), with a look every five seconds
q = open(H + "/m7_late.plan").read(); k = q.index("  wh1: paste"); q2 = q[:k] + "  save m7block\n" + q[k:]; open(H + "/m7_late.plan", "w").write(q2.replace("\non parts", "\non look repeat 5s when done wh0 do game --file lua/vlook.lua\non parts", 1))
e = q.index("  game --file spider.lua go 14,-95 -12,-60", k); open(H + "/m7_fight.plan", "w").write("# bench: the first worm, from the save m7block (written by lab/m7bench.py)\nfrom m7block\n[ at +1s\n" + q[k:e] + "  save m7won\n]\non look repeat 5s when time > 0 do game --file lua/vlook.lua\nend +15m\n")

# and everything after the block: the bait, the works, the trips
a = open(H + "/m7_late.plan").read(); k = a.index("  save m7block\n") + len("  save m7block\n")
a = "\n".join(l for l in a[k:].split("\n") if not re.match(r"on (upv|boardv|downv|landv) ", l)).replace("done wh0", "time > 0")
open(H + "/m7_after.plan", "w").write("# bench: from the loaded block on (written by lab/m7bench.py)\nfrom m7block\ngame --file lua/lend.lua 98,85 radar=1 passive-provider-chest=10\ngame --file lua/know.lua physical-projectile-damage-5 repair-pack\ngame --file lua/jolt.lua nauvis on 60\non sky repeat 1m when time > 0 do game --file lua/hubfill.lua hub=swallow\n[ at +1s\n" + a.replace("  when built wt\n", "  when built wt\n  save m7guns\n").replace("  yard1: paste", "  save m7dead1\n  yard1: paste"))
