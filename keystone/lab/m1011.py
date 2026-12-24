"""m1011_bench.plan: M10 and M11 as their plans have them, from the save m6s, without guns and ships; what the planets give is lent, and what M10 makes on the benches. python3.12 keystone/lab/m1011.py (after lab/m10bench.py)"""
import os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = lambda f: open(os.path.join(H, f)).read().split("\n")
DROP = ("creep.lua", "guns12.fkp", "lua/arm.lua", "cargo_yard", "request @38", "gun-turret >= 12")
a = [l for l in R("m10_bench.plan") if not any(w in l for w in DROP)]; a = a[:next(k for k, l in enumerate(a) if l.startswith("end "))]
b = [l for l in R("m11.plan") if not any(w in l for w in DROP) and not l.startswith(("from ", "#", "end ", "on "))]
b = [re.sub(r"^(\s*)at \+(1|3|12)m$", r"\1at +5s", l) for l in b]
b = [l.replace("made requester-chest >= 116", "have requester-chest >= 41") for l in b]
i = 0
while i < len(b) - 1:      # a block whose last line waits for nothing any more, or with nothing left in it
    if b[i + 1].strip() == "]" and re.match(r"\s*(at \+|when )", b[i]): del b[i]; i = max(i - 1, 0)
    elif b[i + 1].strip() == "]" and b[i].startswith("["): del b[i:i + 2]; i = max(i - 1, 0)
    else: i += 1
names = set(re.findall(r"^\s*(\w+): paste", "\n".join(b), re.M)); b = [re.sub(r"\b(built|done) (\w+)", lambda m: f"{m[1]} n{m[2]}" if m[2] in names else m[0], re.sub(r"^(\s*)(\w+): paste", r"\1n\2: paste", l)) for l in b]
lend = ["paste out/mall_up.fkp @0,0 ghosts", "game --file lua/peace.lua 130,-300,460,-60 20,-160,190,-60", "game --file lua/know.lua fast-inserter logistics-2 productivity-module electric-energy-accumulators advanced-material-processing-2 railway robotics logistic-robotics low-density-structure production-science-pack utility-science-pack rocket-fuel concrete automation-3 circuit-network repair-pack speed-module speed-module-2 space-science-pack nuclear-power kovarex-enrichment-process rocketry",
  "game --file lua/lend.lua 283,190 foundry=18 calcite=2000 electromagnetic-plant=12 heavy-oil-barrel=24 centrifuge=4 uranium-fuel-cell=100", "game --file lua/lend.lua 283,194 requester-chest=60"]
out = a + ["[ when built c1 and built c2", "  at +5m", *("  " + l for l in lend), "  (", *("    " + l for l in b if l), "  )", "]", "on keep repeat 1m when alert no-research do research mining-productivity-2 mining-productivity-3", "end +600m", ""]
open(os.path.join(H, "m1011_bench.plan"), "w").write("\n".join(out)); print(len(out), "lines")
# M11 alone, from the save the first half leaves (m10b, all of M10 standing)
out = ["# bench: M11 as its plan has it, from the save m10b (written by lab/m1011.py)", "from m10b", *lend, *[l for l in b if l], "on keep repeat 1m when alert no-research do research mining-productivity-2 mining-productivity-3", "end +600m", ""]
open(os.path.join(H, "m11_bench.plan"), "w").write("\n".join(out)); print(len(out), "lines")
