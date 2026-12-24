# the chains of ports without their far ends: a paste is refused whole when one chunk under it is unseen, and what stands there and is only
# named in the file counts too (at 82m the plan took three refused pastes for finished ports, and sixty robots idled over the steel works)
python - <<'P'
from fk.api import *
for a,b,f in (('b_reachs','reachsa',lambda x,y: x>=-166),('b_reache','reachea',lambda x,y: y>-150)):
    l=read_layout(f'out/{a}.fkp'); k={n for n,e in l.entities.items() if f(*l.xy(e))}
    write_layout(l._replace(entities={n:e for n,e in l.entities.items() if n in k},wires=tuple(w for w in l.wires if all(o.rsplit('.',1)[0] in k for o in (w.a,w.b)))),f'out/{b}.fkp'); print(b,len(k))
P

# the ring's mines keep off the second northern row's guns
python - <<'P'
from fk.api import *
g=read_layout('out/b_north2.fkp'); own=set()
for n,e in g.entities.items():
    if 'gun-turret' in e.name and not n.startswith('+st'):
        x,y=g.xy(e); own|={(x+i,y+j) for i in (-1,0,1) for j in (-1,0,1)}
l=read_layout('out/b_ringn.fkp'); k={n for n,e in l.entities.items() if not (e.name=='land-mine' and tuple(l.xy(e)) in own)}
write_layout(l._replace(entities={n:e for n,e in l.entities.items() if n in k}),'out/b_ringn.fkp'); print('ringn',len(l.entities),len(k))
P
