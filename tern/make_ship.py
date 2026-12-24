"""the ship, compiled on a platform's ground of its own: routes, wires, poles, and what the ground needs so that it closes in no space"""
import sys
from tern import *
from fk.api import *
force(research="none")
part=sys.argv[1] if len(sys.argv)>1 else 'b_ship'
d=elaborate(part+'.fk')
for f in d.findings: print(f.code,f.warning,f.msg[:200])
HUB={(x,y) for x in range(-4,4) for y in range(-4,4)}
base=standing_layout(d); t=asks(d)
r=route(d,base,t,options=Options(keep_off=frozenset(HUB),effort=Scoped(Effort(ground=True))))
j=judge(d,r.layout,t,routed=r); show(j)
w=place_wires(d,r.layout,pole='medium-electric-pole',keep_off=frozenset(HUB))
for f in w.findings: print('WIRE',f.code,f.msg[:200])
c=place_poles(w.layout,pole='medium-electric-pole',keep_off=frozenset(HUB))
for f in getattr(c,'findings',()): print('POLE',f.msg[:200])
l=merge(w.layout,c.layout) if hasattr(c,'layout') else w.layout
G=set(cells(l))|{(x,y) for x in range(-5,5) for y in range(-5,5)}
fronts=[]
for e in l.entities.values():
    if e.name=='asteroid-collector':
        x,y=l.xy(e); D=l.dir(e); fronts+=[(x+k,y-1) if D==0 else (x+1,y+k) if D==4 else (x+k,y+1) if D==8 else (x-1,y+k) for k in (-1,0,1)]
G-=set(fronts)
# islands of ground are joined to the hub's by the shortest straight way: a tile with nothing beside it is never laid
def isle(G):
    seen={(0,0)}; q=[(0,0)]
    while q:
        x,y=q.pop()
        for c in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if c in G and c not in seen: seen.add(c); q.append(c)
    return seen
BR=set()
while True:
    M=isle(G|BR); rest=(G|BR)-M
    if not rest: break
    a,b=min(((p,q) for p in rest for q in M),key=lambda t:abs(t[0][0]-t[1][0])+abs(t[0][1]-t[1][1]))
    (x,y),(u,v)=a,b
    while x!=u: x+=1 if u>x else -1; BR.add((x,y))
    while y!=v: y+=1 if v>y else -1; BR.add((x,y))
BR-=set(fronts); BR-=G; print('islands joined by',len(BR)); G|=BR
X=range(min(x for x,_ in G)-2,max(x for x,_ in G)+3); Y=range(min(y for _,y in G)-2,max(y for _,y in G)+3)
out={(X[0],Y[0])}; todo=[(X[0],Y[0])]
while todo:
    x,y=todo.pop()
    for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
        if q[0] in X and q[1] in Y and q not in G and q not in out: out.add(q); todo.append(q)
H=sorted(BR|{(x,y) for x in X for y in Y if (x,y) not in G and (x,y) not in out})
print('closed in',len(H),'ground',len(G)+len(H))
# the holes are floored by order (floor.lua), in runs of a row: `out/PART.floor` is its words
runs=[]
for x,y in sorted(H,key=lambda c:(c[1],c[0])):
    if runs and runs[-1][3]==y and runs[-1][2]==x-1: runs[-1][2]=x
    else: runs.append([x,y,x,y])
open(f'out/{part}.floor','w').write(' '.join(','.join(map(str,r)) for r in runs)); print(len(runs),'runs of floor')
write_exact(l,f'out/{part}.fkp'); print(bill(l))
