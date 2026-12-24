"""mwest.py: mines along the west edge of the base, where the network's robots reach and replace them (its ports build to x=-47 for
y<63 and to x=-37 beyond), two staggered files; those whose cell is taken are left out"""
from tern import *
W=load_world('b9')
occ=set(W.cells)|set(WATER)|set(ROCKS)|set(TREES)
out=[]
for y in range(-28,62,3):
    x=-46 if y//3%2 else -43
    for xx in (x,x-1,x+1,x+2,x+3,x+4):
        if (xx,y) not in occ: out.append((xx,y)); break
for y in range(63,96,3):
    x=-36 if y//3%2 else -33
    for xx in (x,x+1,x+2):
        if (xx,y) not in occ: out.append((xx,y)); break
open('ents/mwest.ent','w').write(''.join(f'land-mine {x},{y}\n' for x,y in out)); print(len(out),out)
open('b_mwest.fk','w').write('# mines along the west edge (mwest.py)\nl = Literal<file="ents/mwest.ent"> @(0, 0)\n')
d=elaborate('b_mwest.fk'); write_layout(standing_layout(d),'out/mwest.fkp')
