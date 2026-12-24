"""vmap.py FILE x0 y0 x1 y1 STEP: a coarse map of a terrain file: # lava, ^ cliff, letters ores, o rock, T tree"""
import sys
from fk.api import *
t=read_terrain(sys.argv[1]); x0,y0,x1,y1,s=map(int,sys.argv[2:7])
B=set().union(*[set(v) for v in t.blocked.values()]) if t.blocked else set(); R={}
for k,v in t.resources.items():
    for c in v: R[c]={'coal':'c','calcite':'l','tungsten-ore':'W','sulfuric-acid-geyser':'S','scrap':'s','stone':'t'}.get(k,'?')
C=set(t.cliffs); 
rk=set()
for v in (t.rocks.values() if hasattr(t.rocks,'values') else [t.rocks]):
    rk|=set(v)
for y in range(y0,y1,s):
    r=''
    for x in range(x0,x1,s):
        q=[(x+i,y+j) for i in range(s) for j in range(s)]
        n=sum(c in B for c in q); o=[R[c] for c in q if c in R]
        r+= o[0] if o else '#' if n*2>=len(q) else '^' if any(c in C for c in q) else 'o' if any(c in rk for c in q) else '.'
    print(f'{y:5d} {r}')
