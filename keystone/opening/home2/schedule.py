"""When the studies would come, from minute 60, at the pack rates the second half is drawn for -> research.plan lines.
Red and green: 30 a minute to minute 70 (home's one line), 50 after (the second line built); blue 18 a minute from 8 minutes
after its pack is studied; black 10 a minute from 5 minutes after its pack is studied.  PYTHONPATH=. python3.12 schedule.py"""
from fk.api import technologies
T = technologies()
# (study, done already at minute 60 on home.plan) then the order of opening/studies.py
ORDER = ["advanced-material-processing", "electric-energy-distribution-1", "logistics-2", "gun-turret", "automation-2", "engine",
         "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-circuit", "sulfur-processing",
         "chemical-science-pack", "military", "military-2", "stone-wall", "military-science-pack", "explosives", "flammables",
         "advanced-oil-processing", "lubricant", "battery", "rocketry", "electric-engine", "robotics", "construction-robotics"]
rg_left = bl_left = 0
rg = blue = black = 0.0
start = 60.0
done = {}
def rate_rg(t): return 30 if t < 70 else 50
t = 60.0
queue = list(ORDER)
acc = {"R": 0.0, "B": 0.0, "M": 0.0}
while queue and t < 300:
    t += 0.1
    acc["R"] += rate_rg(t) * 0.1
    if "chemical-science-pack" in done and t > done["chemical-science-pack"] + 8: acc["B"] += 18 * 0.1
    if "military-science-pack" in done and t > done["military-science-pack"] + 5: acc["M"] += 10 * 0.1
    name = queue[0]; u = T[name].unit
    if u is None:
        done[name] = t; queue.pop(0); continue
    need = {"R": u["count"] if "automation-science-pack" in u["ingredients"] else 0,
            "B": u["count"] if "chemical-science-pack" in u["ingredients"] else 0,
            "M": u["count"] if "military-science-pack" in u["ingredients"] else 0}
    if all(acc[k] >= need[k] for k in need):
        for k in need: acc[k] -= need[k]
        done[name] = t; queue.pop(0)
    else:
        # packs of a kind the head does not ask for wait in the labs' stores, but not without end
        for k in acc: acc[k] = min(acc[k], 400)
for n in ORDER:
    print(f"{done.get(n, -1):6.0f}  {n}")
