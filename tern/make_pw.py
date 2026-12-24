"""the eastern steam, on ground read from both terrain files"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b16'); t=time.time()
# the circuits come after, over the same coal: their drills' cells stay free of this part's poles
C=read_layout(os.path.join(HERE,'out','eci_cells.fkp'))
keep=mouths(W)|{c for k,e in C.entities.items() if not k.startswith('+st') for c in C.cells(CAT,e)}
W.part('b_pw','b_pw.fk',pole='small-electric-pole',free=W.reserved,keep=keep,effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b16p')
