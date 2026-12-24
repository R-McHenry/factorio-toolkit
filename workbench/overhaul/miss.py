import sys
from book import *
raw=set(sys.argv[2].split(',')); c,how=costs(raw)
def miss(p,d=0,seen=set()):
    if p in c or d>7 or p in seen: return
    seen.add(p); print('  '*d+p, [ (r.name,[q for q in r.i if q not in c]) for r in BY[p]][:3] or 'no recipe on a machine')
    for r in BY[p][:2]:
        for q in r.i: miss(q,d+1)
miss(sys.argv[1])
