"""Every study a plan names must exist: a wait for one that does not never ends (`--check` lets it pass). python3.12 keystone/lab/techcheck.py [PLAN]"""
import os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(H, ".."), os.path.join(H, "lab")]
from techs import T
bad = {}
for k, l in enumerate(open(sys.argv[1] if len(sys.argv) > 1 else H + "/run.plan"), 1):
    l = l.split(" #")[0].strip(); names = re.findall(r"(?:when|and|or) research ([a-z0-9-]+)", l)
    if m := re.search(r"(?:^|do )(?:game --file \S*first\.lua|research) (.*)", l): names += [w for w in m[1].split() if "=" not in w]
    for n in names:
        if n not in T: bad.setdefault(n, []).append(k)
print("no such study:" if bad else "all studies named exist", *(f"{n} (line {', '.join(map(str, k[:4]))})" for n, k in bad.items()))
