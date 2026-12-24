"""ram_bench.plan: Ram's yard by her own plan (ram.plan) on the base M11 leaves, from the bench's save m11full; what Aquilo and Gleba send is lent, the studies are known. python3.12 keystone/lab/rambench.py"""
import os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(H, ".."), os.path.join(H, "lab")]
from techs import T, closure
know = [n for n in closure([n for n in T if n.endswith("solar-system-edge")])] + "rocket-turret railgun efficiency-module stronger-explosives-3 stronger-explosives-4 physical-projectile-damage-6 weapon-shooting-speed-6 military-science-pack".split()
at = sys.argv[1] if len(sys.argv) > 1 else "268,30"
b = open(f"{H}/ram.plan").read().split("\n"); b = [l for l in b if not l.startswith(("#", "from "))]
i = next(k for k, l in enumerate(b) if l.startswith("[ # Aquilo's")); j = next(k for k in range(i, len(b)) if b[k] == "]"); b = b[:i] + b[j + 1:]
b = [l.replace("platform-4", "platform-3").replace("starter-pack >= 4", "starter-pack >= 3") for l in b]
out = ["# bench: Ram's yard on M11's base (written by lab/rambench.py)", "from m11full2", "game --file lua/peace.lua 130,-300,460,-60 20,-160,190,-60", "game --file lua/know.lua " + " ".join(dict.fromkeys(know)),
  f"game --file lua/benchstore.lua {at} railgun-turret=40 ice=7200 carbon=600 carbon-fiber=1000 uranium-fuel-cell=60 calcite=2000 iron-ore=600", *b[:-2], "on lime repeat 60m when time > 0 do game --file lua/lend.lua 113,8 calcite=1000", "end +900m", ""]
open(f"{H}/ram_bench.plan", "w").write("\n".join(out)); print(len(out), "lines")
