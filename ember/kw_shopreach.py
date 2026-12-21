"""Bring the arm workshop online from the mill relay alone.

The first mill and sprint generators use REACH and transfer_start. To render
the relay and transfer stamps in memory, call sources(). Run python -B kw_shopreach.py
to verify coverage, early power and the undergrounds without starting a game.
"""
from collections import defaultdict
from dataclasses import replace
from io import StringIO
from math import dist
from pathlib import Path
import re
from unittest.mock import patch

from fk.api import Catalog, elaborate, force, read_layout, read_reading, standing_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps

REACH = (77,58)
EAST = (148,40)
EAST_STEM = 'kw_firstmill_east1'
SPANS = {'reach': ((77,51),(77,55)),
         'east1': ((130,27),(131,33),(137,33),(142,35),(144,38))}
MILL = 'kw_firstmill_reach'
FEED = 'kw_sprint_transfer'


def transfer_start(t):
    """Keep the northbound transfer on x96 clear of the workshop."""
    for start,end in ((54,50),(49,44),(42,37)):
        t.put('underground-belt',96,start,'N ug=in')
        t.put('underground-belt',96,end,'N ug=out')
        if end == 44:
            t.put('transport-belt',96,43,'N')


def _render():
    from spine_build import Parts
    force(research='none')
    cat = Catalog.load()
    files, stamps = {}, {}
    for name in (MILL,EAST_STEM,FEED):
        filename = name+'.ent'
        lines = Path(filename).read_text().splitlines()
        p = Parts()
        if name in (MILL,EAST_STEM):
            assert lines[-1].startswith('roboport ')
            span = SPANS[name.rsplit('_',1)[1]]
            additions = {f'small-electric-pole {x},{y}' for x,y in span}
            p.lines.extend(line for line in lines[:-1] if line not in additions)
            for x,y in span:
                p.pole(x,y)
            p.put('roboport',*(REACH if name == MILL else EAST))
        else:
            assert lines[0].startswith('long-handed-inserter 96,56 ')
            p.lines.append(lines[0])
            transfer_start(p)
            p.lines.extend(lines[lines.index('transport-belt 96,34 N'):])
        files[filename] = '\n'.join(p.lines)+'\n'
        files[name+'.fk'] = Path(name+'.fk').read_text()
        def literal(path,**kwargs):
            assert Path(path).name == filename
            return StringIO(files[filename])
        with patch('fk.design.literal.open',literal,create=True):
            design = elaborate(name+'.fk')
        assert not [f for f in design.findings if not f.warning],design.findings
        site = standing_layout(design)
        stamps[name] = replace(site,wires=tuple(wires_of(site,cat)))
        files[name+'.fkp'] = dumps(stamps[name],cat)
    return files,stamps


def sources():
    return _render()[0]


def check():
    from kw_masonry import terrain
    cat = Catalog.load()
    _,stamps = _render()
    plan = Path('kilnway.plan').read_text()
    locations = re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M)
    roots = {(33,41),(54,0),(8,8)}
    zones,ports,own,other = set(),set(),set(),set()
    def add(l,a=0,b=0,is_own=False):
        for e in l.entities.values():
            x,y = l.xy(e)
            if e.name == 'roboport':
                ports.add((a+x,b+y))
            if 'chest' in e.name or 'logistic_condition' in dict(e.attrs):
                zones.add((a+x,b+y))
            for i,j in l.cells(cat,e):
                q = a+i,b+j
                if is_own:
                    assert q not in own, (l.name,q)
                    own.add(q)
                else:
                    other.add(q)
    add(read_reading('history90_layout.json').layout)
    tags = {}
    for tag,stem,a,b,tail in locations:
        if 'on platform' in tail:
            continue
        site = stamps[stem] if stem in stamps else read_layout(stem+'.fkp')
        add(site,int(a),int(b),stem in stamps)
        if tag in ('shopPort','busPort','east1'):
            x,y = next(site.xy(e) for e in site.entities.values() if e.name=='roboport')
            tags[tag] = int(a)+x,int(b)+y
    assert not own & other, own & other
    _,blocked,_,chunks = terrain()
    assert not blocked & own and all((x//32,y//32) in chunks for x,y in own)
    radius = cat.entity('roboport')['construction_radius']
    reach = cat.entity('roboport')['logistic_radius']
    def inside(q,p,r):
        return all(-r<=a-b<r for a,b in zip(q,p))
    def linked(q,p):
        return max(abs(a-b) for a,b in zip(q,p))<=2*reach
    for target in [(33,41),tags['busPort'],tags['shopPort']]:
        assert linked(target,REACH), target
    assert tags['east1'] == EAST and linked(EAST,tags['busPort']) and linked(EAST,(198,3))
    wing = read_layout('kw_stores_arms.fkp')
    for e in wing.entities.values():
        if 'chest' in e.name or 'logistic_condition' in dict(e.attrs):
            assert inside(wing.xy(e),REACH,reach), wing.xy(e)
    ports -= {(-33,34),(-7,38)}
    old = ((98,47),(148,18))
    # Protect every previously serviced requester, output and controlled arm.
    lost = {q for q in zones if any(inside(q,p,reach) for p in old)
            and not any(inside(q,p,reach) for p in ports)}
    assert not lost,lost
    for q in other:
        if any(inside(q,p,radius) for p in old) and not inside(q,REACH,radius):
            assert any(inside(q,p,radius) for p in ports),q
    # Only count poles buildable before this relay comes online.
    graph = defaultdict(set)
    def tie(a,b):
        if dist(a,b)<=7.5:
            graph[a].add(b)
            graph[b].add(a)
    for stem in ('kw_district_works','kw_district_eastiron','kw_armspan','kw_stores_arms','rangeeast'):
        grid = read_layout(stem+'.fkp')
        for w in grid.wires:
            if w.colour=='copper':
                tie(grid.xy(grid.entities[w.a]),grid.xy(grid.entities[w.b]))
    active = Path('kilnway-open.plan').read_text()
    for x,y,i,j in re.findall(r'wire @(-?\d+),(-?\d+) \S+ @(-?\d+),(-?\d+) \S+ copper',active):
        tie((int(x),int(y)),(int(i),int(j)))
    live = {(42,44),(56,-6)}
    for port in (REACH,tags['busPort'],EAST,tags['shopPort']):
        todo = list(live)
        while todo:
            for p in graph[todo.pop()]-live:
                if any(inside(p,q,radius) for q in roots):
                    live.add(p)
                    todo.append(p)
        footprint = cat.cells('roboport',port,0)
        assert all(any(inside(q,p,radius) for p in roots) for q in footprint)
        power = {(i,j) for i,j in live if any(max(abs(x-i),abs(y-j))<=2 for x,y in footprint)}
        assert power,(port,sorted(live))
        assert any(linked(port,p) for p in roots)
        roots.add(port)
        print('Relay',port,'powered before activation by',sorted(power))
    route = stamps[FEED]
    belt = {route.xy(e):(e.name,route.dir(e) or 0,dict(e.attrs).get('ug')) for e in route.entities.values()}
    y = 54
    while y > 36:
        kind,d,ug = belt[96,y]
        assert d == 0
        if ug=='in':
            y = next(j for j in range(y-1,y-6,-1)
                     if belt.get((96,j)) == ('underground-belt',0,'out'))
        else:
            assert kind=='transport-belt' or ug=='out'
        y -= 1
    print('First relay covers arm production and collection. Bus port links the east mine. No reach losses.')


if __name__ == '__main__':
    check()
