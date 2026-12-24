"""pipemix.py WORLD x0 y0 x1 y1: which pipes of the world's parts touch, as components, and the nets each component carries"""
import sys,collections
from tern import *
W=load_world(sys.argv[1]); x0,y0,x1,y1=map(int,sys.argv[2:6]); P={}
D={'N':(0,-1),'E':(1,0),'S':(0,1),'W':(-1,0)}
nm={0:'N',4:'E',8:'S',12:'W'}
for part,l in W.parts.items():
    for k,e in l.entities.items():
        if e.name in('pipe','pipe-to-ground'):
            x,y=map(int,l.xy(e)); d=l.dir(e) or 0
            P[(x,y)]=(e.name,d if isinstance(d,str) else nm.get(int(d) if d is not None else 0,'N'),part,k,getattr(e,'net',None))
up={p:p for p in P}
def f(a):
    while up[a]!=a: up[a]=up[up[a]]; a=up[a]
    return a
def opens(p,d):
    n,dd,*_=P[p]; return n=='pipe' or dd==d
OP={'N':'S','S':'N','E':'W','W':'E'}; E=[]
for p in P:
    for d,(dx,dy) in D.items():
        q=(p[0]+dx,p[1]+dy)
        if q in P and opens(p,d) and opens(q,OP[d]): up[f(p)]=f(q); E.append((p,q))
    if P[p][0]=='pipe-to-ground':
        d=OP[P[p][1]]; dx,dy=D[d]
        for i in range(1,11):
            q=(p[0]+dx*i,p[1]+dy*i)
            if q in P and P[q][0]=='pipe-to-ground':
                if P[q][1]==d: up[f(p)]=f(q); E.append((p,q)); break
                if P[q][1]==OP[d]: break
C=collections.defaultdict(list)
for p in P: C[f(p)].append(p)
lab=lambda p: P[p][2]+':'+(str(P[p][4]) if P[p][4] else P[p][3].split('/')[0])
for r,c in C.items():
    if any(x0<=x<=x1 and y0<=y<=y1 for x,y in c):
        t=collections.Counter(lab(p) for p in c)
        if len(t)>1: print(len(c),dict(t))
s=set()
for p,q in E:
    if lab(p)<lab(q) and x0<=p[0]<=x1 and y0<=p[1]<=y1: s.add((lab(p),p,lab(q),q))
for t in sorted(s): print(t)
