"""drawp.py PART WORLD X0 Y0 X1 Y1: a part's cells over what stands (letters: the part's own)"""
import sys; sys.path.insert(0,'C:/fk/tern')
from tern import *
import tern
from tern import mouths
n,w,x0,y0,x1,y1=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:7]); W=load_world(w); l=read_layout(f'out/{n}.fkp'); own={}; M=mouths(W)
for k,e in l.entities.items():
    if k.startswith('+st'): continue
    for c in l.cells(CAT,e): own[c]={'transport-belt':'b','pipe':'o','pipe-to-ground':'q','underground-belt':'u','small-electric-pole':'P'}.get(e.name,'M')
print('     '+''.join(str((x//10)%10) if x%10==0 else ' ' for x in range(x0,x1)))
for y in range(y0,y1): print(f'{y:4d} '+''.join(own.get((x,y)) or ('#' if (x,y) in W.cells else 't' if (x,y) in TREES else 'R' if (x,y) in ROCKS or (x,y) in tern.WATER else 'm' if (x,y) in M else ',' if (x,y) in W.pipeguard() else '.') for x in range(x0,x1)))
