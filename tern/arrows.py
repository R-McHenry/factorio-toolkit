"""arrows.py WORLD X0 Y0 X1 Y1: belts with the way they run, everything else as map.py shows it"""
import sys
from tern import *
w,x0,y0,x1,y1=sys.argv[1],*map(int,sys.argv[2:6]); W=load_world(w); own={}
A={0:'^',4:'>',8:'v',12:'<'}
L={'inserter':'i','fast-inserter':'i','long-handed-inserter':'l','pipe':'=','pipe-to-ground':'%','small-electric-pole':'p','medium-electric-pole':'P','requester-chest':'q','passive-provider-chest':'c','storage-chest':'c','roboport':'O'}
for n,l in W.parts.items():
    for k,e in l.entities.items():
        if k.startswith('+st'): continue
        import re; d=re.findall(r'-?\d+',repr(e.piece)); d=int(d[2]) if len(d)>2 else 0
        if e.name=='transport-belt': c=A.get(d,'?')
        elif e.name=='underground-belt': c={0:'n',4:'e',8:'s',12:'w'}.get(d,'U')
        elif e.name=='splitter': c='S'
        else: c=L.get(e.name,'#')
        for q in l.cells(CAT,e): own[q]=c
print('     '+''.join(str(abs(x)//10%10) if x%10==0 else ' ' for x in range(x0,x1+1)))
for y in range(y0,y1+1): print(f'{y:4d} '+''.join(own.get((x,y),'.') for x in range(x0,x1+1)))
