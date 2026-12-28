"""Writes mend.fkp: what stops home's endless takers, laid over what stands (from home/out's own parts, changed):
the iron passes the works first (the two trunks' splitters), the steel columns stop at 1,300 in store (their feed belts,
which the home play cut, come back with that condition; their top hands too), the plates' chests and copper's stop
too.   python3.12 keystone/opening/home2/mend.py"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "home", "out")

def cond(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},"
            "\"comparator\":\"<\",\"constant\":%d}'" % (item, n))
def lines(part):
    return [l for l in open(os.path.join(OUT, part + ".fkp")).read().split("\n") if l.startswith("e ")]

rows = []
# the splitters: trunk A's second one gives the works' side first (north of an eastward splitter is its left), trunk B's too
# the steel's guaranteed share: trunk A's second splitter keeps no side (as home.plan laid it), so steel column 0 takes half
# of what comes, the other half going on to the works, until 1,300 steel lie in store; trunk B's gives the works first
# (the gear wheels live on it), and column 2 gets what they leave
rows.append("e m/sb splitter 1,50 E output_priority=left")
rows.append("e m/f0 transport-belt 7,52 S" + cond("steel-plate", 1300))
rows.append("e m/f2 transport-belt 27,54 S" + cond("steel-plate", 1300))
# brick: the stone belt that feeds the brick furnaces stops at 2,200 bricks in store (their own hand stops at 2,000)
rows.append("e m/br transport-belt 55,-8 W" + cond("stone-brick", 2200))
for part in ("steel0", "steel1", "steel2"):
    for l in lines(part):
        if "steel-plate" in l:
            rows.append(re.sub(r'"constant":\d+', '"constant":1300', l))
for part, item, n in (("sinkA", "iron-plate", 12000), ("sinkF", "iron-plate", 12000), ("sinkC", "copper-plate", 1500)):
    for l in lines(part):
        if "inserter" in l:
            rows.append(re.sub(r" connect_to_logistic_network=\S+ logistic_condition='.*'", "", l) + cond(item, n))
open(os.path.join(HERE, "mend.fkp"), "w").write("\n".join(["fkp 3 mend"] + rows) + "\n")
print(len(rows))
