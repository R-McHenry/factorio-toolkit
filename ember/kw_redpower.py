"""Build the network red bank from the stock shop. Check both feeds offline.

Run python -B kw_redpower.py to verify, or --bank to emit the bank FK layout.
"""
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import re
import sys

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.layout.text import dumps
from kw_rim import terrain

BANK = 'kw_redpower_bank'
COAL = 'kw_redpower_coal'
STEP = {0: (0,-1), 4: (1,0), 8: (0,1), 12: (-1,0)}


def bank():
    shop = read_layout('kw_stores_red.fkp')
    site = {shop.xy(e): e for e in shop.entities.values()}
    add, remove = [], set()

    def put(x, y, name='transport-belt', direction=4, **attrs):
        if (x,y) in site:
            key = site[x,y].key
            remove.add(key)
        else:
            key = f'shop/bank/port_{len(add)}'
        add.append(shop.entity(key, name, x, y, direction, attrs))

    # The existing mall supplies AM1s first. Two red AM1s need 100 cable
    # per minute, within one AM1 spool's 120. All initial arms are yellow
    # except the long reach past the plastic line.
    for e in site.values():
        if e.name == 'assembling-machine-2':
            put(*shop.xy(e), 'assembling-machine-1', 0, **dict(e.attrs))

    # Use the first part of the original feed for the first green machine.
    # Cross the two gas pipe ends in a single tunnel. Return under the
    # other three intakes, preserving the later eastern iron inlet.
    for x in range(38,45):
        put(x,-30)
    put(45,-30, direction=0)
    put(45,-31)
    put(46,-31, 'underground-belt', ug='in')
    put(51,-31, 'underground-belt', ug='out')
    for x in range(52,57):
        put(x,-31)
    put(57,-31, direction=8)
    for x in (57,58):
        old = site[x,-29]
        remove.add(old.key)
        add.append(shop.entity(old.key, old.name, x-1, -29, 0, dict(old.attrs)))

    # The eastern pair already serves the stock chest. Feed the western
    # pair into the opposite side of the same chest, past the science taps.
    for x in range(39,49):
        put(x,-19)
    put(49,-19, 'inserter', 12)
    changed = shop.with_entities(add=add, remove=remove)
    from kw_redforge import reroute
    return reroute(replace(changed, name=BANK))


@lru_cache(None)
def stamp(stem):
    if stem == 'starter90':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


def check():
    force(research='none')
    cat = Catalog.load()
    design = elaborate(COAL+'.fk')
    layout = standing_layout(design)
    assert judge(design, layout, asks(design)).verdict.complete
    assert dumps(layout,cat) == Path(COAL+'.fkp').read_text()
    assert dumps(bank(),cat) == Path(BANK+'.fkp').read_text()
    chunks, blocked, _ = terrain()
    pad, belts, poles, site = set(), {}, {}, {}
    for stem in ('starter90','kw_westmill_bridge',COAL,BANK):
        layout = stamp(stem)
        for e in layout.entities.values():
            pos = layout.xy(e)
            cells = set(layout.cells(cat,e))
            d = layout.dir(e) or 0
            if 'belt' in e.name or e.name == 'splitter':
                for q in cells:
                    belts[q] = d,dict(e.attrs).get('ug')
            if e.name == 'small-electric-pole':
                poles[pos] = cat.entity(e.name)['supply_area_distance']
            if stem not in (COAL,BANK):
                continue
            assert not cells & (pad|blocked), (stem,pos)
            assert {(x//32,y//32) for x,y in cells} <= chunks
            pad.update(cells)
            site[pos] = e,d,cells

    # Follow both splitter exits and every pickup, including the one
    # backed by the future east-to-west lane.
    def walk(start, end):
        p, path = start, set()
        while p != end:
            assert p not in path, ('cycle before destination',p)
            path.add(p)
            x,y = p
            d,ug = belts[p]
            dx,dy = STEP[d]
            if ug == 'in':
                exits = [(x+i*dx,y+i*dy) for i in range(2,6)]
                p = next(q for q in exits if belts.get(q)==(d,'out'))
            else:
                p = x+dx,y+dy
        assert p in belts
        return path|{p}

    def arm(x,y):
        e,d,_ = site[x,y]
        dx,dy = STEP[d]
        r = {'inserter':1,'long-handed-inserter':2}[e.name]
        return (x+r*dx,y+r*dy),(x-r*dx,y-r*dy)

    pickup,drop = arm(-62,56)
    assert pickup==(-61,56) and pickup in belts
    assert 'coal' in dict(site[-62,56][0].attrs)['filters']
    walk(drop,(-64,52))
    pickup,drop = arm(-62,57)
    assert pickup==(-61,57) and pickup in belts
    assert 'coal' in dict(site[-62,57][0].attrs)['filters']
    walk(drop,(-64,52))
    assert site[-63,54][0].name=='splitter'
    assert (-61,27) in walk((-63,54),(-61,12))
    iron = walk((37,-30),(47,-30))
    assert (57,-30) in walk((58,-30),(47,-30))
    for x in (39,47,50,58):
        pickup,drop = arm(min(57,x),-29)
        assert pickup in iron and drop in site[x,-27][2]
        assert dict(site[x,-23][0].attrs)['recipe']=='advanced-circuit'
        pickup,drop = arm(x,-21)
        assert pickup in site[x,-23][2]
        if x!=50:
            inlet,store = arm(49 if x<50 else 51,-19)
            walk(drop,inlet)
            drop = store
        assert drop==(50,-19) and site[drop][0].name=='storage-chest'
    for x in (43,54):
        inlet,drop = arm(x,-27)
        walk((42 if x==43 else 31,-33 if x==43 else -34),(x,-33))
        assert arm(x,-31)==((x,-33),(x,-29))
        walk((x,-29),inlet)
        assert drop in site[x,-25][2]

    shop = stamp(BANK)
    live = {(40,-29)}
    for _ in range(len(shop.wires)):
        for w in shop.wires:
            a,b = (shop.xy(shop.entities[k]) for k in (w.a,w.b))
            assert (a[0]-b[0])**2+(a[1]-b[1])**2 <= cat.entity('small-electric-pole')['max_wire_distance']**2
            if live & {a,b}:
                live.update((a,b))
    for p,(e,_,cells) in site.items():
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            assert any(max(abs(x-i),abs(y-j))<poles[i,j] for x,y in cells
                       for i,j in live|{(-60,56)}), ('unpowered',p)

    replaced = {BANK,COAL,'kw_stores_red','kw_redstock_feed',
                'kw_westcoal','kw_westfuel'}
    for name in ('kilnway-open.plan','kilnway.plan'):
        plan = '\n'.join(s for s in Path(name).read_text().splitlines() if ' on platform-' not in s)
        orders = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan)
        stems = {stem for stem,_,_ in orders}
        if BANK in stems and COAL in stems:
            assert stems & replaced == {BANK,COAL}
        for stem,a,b in [('starter90',0,0),*orders]:
            if stem in replaced:
                continue
            layout = stamp(stem)
            for e in layout.entities.values():
                for x,y in layout.cells(cat,e):
                    assert (x+int(a),y+int(b)) not in pad,(name,stem,x,y)
        print(name, len(pad), 'clear cells')
    print('Pit fuel to both stacks, four green intakes, both spools and all four network returns verified.')
    print(dict(Counter(e.name for e,_,_ in site.values())))


if __name__ == '__main__':
    if '--bank' in sys.argv:
        print(dumps(bank(), Catalog.load()), end='')
    else:
        check()
