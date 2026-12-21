"""Check the direct copper-cable feed to the starter pole press without launching a game."""

from collections import Counter
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from kw_rim import terrain

STEP = {0: (0,-1), 4: (1,0), 8: (0,1), 12: (-1,0)}


def check():
    cat = Catalog.load()
    starter = read_reading('history90_layout.json').layout
    at = {starter.xy(e):e for e in starter.entities.values()}
    module = read_layout('kw_polefeed.fkp')
    site = {module.xy(e):e for e in module.entities.values()}
    chunks,blocked,_ = terrain()
    pad = set()
    for e in site.values():
        cells = set(module.cells(cat,e))
        assert not cells & (pad|blocked),(module.xy(e),cells)
        assert {(x//32,y//32) for x,y in cells} <= chunks
        pad.update(cells)

    # Each arm's pickup and drop must touch the intended item source and destination.
    def ends(pos):
        e = site[pos]
        dx,dy = STEP[module.dir(e) or 0]
        r = {'inserter':1,'long-handed-inserter':2}[e.name]
        x,y = pos
        return (x+r*dx,y+r*dy),(x-r*dx,y-r*dy)

    source, head = ends((-13,-27))
    tail, inlet = ends((1,-9))
    outlet, dest = ends((3,-7))
    assert source == (-13,-28) and at[source].name=='transport-belt'
    assert starter.dir(at[source])==4
    wire = site[3,-10]
    assert dict(wire.attrs)['recipe']=='copper-cable'
    assert {inlet,outlet} <= set(module.cells(cat,wire))
    assert dest in starter.cells(cat,at[4,-4])
    assert any(i['name']=='copper-cable' for i in cat.recipe('small-electric-pole')['ingredients'])

    path = set()
    p = head
    while True:
        assert p not in path,p
        path.add(p)
        belt = site[p]
        assert 'belt' in belt.name,p
        if p==tail:
            break
        d = module.dir(belt) or 0
        dx,dy = STEP[d]
        x,y = p
        if dict(belt.attrs).get('ug')=='in':
            outlets = [(x+n*dx,y+n*dy) for n in range(2,6)]
            p = next(q for q in outlets if q in site and (module.dir(site[q]) or 0)==d
                     and dict(site[q].attrs).get('ug')=='out')
        else:
            p = x+dx,y+dy
    assert path=={q for q,e in site.items() if 'belt' in e.name}

    for q in ((-13,-27),(3,-10),(1,-9),(3,-7)):
        pole = (-15,-26) if q==(-13,-27) else (4,-8)
        r = cat.entity(at[pole].name)['supply_area_distance']
        assert any(max(abs(x-pole[0]),abs(y-pole[1]))<r for x,y in module.cells(cat,site[q])),q
    assert not any(q in pad for e in at.values() for q in starter.cells(cat,e))
    for name in ('kilnway-open.plan','kilnway.plan'):
        lines = [s for s in Path(name).read_text().splitlines() if ' on platform-' not in s]
        text = '\n'.join(lines)
        assert 'recipe @4,-4 assembling-machine-1 small-electric-pole' in text
        for a,b,c,d in re.findall(r'decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)',text):
            assert not any(int(a)<=x<=int(c) and int(b)<=y<=int(d) for x,y in pad)
        for stem,a,b in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',text):
            if stem=='kw_polefeed':
                assert a==b=='0'
                continue
            layout = read_layout(stem+'.fkp')
            for e in layout.entities.values():
                for x,y in layout.cells(cat,e):
                    p = x+int(a),y+int(b)
                    assert p not in pad,(name,stem,p)
        print(name,len(pad),'clear tiles, power from existing poles, copper and cable paths verified')
    print(dict(Counter(e.name for e in site.values())))


if __name__=='__main__':
    check()
