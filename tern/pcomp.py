"""pcomp.py PART: the pole network(s) of a part's file: own poles, standing ones, and what each group holds"""
import sys
from tern import *
l=read_layout(f'out/{sys.argv[1]}.fkp'); P={k:l.xy(e) for k,e in l.entities.items() if 'electric-pole' in e.name}
up={k:k for k in P}
def f(a):
    while up[a]!=a: up[a]=up[up[a]]; a=up[a]
    return a
for w in l.wires:
    a,b=[o.rsplit('.',1)[0] if o not in P else o for o in (w.a,w.b)]
    if a in P and b in P: up[f(a)]=f(b)
G={}
for k in P: G.setdefault(f(k),[]).append(k)
for g in sorted(G.values(),key=len,reverse=True)[:12]:
    o=[k for k in g if not k.startswith('+st')]; xs=[P[k] for k in g]; print(len(g),'own',len(o),'box',min(x for x,y in xs),min(y for x,y in xs),max(x for x,y in xs),max(y for x,y in xs),'e.g.',P[g[0]])
print(len(l.wires))
