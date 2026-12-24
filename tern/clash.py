"""clash.py [PART ...]: every two files the plan pastes that want the same cell for different things (a road poured belts and pipes
into the science row's iron, and nothing had said that the two parts crossed)"""
import sys,re,collections
from tern import *
names=[]
for m in re.finditer(r'paste out/(\S+?)\.fkp @(-?\d+),(-?\d+)',open('tern.plan').read()):
    q=(m[1],int(m[2]),int(m[3]))
    if q not in names and q[0]!='nil': names.append(q)
whole={'efs':'b_efe','efb':'b_efe'}
at=collections.defaultdict(dict)
for n,dx,dy in names:
    try: l=read_layout(f'out/{n}.fkp')
    except Exception: continue
    g=re.sub(r'_\d+$','',n)
    for k,e in l.entities.items():
        if k.startswith('+st'): continue
        x,y=l.xy(e)
        for c in l.cells(CAT,e): at[(c[0]+dx,c[1]+dy)][g]=(e.name,x+dx,y+dy)
P=collections.defaultdict(list)
fam=lambda a: re.sub(r'(assembling-machine|fast-|long-handed-|small-|medium-)[-\d]*','',a)
for c,d in at.items():
    v=list(d.items())
    for i in range(len(v)):
        for j in range(i):
            a,b=v[j],v[i]
            if a[1]!=b[1] and not (fam(a[1][0])==fam(b[1][0]) and a[1][1:]==b[1][1:]): P[(a[0],b[0])].append((c,a[1][0],b[1][0]))
want=set(sys.argv[1:])
for (a,b),v in sorted(P.items(),key=lambda q:-len(q[1])):
    if not want or a in want or b in want: print(a,b,len(v),v[:2])
