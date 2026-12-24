#!/bin/bash
# rate.sh: what the bench's machines make in the next minute, by district, with the iron in it
export PYTHONPATH='C:\fk' B=${1:-'C:\fk\.game\tern-bench'}
python -m fk game --sim --folder "$B" --file crafts.lua > cr0.txt;  timeout 100 python -m fk sim run 60s --folder "$B" >/dev/null; python -m fk game --sim --folder "$B" --file crafts.lua > cr1.txt; python - <<'P'
r0={tuple(l.split()[:3]):int(l.split()[3]) for l in open('cr0.txt') if len(l.split())==4}
r1={tuple(l.split()[:3]):int(l.split()[3]) for l in open('cr1.txt') if len(l.split())==4}
fe={'iron-gear-wheel':2,'transport-belt':1,'inserter':1,'electronic-circuit':1,'electric-mining-drill':10,'assembling-machine-1':9,'pipe':1,'steel-plate':5,'underground-belt':10,'splitter':5,'pipe-to-ground':5,'long-handed-inserter':1,'fast-inserter':2,'burner-mining-drill':3,'gun-turret':20,'firearm-magazine':4}
from collections import defaultdict
U=defaultdict(lambda:[0,0]); Z=defaultdict(int)
for k,v in r1.items():
    d=v-r0.get(k,0)
    if d<=0: continue
    x,y,n=float(k[0]),float(k[1]),k[2]
    z='mall' if 5<x<46 and 34<y<50 else 'sci' if 33<x<78 and 0<y<23 else 'cir' if x<5 and y<30 and y>5 else 'makers' if 8<x<24 and -12<y<14 else 'south' if y>62 and x>8 else 'blue' if x>78 else 'west'
    U[(z,n)][0]+=d; U[(z,n)][1]+=d*fe.get(n,0); Z[z]+=d*fe.get(n,0)
print('; '.join(f'{k[0]} {k[1]} {v[0]}={v[1]}fe' for k,v in sorted(U.items(),key=lambda q:-q[1][1]))); print(dict(Z))
P
