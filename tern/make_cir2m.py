"""the circuit block's upgrade without the belts another part turned since: pasted as it was compiled, it turned the northern copper's
last fourteen tiles back and starved half of the cable makers"""
from tern import *
l=read_layout('out/b_cir2.fkp'); o={tuple(q.xy(e)) for q in [read_layout('out/ncwc.fkp')] for k,e in q.entities.items() if not k.startswith('+stands') and 'belt' in e.name}
drop=[k for k,e in l.entities.items() if 'belt' in e.name and tuple(l.xy(e)) in o]
l=l.with_entities(remove=drop); write_exact(l,'out/cir2m.fkp'); print('left out',len(drop),bill(l))
