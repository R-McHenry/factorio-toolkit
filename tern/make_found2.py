"""the second yard of platform ground"""
from tern import *
import tern, sys
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b33')
H=set(W.hidden); W.hidden={i for i,p in enumerate(W.poles) if not (192<p[1]<226 and -20<p[2]<24)}; print('near',[p for p in W.poles if 192<p[1]<226 and -20<p[2]<24][:12])
W.part('b_found2','b_found2.fk',pole='medium-electric-pole',free=W.reserved,keep=mouths(W)|planned(('m_','b_eci2','ec2_','b_st2','vstw_','b_found2')),effort=Effort(ground=True))
W.hidden=H; save_world(W,'b34')
# (a standing pole that the file names is not joined to by the paste: only those left out of it are)
l=read_layout('out/b_found2.fkp'); keep={k for k in l.entities if not k.startswith('+st')}
TIES=[(l.xy(l.entities[a]),l.xy(l.entities[b])) for w in l.wires for a,b in [[o if o in l.entities else o.rsplit('.',1)[0] for o in (w.a,w.b)]] if ('+st' in a)!=('+st' in b)]; print('ties',TIES[:12])
