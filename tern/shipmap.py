import sys
from tern import *
l=read_layout(sys.argv[1]); g={}
for k,e in l.entities.items():
    x,y=l.xy(e); b=CAT.box(e.name,(x,y),l.dir(e) or 0)
    for i in range(b[0],b[2]+1):
        for j in range(b[1],b[3]+1): g[i,j]={'transport-belt':'^' if '+fill' not in k else ':','inserter':'i','pipe':('f' if '~fuel' in k else 'o' if '~oxid' in k else 'w'),'pipe-to-ground':'%','medium-electric-pole':'P'}.get(e.name,{'gun-turret':'G','thruster':'T','solar-panel':'s','chemical-plant':'C','crusher':'c','asteroid-collector':'A','electric-furnace':'F','assembling-machine-2':'M'}.get(e.name,'?'))
for i in range(-4,4):
    for j in range(-4,4): g[i,j]='H'
X=[x for x,_ in g]; Y=[y for _,y in g]
for y in range(min(Y),max(Y)+1): print('%4d '%y+''.join(g.get((x,y),'.') for x in range(min(X),max(X)+1)))
