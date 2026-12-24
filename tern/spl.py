"""spl.py WORLD: every splitter of the compiled files with the belts it takes from and gives to, and
every belt that runs into nothing"""
import sys
from tern import *
W=load_world(sys.argv[1] if len(sys.argv)>1 else 'b2')
D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
B={}
for n,l in W.parts.items():
    for k,e in l.entities.items():
        if k.startswith('+stands'): continue
        if any(s in e.name for s in ('transport-belt','underground-belt','splitter')):
            for c in l.cells(CAT,e): B[tuple(c)]=(e.name,e.dir if hasattr(e,'dir') else e.piece.d if hasattr(e.piece,'d') else e.piece.rot,n,dict(e.attrs))
done=set()
for c,(name,d,n,a) in sorted(B.items()):
    dx,dy=D[d]
    if name=='splitter':
        o=B.get((c[0]+dx,c[1]+dy)); i=B.get((c[0]-dx,c[1]-dy))
        print('splitter',n,c,'dir',d,'in',i and (i[0][:5],i[1]) , 'out',o and (o[0][:5],o[1]))
    elif name=='transport-belt' or 'out' in str(a):
        if (c[0]+dx,c[1]+dy) not in B: print('   end',n,c,'dir',d)
