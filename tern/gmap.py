"""gmap.py WORLD X0 Y0 X1 Y1: ground with the world's cells (#), the plan's other parts (o), water and rocks (R), trees (t), mouths (m), reserved (,)"""
import sys; sys.path.insert(0,'C:/fk/tern')
from tern import *
from tern import planned,WATER,mouths
W=load_world(sys.argv[1]); P=planned(('b_cur',)); M=mouths(W); x0,y0,x1,y1=map(int,sys.argv[2:6])
print('     '+''.join(str((x//10)%10) if x%10==0 else ' ' for x in range(x0,x1)))
for y in range(y0,y1): print(f'{y:4d} '+''.join('#' if (x,y) in W.cells else 'o' if (x,y) in P else 'R' if (x,y) in ROCKS or (x,y) in WATER else 't' if (x,y) in TREES else 'm' if (x,y) in M else ',' if (x,y) in W.reserved else '.' for x in range(x0,x1)))
