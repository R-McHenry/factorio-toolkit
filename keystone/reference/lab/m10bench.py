"""m10_bench.plan: the launch yard on the base of the save m6s, everything it is built of lent and its studies known; what the yard makes is its own. python3.12 keystone/lab/m10bench.py"""
import os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t = open(H + "/m10.plan").read().split("\n")
i = next(k for k, l in enumerate(t) if l.startswith("[ # the ground")); j = next(k for k, l in enumerate(t) if l.startswith("on keep"))
L = [re.sub(r" and made oil-refinery >= 6|made rocket-silo >= 4", lambda m: "" if "oil" in m[0] else "time > 0m", l) for l in t[i:j] if "cargo_yard" not in l and "request @38" not in l]
lend = lambda c, **k: f"game --file lua/lend.lua {c} " + " ".join(f"{a.replace('_', '-')}={n}" for a, n in k.items())
out = ["# bench: the launch yard, from m6s, its goods lent (written by lab/m10bench.py)", "from m6s", "game --file lua/cellslent.lua", "lh: paste out/loops_home.fkp @0,0 ghosts", "game --file lua/jolt.lua nauvis on 80", "game --file lua/peace.lua 180,-300,460,-60", "game --file lua/know.lua coal-liquefaction foundry metallurgic-science-pack electromagnetic-plant", "paste out/coal_turn.fkp @0,0 ghosts force", "game --file lua/know.lua logistics-2 bulk-inserter inserter-capacity-bonus-1 inserter-capacity-bonus-2", 
    lend("283,190", oil_refinery=6, storage_tank=2, foundry=5, rocket_silo=3, calcite=1000), lend("283,194", electromagnetic_plant=18, offshore_pump=1, boiler=2, heavy_oil_barrel=12, chemical_plant=14, assembling_machine_2=20, requester_chest=8, passive_provider_chest=4, gun_turret=300)]
open(H + "/m10_bench.plan", "w").write("\n".join(out + L + ["end +300m", ""]))
