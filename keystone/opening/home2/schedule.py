"""When the studies would come, from minute 60, at the pack rates the second half is drawn for.
Red and green: 30 a minute to minute 70 (home's one line), 50 after; blue BLUE a minute from 8 minutes after its pack is
studied; black 10 a minute from 5 minutes after its pack.  PYTHONPATH=. python3.12 schedule.py [BLUE] [early]
`early`: logistics-2 moved up before construction robotics' chain ends, for the bill's 307 fast belts."""
import sys
from fk.api import technologies
T = technologies()
ORDER = ["automation-2", "engine", "fluid-handling", "oil-gathering", "oil-processing", "plastics", "advanced-circuit",
         "sulfur-processing", "chemical-science-pack", "advanced-material-processing", "battery", "gun-turret",
         "electric-energy-distribution-1", "advanced-oil-processing", "lubricant", "electric-engine", "robotics",
         "construction-robotics", "military", "military-2", "stone-wall", "military-science-pack", "explosives",
         "flammables", "rocketry", "logistics-2"]
# done by home.plan before or just after minute 60 are not listed; advanced-material-processing was in hand at 60
def schedule(blue, early=False):
    order = list(ORDER)
    if early:
        order.remove("logistics-2"); order.insert(order.index("advanced-oil-processing"), "logistics-2")
    done, acc, t, queue = {}, {"R": 0.0, "B": 0.0, "M": 0.0}, 60.0, list(order)
    while queue and t < 400:
        t += 0.1
        acc["R"] += (30 if t < 70 else 50) * 0.1
        if "chemical-science-pack" in done and t > done["chemical-science-pack"] + 8: acc["B"] += blue * 0.1
        if "military-science-pack" in done and t > done["military-science-pack"] + 5: acc["M"] += 10 * 0.1
        u = T[queue[0]].unit
        if u is None:
            done[queue.pop(0)] = t; continue
        need = {"R": u["count"] if "automation-science-pack" in u["ingredients"] else 0,
                "B": u["count"] if "chemical-science-pack" in u["ingredients"] else 0,
                "M": u["count"] if "military-science-pack" in u["ingredients"] else 0}
        if all(acc[k] >= need[k] for k in need):
            for k in need: acc[k] -= need[k]
            done[queue.pop(0)] = t
        else:
            for k in acc: acc[k] = min(acc[k], 400)
    return order, done

if __name__ == "__main__":
    early = "early" in sys.argv
    a, b = schedule(18, early)[1], schedule(30, early)[1]
    for n in schedule(18, early)[0]:
        print(f"{n:34s} {a[n]:5.0f} {b[n]:5.0f}")
