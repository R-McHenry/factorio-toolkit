"""the south-western copper: ore home on one belt, into the northern column and a second one"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_sw.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b19'); N=load_world('b11').parts['b_ncw']
# (poles that stand when it is built: the northern column's. All others stay out of its sight)
near={tuple(N.xy(e)) for k,e in N.entities.items() if 'electric-pole' in e.name and not k.startswith('+stands')}
W.hidden|={i for i,p in enumerate(W.poles) if p[1:] not in near or p[2]<-20}
# (the northern mine and its road are not built any more: their cells above the column are free)
road={c for k,e in N.entities.items() if not k.startswith('+st') and e.name!='small-electric-pole' and (N.xy(e)[1]<-21 or N.xy(e)[0]>=-38 and N.xy(e)[1]==-21) for c in N.cells(CAT,e)}
W.cells-=road
t=time.time()
W.part('b_csw','b_csw.fk',pole='small-electric-pole',free=W.reserved,keep=(mouths(W)|planned(('csw','b_csguard','b_reach','nc','b_nguard','o_','f_','l_','p1')))-road,effort=Effort(ground=True))
print('seconds',round(time.time()-t)); W.hidden=set(); save_world(W,'b20')
