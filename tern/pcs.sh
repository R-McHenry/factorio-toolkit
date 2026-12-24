#!/bin/bash
# pcs.sh: the big sites cut into pieces again, after their parts were compiled
export PYTHONPATH='C:\fk'
python pieces.py b_ncu 30 -20 ncu skip=inserter,electric-mining-drill
python pieces.py b_ncu 100 40 ncuh only=inserter,electric-mining-drill
python pieces.py b_wfe -160 80 wfe
python pieces.py b_port2 125 20 port8 box=100,0,140,40
python pieces.py b_blue 86 12 blu
python pieces.py b_efe 90 73 efs out_of=0,0,82,130
# the steel works in two walks: the first line with all the mines and the long belts, the second line's furnaces after the circuits
python pieces.py b_est 200 20 esa notkeys=lb/
python pieces.py b_est 200 20 esb keys=lb/
python pieces.py b_eci 185 20 eci
python pieces.py b_eci2 205 0 ec2
python pieces.py b_st2 216 5 vstw
python pieces.py b_pw 385 -100 pw
python pieces.py b_field 185 240 field
python - <<'P'
from pieces import pieces
# the northern copper: what the home ports' robots reach in one paste, the road beyond them for the spider
# all of it out of the spider's trunk, the smelter first and then the road north; the belt under the cable machines turns round only
# once there are plates to come from the west
from fk.api import *
l=read_layout('out/b_ncw.fkp'); cab={k for k in l.entities if k.startswith('cab/')}; print('cab',len(cab))
write_layout(l._replace(entities={k:e for k,e in l.entities.items() if k in cab},wires=()),'out/ncwc.fkp')
write_layout(l._replace(entities={k:e for k,e in l.entities.items() if k not in cab}),'out/ncwx.fkp')
# the northern column without its mine and road: the south-west's ore comes to its head (b_csw)
own={k:e for k,e in l.entities.items() if k not in cab and not k.startswith('+st')}
gone={k for k,e in own.items() if l.xy(e)[1]<-21 or l.xy(e)[0]>=-38 and l.xy(e)[1]<=-20}
write_layout(l._replace(entities={k:e for k,e in l.entities.items() if k not in cab and k not in gone and not (k.startswith('+st') and l.xy(e)[1]<-25)},wires=tuple(w for w in l.wires if not any(o.rsplit('.',1)[0] in gone or o.rsplit('.',1)[0] in l.entities and l.xy(l.entities[o.rsplit('.',1)[0]])[1]<-25 for o in (w.a,w.b)))),'out/ncx.fkp')
for q in pieces('ncx',(-32,30),tag='ncx'): print(q)
for q in pieces('b_csw',(-45,-20),tag='csw',back=14): print(q)
P
python - <<'P'
import json
a,b=(json.load(open(f'out/{t}.pieces.json')) for t in ('ncx','csw')); json.dump(a+b,open('out/cswg.pieces.json','w')); print(len(a+b),'pieces')
P
python - <<'P'
import json
d=json.load(open('out/ncw.pieces.json')); json.dump(d+[[25,-206,'b_nguard',8]],open('out/ncwg.pieces.json','w'))
P
python - <<'P'
import json
F=json.load(open('out/field.pieces.json')); json.dump([[25,-206,'b_nguard',8]]+F,open('out/fieldg.pieces.json','w'))
P
python - <<'P'
from pieces import pieces
print('efb',pieces('b_efe',(60,60),reach=130,tag='efb',box=[0,0,82,130]))
P
# the chains of ports without their far ends: a paste is refused whole when one chunk under it is unseen, and what stands there and is only
# named in the file counts too (at 82m the plan took three refused pastes for finished ports, and sixty robots idled over the steel works)
python - <<'P'
from fk.api import *
for a,b,f in (('b_reachs','reachsa',lambda x,y: x>=-166),('b_reache','reachea',lambda x,y: y>-150)):
    l=read_layout(f'out/{a}.fkp'); k={n for n,e in l.entities.items() if f(*l.xy(e))}
    write_layout(l._replace(entities={n:e for n,e in l.entities.items() if n in k},wires=tuple(w for w in l.wires if all(o.rsplit('.',1)[0] in k for o in (w.a,w.b)))),f'out/{b}.fkp'); print(b,len(k))
P

