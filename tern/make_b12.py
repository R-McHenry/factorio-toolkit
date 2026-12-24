from tern import *
import time
force(research="none")
L=load_world('b10'); W=load_world('b11'); g=set()
for n in ('b_ncu','b_guns'):
    for k,e in L.parts[n].entities.items():
        if not k.startswith('+st'): g|=set(L.parts[n].cells(CAT,e))
keep=set(L.cells)-g
t=time.time()
W.part('b_west','b_west.fk',pole='small-electric-pole',free=W.reserved,over={(x,y) for x in range(-40,-36) for y in range(17,22)},keep=(keep|{(x,y) for x in range(-60,-47) for y in range(-20,80)})-{(x,y) for x in range(-40,-36) for y in range(17,22)},effort=Effort(ground=True))
W.part('b_blue3','b_blue3.fk',pole='small-electric-pole',free=W.reserved,keep=keep)
W.part('b_nguard','b_nguard.fk',poles=False,overlap_ok=True)
print('seconds',round(time.time()-t)); save_world(W,'b12')
from doubles import doubles
from tern import *
for n,l in L.parts.items():
    if n not in W.parts and n not in ('b_ncu','b_guns'): W.parts[n]=l
for q,v in doubles(W,('b_ncw','b_west','b_blue3','b_nguard')): print('  DOUBLE',q,v)
