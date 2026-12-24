"""dep.py RECORD MIN: the standing poles each pasted file leans on that no file pasted before it brings (read off a play's record)"""
import sys,re
from tern import *
seen={}; 
order=[]
for l in open(sys.argv[1],encoding='utf-8',errors='replace'):
    m=re.search(r'paste out/(\S+?)\.fkp @(-?\d+),(-?\d+)',l)
    if m and (m[1],m[2],m[3]) not in seen: seen[(m[1],m[2],m[3])]=1; order.append((m[1],int(m[2]),int(m[3]),l[:30]))
have=set()
for n,dx,dy,t in order:
    try: l=read_layout(f'out/{n}.fkp')
    except Exception: continue
    P={k:(l.xy(e)[0]+dx,l.xy(e)[1]+dy) for k,e in l.entities.items() if 'pole' in e.name}
    miss=[p for k,p in P.items() if k.startswith('+stands') and p not in have]
    if miss: print(n,t.strip(),'leans on',miss[:6],len(miss))
    have|={p for k,p in P.items() if not k.startswith('+stands')}
