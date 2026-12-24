"""two ports more on the far eastern chain"""
from tern import *
import tern
from tern import mouths
for f in ('ground_e.txt','ground_n2.txt'):
    E=read_terrain(os.path.join(HERE,f)); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
# (its power off what stands before the field does: the first field's grid. The steel works' cells of the last make are kept free, and that part is made again behind it)
W=load_world('b34'); H=set(W.hidden); E2={W.parts['b_eci2'].xy(e) for k,e in W.parts['b_eci2'].entities.items() if not k.startswith('+st')}; W.hidden={i for i,p in enumerate(W.poles) if not (470<p[1]<560 and -175<p[2]<-100) or p[1:] in E2}
S=read_layout('out/b_st2.fkp'); S={tuple(c) for k,e in S.entities.items() if not k.startswith('+st') and 'pole' not in e.name for c in S.cells(CAT,e)}
W.part('b_reachg','b_reachg.fk',pole='small-electric-pole',free=W.reserved,keep=S|mouths(W)|planned(('m_','b_eci2','ec2_','b_st2','vstw_','b_reachg','reachg')),effort=Effort(ground=True))
W.hidden=H; save_world(W,'b34g')
l=read_layout('out/b_reachg.fkp'); print([(e.name,l.xy(e)) for k,e in l.entities.items() if not k.startswith('+st')],[(l.xy(e)) for k,e in l.entities.items() if k.startswith('+st')][:6])
