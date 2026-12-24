import sys,os; from tern import *
g=read_terrain(sys.argv[1]); x0,y0,x1,y1=map(int,sys.argv[2:6])
R={}
for n,v in g.resources.items():
    for c,a in v.items(): R[c]=min(9,a//500)
w=set(g.blocking())|set(g.cliffs); t=set(g.trees); rk={c for v in g.rocks.values() for c in v}
print('      '+''.join(str(x//10%10) if x%10==0 else ' ' for x in range(x0,x1+1)))
for y in range(y0,y1+1): print('%5d '%y+''.join('~' if (x,y) in w else str(R[(x,y)]) if (x,y) in R else 'R' if (x,y) in rk else 't' if (x,y) in t else '.' for x in range(x0,x1+1)))
