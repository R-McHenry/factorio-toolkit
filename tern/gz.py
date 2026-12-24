"""which layout each ghost of gh_X.txt belongs to"""
import sys
from tern import *
from collections import defaultdict,Counter
names='b_coal b_fe1 b_cu1 b_coal2 b_cell b_fe1w b_fe2 b_fem b_cu1w b_cu2m b_cir b_msteel b_brick b_fe3 b_fe4 b_fes b_steel b_sci b_taps b_labs b_labs2 b_pipes b_plant2 b_port b_blue b_packs b_oil o_mall_a4 o_mall_b4 b_yard b_port2 b_ncu'.split()
own={}
for n in names:
    try: l=read_layout(f'out/{n}.fkp')
    except Exception as e: print(n,e); continue
    for k,e in l.entities.items():
        if k.startswith('+stands'): continue
        x,y=l.xy(e); own.setdefault((e.name,round(x),round(y)),n)
for f in sys.argv[1:]:
    C=defaultdict(Counter)
    for q in open(f'gh_{f}.txt'):
        n,x,y=q.split(); x=float(x); y=float(y); hit=None
        for dx in (0,-.5,.5,-1,1):
            for dy in (0,-.5,.5,-1,1):
                hit=hit or own.get((n,round(x+dx-.01),round(y+dy-.01)))
        C[hit][n]+=1
    print(f); [print('  ',k,dict(v)) for k,v in C.items()]
