"""Extend the production row to build the ship tanks and magazine reserve."""
from pathlib import Path
import sys
from math import dist
from collections import defaultdict
from midmall import cap
from fk.api import read_layout,Catalog
from spine_build import Parts
from kw_rim import terrain,reach

def build():
    p=Parts()
    # The horizontal continuation of the B and A belts from the centrifuge.
    p.row(0,16,0)
    p.row(0,11,7)
    for x,item in ((4,'storage-tank'),(10,'piercing-rounds-magazine'),(16,'firearm-magazine')):
        p.put('assembling-machine-2',x,4,'recipe='+item)
    tank=cap('storage-tank',6)
    rounds=cap('piercing-rounds-magazine',1000)
    p.put('long-handed-inserter',4,2,'N'+tank)
    p.put('inserter',4,6,'S'+tank)
    p.put('inserter',6,4,'W'+tank)
    p.put('storage-chest',7,4)
    p.put('inserter',8,4,'E'+rounds)
    # Magazine blanks pass left into the upgrade press from the right.
    p.put('long-handed-inserter',16,2,'N'+rounds)
    p.put('inserter',14,4,'E'+rounds)
    p.put('iron-chest',13,4,'bar=1')
    p.put('inserter',12,4,'E'+rounds)
    p.put('inserter',10,6,'S'+rounds)
    # Pick copper plates off D, skipping its cable lane. Pass them over A.
    p.put('inserter',9,9,"S filters='[{\"index\":1,\"name\":\"copper-plate\"}]' use_filters=true"+rounds)
    p.put('iron-chest',9,8,'bar=1')
    p.put('long-handed-inserter',9,6,'S'+rounds)
    for x,y in ((2,4),(7,3),(8,8),(13,3),(17,2)):
        p.pole(x,y)
    p.save('kw_flightstores','''module FlightStores box (0,0) (17,9) {
  lines = Literal<file="kw_flightstores.ent"> @(0,0)
}
stores = FlightStores @(336,162)
''')

def check():
    cat=Catalog.load()
    l=read_layout('kw_flightstores.fkp')
    t={}
    poles=set()
    wires=defaultdict(set)
    for e in l.entities.values():
        if e.name=='small-electric-pole':poles.add(l.xy(e))
        for q in l.cells(cat,e):
            assert q not in t
            t[q]=e.name
    for w in l.wires:
        if w.colour=='copper':
            a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
            assert dist(a,b)<=7.5
            wires[a].add(b)
            wires[b].add(a)
    on={(338,166)}
    for _ in poles:on.update(q for p in tuple(on) for q in wires[p])
    assert on==poles,poles-on
    hall=read_layout('sb_midhall.fkp')
    for e in hall.entities.values():
        for q in hall.cells(cat,e):
            assert q not in t,q
            t[q]=e.name
    assert t[336,165]=='small-electric-pole'
    for q in ((335,162),(335,169),(345,172)):assert t[q]=='transport-belt'
    for e in l.entities.values():
        x,y=l.xy(e)
        if 'inserter' in e.name or e.name.startswith('assembling-'):
            assert any(max(abs(i-u),abs(j-v))<=2 for i,j in poles for u,v in l.cells(cat,e)),(x,y)
        if 'inserter' in e.name:
            delta=2 if e.name=='long-handed-inserter' else 1
            dx,dy=[(0,-1),(1,0),(0,1),(-1,0)][(l.dir(e)or 0)//4]
            for d in (-delta,delta):
                assert t[x+dx*d,y+dy*d] in {'transport-belt','iron-chest','storage-chest','assembling-machine-2'}
        assert reach((x,y),(351,159))
    assert max(abs(351-343),abs(159-166))<=cat.entity('roboport')['logistic_radius']
    print('Flight stores verified. Production-row inputs, arm reach, power and shared output.')

if __name__=='__main__':
    if '--build' in sys.argv:build()
    check()
