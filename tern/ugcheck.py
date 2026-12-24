"""ugcheck.py: every underground belt of the plan's parts whose nearest partner in line belongs to another part"""
from tern import *
import re
D={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}; U={}; names=[]
for n in re.findall(r'paste out/([\w.]+)\.fkp @0,0 ghosts\n',open('tern.plan').read()):
    if n not in names and os.path.exists(f'out/{n}.fkp'): names.append(n)
for n in names:
    l=read_layout(f'out/{n}.fkp')
    for k,e in l.entities.items():
        if e.name in ('underground-belt','fast-underground-belt') and not k.startswith('+st'): U[tuple(l.xy(e))]=(int(l.dir(e) or 0),dict(e.attrs).get('ug'),n)
seen=set()
for (x,y),(d,u,n) in sorted(U.items()):
    g=1 if u=='in' else -1
    for i in range(1,6):
        q=(x+D[d][0]*i*g,y+D[d][1]*i*g)
        if q in U and U[q][0]==d:
            if U[q][1]==u or (U[q][2]!=n): print(n,(x,y),d,u,'meets',U[q][2],q,U[q][1])
            break
    else: print(n,(x,y),d,u,'alone')
