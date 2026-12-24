import sys
from fk.api import *
l=read_layout('out/'+sys.argv[1]+'.fkp')
P={k:tuple(l.xy(e)) for k,e in l.entities.items() if 'electric-pole' in e.name}
print([(P[w.a],P[w.b]) for w in l.wires if w.colour=='copper' and (-8,-9) in (P[w.a],P[w.b])])
