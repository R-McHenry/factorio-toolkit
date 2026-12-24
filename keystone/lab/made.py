"""The counts the plan's bench orders wait for ("when made X >= N") against what all orders before them make in all. A mark at or below what was made earlier is met at once, and the order is never filled; one above the sum is waited for forever.
python3.12 keystone/lab/made.py [PLAN]   (blocks run beside each other: read it with that in mind)"""
import os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H, os.path.join(H, "..")]
from fk.api import *
import make_m6, make_m7
R = dict(make_m6.R); R.update(make_m7.R)
made, item, goods = {}, None, {}
for k, l in enumerate(open(sys.argv[1] if len(sys.argv) > 1 else H + "/run.plan"), 1):
    l = l.split(" #")[0].strip()
    if m := re.match(r"recipe @\S+ (?:assembling|chemical)\S* (\S+)", l): item, goods = m[1], {}
    elif item and (m := re.match(r"carry (\S+) (\d+) in", l)): goods[m[1]] = goods.get(m[1], 0) + int(m[2])
    elif item and (m := re.match(r"when (?:.* and )?made (\S+) >= (\d+)", l)) and m[1] == item:
        r = R.get(item, {}); n = max((goods[g] / a for g, a in r.items() if g in goods), default=None)
        old = made.get(item, 0); new = old + (n or 0); N = int(m[2]); made[item] = max(new, N)
        say = "" if n is None else "MET AT ONCE" if N <= old else "NEVER" if N > new + .01 else "short by %d" % (new - N) if N < new - .5 else "ok"
        if say != "ok": print(f"{k:5} {item:28} orders {n} after {old:g}, waits for {N}   {say or 'no recipe known'}")
