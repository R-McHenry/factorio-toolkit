"""The studies in the order the opening needs them, with cost and what each unlocks:  PYTHONPATH=. python3.12 keystone/opening/studies.py"""
from fk.api import technologies
T=technologies()
known={"electronics","steam-power","worker-robots-speed-1","worker-robots-storage-1"}
NAMES={"automation-science-pack":"R","logistic-science-pack":"G","chemical-science-pack":"B","military-science-pack":"M"}
def walk(n,out):
    if n in known or n in out: return
    for p in T[n].prerequisites: walk(p,out)
    out.append(n)
goal=["automation","electric-mining-drill","steel-processing","logistics","logistic-science-pack","fast-inserter","advanced-material-processing","electric-energy-distribution-1","logistics-2","gun-turret",
"plastics","advanced-circuit","sulfur-processing","chemical-science-pack","advanced-oil-processing","lubricant","construction-robotics","logistic-robotics","military-science-pack","rocketry","explosives"]
seen=[]
tot={}
for g in goal:
    o=[]; walk(g,o)
    new=[n for n in o if n not in seen]
    for n in new:
        t=T[n]; seen.append(n)
        u=t.unit
        cost=" ".join(f"{u['count']}{NAMES.get(k,k)}" for k in u['ingredients']) if u else f"trigger {t.trigger}"
        if u:
            for k,v in u['ingredients'].items(): tot[NAMES.get(k,k)]=tot.get(NAMES.get(k,k),0)+u['count']*v
        print(f"{n:32s} {cost:22s} -> {', '.join(t.unlocks)[:110]}")
    print("   == through", g, tot)
