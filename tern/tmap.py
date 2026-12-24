import sys
from fk.api import *
t=read_terrain('ground_e.txt'); x0,y0,x1,y1=map(int,sys.argv[1:5]); q=int(sys.argv[5]) if len(sys.argv)>5 else 1
B=frozenset(t.blocking()); C=frozenset(t.cliffs); T=frozenset(t.trees)
print('       '+''.join('|' if (x-x0)%(10*q)==0 else ' ' for x in range(x0,x1,q)))
for y in range(y0,y1,q):
    print(f'{y:6d} '+''.join('#' if any((x+i,y+j) in C for i in range(q) for j in range(q)) else '~' if any((x+i,y+j) in B for i in range(q) for j in range(q)) else 't' if any((x+i,y+j) in T for i in range(q) for j in range(q)) else '.' for x in range(x0,x1,q)))
