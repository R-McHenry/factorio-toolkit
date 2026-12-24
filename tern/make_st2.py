"""the second steel works"""
from tern import *
import tern, time
from tern import mouths
for f in ('ground_e.txt','ground_n2.txt'):
    E=read_terrain(os.path.join(HERE,f)); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b34g'); t=time.time()
H=set(W.hidden); W.hidden={i for i,p in enumerate(W.poles) if p[1]<395 or p[2]>-125}
W.part('b_st2','b_st2.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|planned(('m_','b_eci2','ec2_','b_st2','vstw_','b_found2')),effort=Effort(ground=True))
W.hidden=H; print('seconds',round(time.time()-t)); save_world(W,'b35')
import math
l=read_layout('out/b_st2.fkp'); own={k:l.xy(e) for k,e in l.entities.items() if 'electric-pole' in e.name and not k.startswith('+st')}; st=[p for p in W.poles if p[1]>=350 and p[1:] not in set(own.values())]
near=sorted((round(math.dist(a,p[1:]),1),a,p) for a in own.values() for p in st)[:6]; print('nearest standing',near)
keep={k for k in l.entities if not k.startswith('+st')}
TIES=[(l.xy(l.entities[a]),l.xy(l.entities[b])) for w in l.wires for a,b in [[o if o in l.entities else o.rsplit('.',1)[0] for o in (w.a,w.b)]] if ('+st' in a)!=('+st' in b)]; print('ties',TIES[:12])
