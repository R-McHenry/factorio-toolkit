"""draw.py PART x0 y0 x1 y1: a compiled part, belts as arrows"""
import sys
from tern import *
l=read_layout(f'out/{sys.argv[1]}.fkp'); x0,y0,x1,y1=map(int,sys.argv[2:6]); g={}
R={0:'^',4:'>',8:'v',12:'<'}
for k,e in l.entities.items():
    if k.startswith('+st'): continue
    for c in l.cells(CAT,e): g[c]={'underground-belt':'U','splitter':'S','inserter':'i','fast-inserter':'i','long-handed-inserter':'l','stone-furnace':'F','electric-mining-drill':'D','small-electric-pole':'p','medium-electric-pole':'P','assembling-machine-1':'A','assembling-machine-2':'A'}.get(e.name) or ({'N':'^','E':'>','S':'v','W':'<'}.get(str(getattr(e,'d',getattr(e,'dir',getattr(e,'direction','?')))),R.get(getattr(e,'direction',None),'b')) if 'belt' in e.name else '#')
print('     '+''.join(str(x//10%10) if x%10==0 else ' ' for x in range(x0,x1+1)))
for y in range(y0,y1+1): print('%4d '%y+''.join(g.get((x,y),'.') for x in range(x0,x1+1)))
