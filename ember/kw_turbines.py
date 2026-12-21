"""Add a third heat exchanger and two turbine banks to the bootstrap reactor."""
from collections import Counter
from math import dist
from pathlib import Path
from fk.api import Catalog, force, read_layout, read_reading
from spine_build import Parts


def turbines():
    p = Parts()
    for name in ('spoolpower', 'peaksteam'):
        layout = read_layout(name + '.fkp')
        for e in layout.entities.values():
            x,y = layout.xy(e)
            d = layout.dir(e)
            if (x,y) == (-21,-25):
                # Water from -9,-26. Keep the vertical tunnel to -21,-14 at ten tiles.
                p.put('pipe',x,y)
                y += 1
            assert not e.attrs
            p.put(e.name,x,y,'' if d is None else 'NESW'[d//4])
    p.save('kw_turbines')


def check():
    cat = Catalog.load()
    l = read_layout('kw_turbines.fkp')
    additions = {p:e.name for e in l.entities.values() for p in l.cells(cat,e)}
    counts = Counter(e.name for e in l.entities.values())
    print(counts)
    assert counts['heat-exchanger']==1 and counts['steam-turbine']==6
    for filename in ('history90_layout.json','kilnway123.json','kilnway135.json'):
        if not Path(filename).exists():continue
        old = read_reading(filename).layout
        blockers = {p:e.name for e in old.entities.values() for p in old.cells(cat,e)}
        assert blockers[-9,-26]=='pipe' and blockers[-14,-13]=='nuclear-reactor'
        assert not additions.keys() & blockers.keys(), filename
        print(filename, 'clear')
    for name in ('forge2steamb','kw_framefeed'):
        old = read_layout(name+'.fkp')
        for e in old.entities.values():assert not additions.keys() & old.cells(cat,e)
    ports = {l.xy(e):(l.dir(e) or 0) for e in l.entities.values() if e.name=='pipe-to-ground'}
    for (x,y),d in ports.items():
        dx,dy = [(0,1),(-1,0),(0,-1),(1,0)][d//4]
        assert any(ports.get((x+i*dx,y+i*dy))==(d+8)%16 for i in range(2,11))
    live = {(-30,-7)}
    poles = {l.xy(e) for e in l.entities.values() if e.name=='small-electric-pole'}
    for _ in poles:
        for w in l.wires:
            if w.colour!='copper':continue
            a,b = l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
            assert dist(a,b)<=7.5
            if a in live or b in live:live.update((a,b))
    assert poles==live
    for e in l.entities.values():
        if e.name=='steam-turbine':
            assert any(max(abs(i-x),abs(j-y))<=2 for i,j in live for x,y in l.cells(cat,e))
    print('All six turbines connected via -30,-7. Tie to -24,-7 on forge2steamb.')


if __name__=='__main__':
    force(research='none')
    turbines()
    check()
