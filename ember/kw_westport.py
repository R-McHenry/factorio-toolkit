"""Service the western steel furnaces with their own gear and roboport shop.
Run from ember with PYTHONPATH=C:/fk. To regenerate, serialize compiled()
with FK dumps. No simulation or save is needed for these checks.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from functools import lru_cache
from math import dist
from pathlib import Path
import json, re

from fk.api import (Catalog, asks, elaborate, force, judge, read_layout,
                    read_reading, standing_layout)
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from fk.planner import plan as parser
from kw_masonry import terrain

CAT=Catalog.load()
STEM='kw_westport'
BELT='transport-belt'
BIN=(-57,61)
TAP=(-63,59)
LEG=(-87,73)
STEP={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def orders():
    return Path(STEM+'.plan').read_text()


def integrated(text):
    if STEM+'.fkp' in text:
        return text
    marker='# Western iron goes to the relay works first.'
    assert text.count(marker)==1
    return text.replace(marker,orders()+marker)


def compiled():
    force(research='none')
    project=elaborate(STEM+'.fk')
    layout=standing_layout(project)
    table=asks(project)
    result=judge(project,layout,table)
    assert result.verdict.complete
    assert not (project.findings or table.findings or result.findings)
    return replace(layout,wires=tuple(wires_of(layout,CAT)))


@lru_cache(None)
def stamp(name):
    if name=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(name+'.fkp')


def campaign(text,pad):
    plan=integrated(text)
    from kw_portdrive import expected,ORDERS
    assert orders()==ORDERS
    assert plan.count(expected(plan))==1 and integrated(plan)==plan
    parsed=parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    around={}
    ports=set()
    grid=defaultdict(set)
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M)
    for name,x,y,tail in [('starter',0,0,'')]+pastes:
        if ' on platform-' in tail:
            continue
        l=stamp(name)
        def offset(q):
            return q[0]+int(x),q[1]+int(y)
        for e in l.entities.values():
            i,j=q=offset(l.xy(e))
            if e.name=='roboport':ports.add(q)
            if not -108<=i<=-45 or not 52<=j<=87:
                continue
            if name!=STEM:
                assert not {offset(c) for c in l.cells(CAT,e)}&pad,(name,q)
            around[q]=(e.name,l.dir(e) or 0)
        for w in l.wires:
            if w.colour=='copper':
                a,b=[offset(l.xy(l.entities[k])) for k in (w.a,w.b)]
                grid[a].add(b)
                grid[b].add(a)
    for a,b,c,d in re.findall(r'wire @(-?\d+),(-?\d+) [^ ]+ @(-?\d+),(-?\d+) [^ ]+ copper',plan):
        i,j=(int(a),int(b)),(int(c),int(d))
        grid[i].add(j)
        grid[j].add(i)
    for a,b,c,d in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',plan,re.M):
        assert not any(int(a)<=x<=int(c) and int(b)<=y<=int(d) for x,y in pad)
    seen={(12,38)}
    queue=list(seen)
    while queue:
        for q in grid[queue.pop()]-seen:
            seen.add(q)
            queue.append(q)
    assert TAP in seen and LEG in seen, (TAP in seen, LEG in seen)
    for p,q in ((TAP,(-60,59)),(LEG,(-85,70))):
        assert around[q][0]=='small-electric-pole' and q in grid[p] and dist(p,q)<=7.5
    assert all(around[x,60]==('underground-belt',4) for x in (-64,-60))
    assert all(around[x,71]==(BELT,4) for x in range(-103,-74))
    furnaces=[x for x in range(-103,-75) if around.get((x,69),('',))[0].endswith('furnace')]
    assert len(furnaces)==12 and sum(x<=-88 for x in furnaces)==7
    assert all(around[x,70]==('inserter',0) for x in furnaces)
    radius=CAT.entity('roboport')['logistic_radius']
    def covers(q,r):
        return all(-r<=a-b<r for a,b in zip(BIN,q))
    assert any(covers(q,radius) for q in ports)
    assert all(covers(q,radius) for q in [(-81,47),(-55,37),(-56,55)])
    return seen


def check():
    l=stamp(STEM)
    assert dumps(compiled(),CAT)==Path(STEM+'.fkp').read_text()
    _,blocked,_,surveyed=terrain()
    pad=set()
    parts={}
    poles=set()
    for e in l.entities.values():
        q=l.xy(e)
        cells=set(l.cells(CAT,e))
        assert not cells&(pad|blocked),q
        pad.update(cells)
        parts[q]=(e.name,l.dir(e) or 0)
        if e.name=='small-electric-pole':poles.add(q)
    for e in l.entities.values():
        if 'inserter' in e.name or e.name.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j))<=2 for x,y in l.cells(CAT,e) for i,j in poles),l.xy(e)
    for w in l.wires:
        assert w.colour=='copper' and dist(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))<=7.5
    assert {(x//32,y//32) for x,y in pad}<=surveyed
    for name in ('kilnway.plan','kilnway-open.plan'):
        assert poles<=campaign(Path(name).read_text(),pad)
    def travel(loc,end):
        track=set()
        while True:
            assert loc not in track
            track.add(loc)
            n,d=parts[loc]
            assert n==BELT
            if loc==end:return track
            dx,dy=STEP[d]
            loc=(loc[0]+dx,loc[1]+dy)
    steel=travel((-88,73),(-56,69))
    iron=travel((-62,60),(-63,66))
    assert not iron&steel
    assert iron|steel=={q for q,(n,d) in parts.items() if n==BELT}
    assert parts[BIN][0]=='storage-chest'
    assert parts[-57,63]==('long-handed-inserter',8)
    for pos,d in [((-88,72),0),((-56,68),8),((-63,60),12),((-62,66),12),((-58,66),12)]:
        assert parts[pos]==('inserter',d)
    assert {l.xy(e):dict(e.attrs)['recipe'] for e in l.entities.values()
            if e.name.startswith('assembling-machine')}=={(-60,66):'iron-gear-wheel',(-56,66):'roboport'}
    print('Checked both campaigns, power, terrain, belts and logistics.')
    print(Counter(e.name for e in l.entities.values()))


if __name__=='__main__':
    check()
