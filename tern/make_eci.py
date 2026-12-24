"""the eastern circuits, on ground read from both terrain files"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b16p'); t=time.time()
W.part('b_eci','b_eci.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b17')
