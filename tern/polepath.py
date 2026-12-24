"""the shortest chain of small poles (7 tiles a step) from any standing pole of a world to a cell, over ground free of the world, cliffs and given files
polepath.py WORLD X Y FILE,FILE..."""
import sys,math
from tern import *
import tern
for f in ('ground_e.txt','ground_n2.txt'):
    E=read_terrain(f); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
W=load_world(sys.argv[1]); X,Y=int(sys.argv[2]),int(sys.argv[3]); fs=sys.argv[4].split(',') if len(sys.argv)>4 else []
B=set(W.cells)|set(tern.WATER); skip=set()
for n in fs:
    l=read_layout(f'out/{n}.fkp')
    for k,e in l.entities.items():
        if k.startswith('+st'): continue
        B|={tuple(c) for c in l.cells(CAT,e)}
        if 'pole' in e.name: skip.add(l.xy(e))
    if n in W.parts: pass
P=[p[1:] for p in W.poles if p[1:] not in skip and abs(p[1]-X)<90 and abs(p[2]-Y)<90]
import heapq
R=7.3; Q=[(0,0,(X,Y),None)]; seen={}
D=[(a,b) for a in range(-7,8) for b in range(-7,8) if 9<math.hypot(a,b)**2<=R*R]
goal=None; S=set(P); c=0
while Q:
    d,_,u,v=heapq.heappop(Q)
    if u in seen: continue
    seen[u]=v
    if u in S: goal=u; break
    for a,b in D:
        w=(u[0]+a,u[1]+b)
        if w in seen or (w in B and w not in S) or max(abs(w[0]-X),abs(w[1]-Y))>90: continue
        c+=1; heapq.heappush(Q,(d+1,c,w,u))
o=[]; u=goal
while u: o.append(u); u=seen[u]
print('from',goal,'to',(X,Y),':',o)
