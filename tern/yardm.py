"""yardm.py: the mine maker cut out of the yard (sulfur, explosives, mines, their water and gas), to stand before the rest of it"""
from tern import *
l=read_layout('out/b_yard.fkp')
def want(k,e):
    x,y=l.xy(e); h=k.split('/')[0]
    if h in ('sul','exp','mine','minec','wat','w','gas','~water','~gas'): return True
    if 'pole' in e.name: return 98<=x<=114 and 42<=y<=60 or 110<=x<=128 and 41<=y<=53
    if 'belt' in e.name: return 112<=x<=125 and 45<=y<=48
    return 'inserter' in e.name and ((105<=x<=107 and 45<=y<=47) or (110==x and 43<=y<=47) or (112==x and y==47) or (125==x and y==44))
own={k:e for k,e in l.entities.items() if want(k,e)}
write_layout(l._replace(entities=own,wires=tuple(w for w in l.wires if w.a.split('.')[0] in own and w.b.split('.')[0] in own)),'out/yardm.fkp')
import collections; print(collections.Counter(e.name for e in own.values()))
for k,e in own.items():
    if 'inserter' in e.name or 'pole' in e.name: print(k,e.name,l.xy(e))
