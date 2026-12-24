from tern import *
import time
force(research="none")
L=load_world('b10'); W=load_world('b7')
# (the older plan's copper road lies on the same ground and is not ordered any more)
gone=set()
for n in ('b_ncu','b_guns'):
    for k,e in (L.parts[n].entities.items() if n in L.parts else ()):
        if not k.startswith('+st'): gone|=set(L.parts[n].cells(CAT,e))
W.cells-=gone
W.parts={k:v for k,v in W.parts.items() if k not in ('b_ncu','b_guns')}
cab={(x,9) for x in range(-36,-21)}
t=time.time()
W.part('b_ncw','b_ncw.fk',pole='small-electric-pole',over=cab,free=W.reserved,keep=(set(L.cells)-gone)-cab,effort=Effort(ground=True,lanes=True))
print('seconds',round(time.time()-t))
save_world(W,'b11')
