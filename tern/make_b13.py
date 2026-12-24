from tern import *
from doubles import doubles
import time
force(research="none")
L=load_world('b10'); W=load_world('b12'); g=set()
for n in ('b_ncu','b_guns','b_coal3'):
    for k,e in L.parts[n].entities.items():
        if not k.startswith('+st'): g|=set(L.parts[n].cells(CAT,e))
keep=set(L.cells)-g; W.cells-=g; t=time.time()
W.part('b_mallx','b_mallx.fk',pole='small-electric-pole',free=W.reserved,over={(64,70)},keep=keep-{(64,70)},effort=Effort(ground=True,lanes=True))
print('seconds',round(time.time()-t)); save_world(W,'b13')
for n,l in L.parts.items():
    if n not in W.parts and n not in ('b_ncu','b_guns','b_coal3'): W.parts[n]=l
for q,v in doubles(W,('b_mallx',)): print('  DOUBLE',q,v)
# the splitter and its belts alone: the whole part pasted again would set the slots' programs back to the first ones
l=read_layout('out/b_mallx.fkp')
write_layout(l._replace(entities={k:e for k,e in l.entities.items() if 'belt' in e.name or e.name=='splitter'},wires=()),'out/b_spurx.fkp')
