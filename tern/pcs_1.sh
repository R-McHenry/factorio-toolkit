#!/bin/bash
# pcs.sh: the big sites cut into pieces again, after their parts were compiled
export PYTHONPATH='C:\fk'
python pieces.py b_ncu 30 -20 ncu skip=inserter,electric-mining-drill
python pieces.py b_ncu 100 40 ncuh only=inserter,electric-mining-drill
python pieces.py b_wfe -160 80 wfe
python pieces.py b_port2 125 20 port8 box=100,0,140,40
python pieces.py b_blue 86 12 blu
python pieces.py b_efe 180 60 efs out_of=0,0,177,130
# the steel works in two walks: the first line with all the mines and the long belts, the second line's furnaces after the circuits
python pieces.py b_est 200 20 esa notkeys=lb/
python pieces.py b_est 200 20 esb keys=lb/
python pieces.py b_eci 185 20 eci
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
for q in pieces('ncwx',(-32,30),tag='ncw'): print(q)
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
print('efb',pieces('b_efe',(60,60),reach=130,tag='efb',box=[0,0,177,130]))
P
