import sys
from tern import *
w,x0,y0,x1,y1=sys.argv[1],*map(int,sys.argv[2:6])
W=load_world(w); own={}
L={'transport-belt':None,'underground-belt':'U','splitter':'S','inserter':'i','fast-inserter':'i','long-handed-inserter':'l','pipe':'=','pipe-to-ground':'%','small-electric-pole':'p','medium-electric-pole':'P','stone-furnace':'F','assembling-machine-1':'A','assembling-machine-2':'A','chemical-plant':'H','oil-refinery':'R','requester-chest':'q','passive-provider-chest':'c','storage-chest':'c','roboport':'O','electric-mining-drill':'D','lab':'L'}
for n,l in W.parts.items():
    for k,e in l.entities.items():
        if k.startswith('+st'): continue
        c=L.get(e.name,'#')
        if c is None:
            r=str(l.facing(e)) if hasattr(l,'facing') else '?'
            c={'N':'^','E':'>','S':'v','W':'<','0':'^','1':'>','2':'v','3':'<','4':'>','8':'v','12':'<'}.get(r,'b')
        for q in l.cells(CAT,e): own[q]=c
print('     '+''.join(str(x//10%10) if x%10==0 else ' ' for x in range(x0,x1+1))+'\n     '+''.join(str(x%10) for x in range(x0,x1+1)))
for y in range(y0,y1+1): print('%4d '%y+''.join(own.get((x,y),'o' if (x,y) in W.cells else '~' if (x,y) in WATER else 't' if (x,y) in TREES else 'r' if (x,y) in ROCKS else '.') for x in range(x0,x1+1)))
