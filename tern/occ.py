"""occ.py X0 Y0 X1 Y1: every cell the plan's files take there: arrows are belts, p pole, # other, ~ water, t tree, * mine"""
import re,sys,os
from tern import *
import tern
x0,y0,x1,y1=map(int,sys.argv[1:5]); g={}
A={0:'^',4:'>',8:'v',12:'<',None:'^'}
seen=[]
for m in re.finditer(r'paste out/([\w.]+)\.fkp @(-?\d+),(-?\d+) ghosts\n',open('tern.plan').read()):
    if m[1] in seen: continue
    seen.append(m[1])
    try: l=read_layout(f'out/{m[1]}.fkp')
    except Exception: continue
    dx,dy=int(m[2]),int(m[3])
    for k,e in l.entities.items():
        c='*' if e.name=='land-mine' else 'p' if 'electric-pole' in e.name else A[l.dir(e)] if e.name=='transport-belt' else 'u' if 'underground-belt' in e.name else 'S' if 'splitter' in e.name else 'i' if 'inserter' in e.name else 'c' if 'chest' in e.name else '#'
        for a,b in l.cells(CAT,e): g[(a+dx,b+dy)]=c
W=set(tern.WATER)
print('     '+''.join(str(abs(x)//10%10) if x%10==0 else ' ' for x in range(x0,x1+1)))
for y in range(y0,y1+1): print('%4d '%y+''.join(g.get((x,y),'~' if (x,y) in W else 't' if (x,y) in tern.TREES else '.') for x in range(x0,x1+1)))
