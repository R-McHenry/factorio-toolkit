"""Run python -B kw_hatchery.py for local geometry and transport checks."""
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from kw_rim import terrain

STEMS = ('kw_hatchery_boards','kw_hatchery_join','kw_hatchery_tip')
TIES = [((-58,11),(-53,8)),((-21,6),(-19,10))]
STEP = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
DESK = (-28,-2)


@lru_cache(None)
def stamp(stem):
    if stem=='starter':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


def check():
    force(research='none')
    cat = Catalog.load()
    chunks,blocked,_ = terrain()
    pads, site, lanes, order = set(), {}, {}, Counter()
    for stem in ('starter','kw_westbuffer','kw_sprint_bypass','kw_steamfeed_iron',*STEMS):
        l = stamp(stem)
        if stem in STEMS:
            d = elaborate(stem+'.fk')
            expected = standing_layout(d)
            table = asks(d)
            result = judge(d,expected,table)
            assert result.verdict.complete
            assert not [f for f in (*d.findings,*table.findings,*result.findings) if not f.warning]
            wired = replace(expected,wires=tuple(wires_of(expected,cat)))
            assert dumps(wired,cat)==Path(stem+'.fkp').read_text()
        for e in l.entities.values():
            p = l.xy(e)
            cells = set(l.cells(cat,e))
            if p==DESK and stem=='starter':
                assert e.name=='requester-chest'
            if 'belt' in e.name or e.name=='splitter':
                for q in cells:
                    lanes[q] = l.dir(e) or 0, dict(e.attrs).get('ug')
            site[p] = e, l.dir(e) or 0, cells
            if stem not in STEMS:
                continue
            assert not cells & (pads|blocked),p
            assert {(x//32,y//32) for x,y in cells} <= chunks
            pads.update(cells)
            order[e.name] += 1

    def arm(p, source, dest):
        e,d,_ = site[p]
        dx,dy = STEP[d]
        x,y = p
        reach = {'inserter':1,'fast-inserter':1,'long-handed-inserter':2}[e.name]
        assert (x+dx*reach,y+dy*reach) in site[source][2],(p,source)
        assert (x-dx*reach,y-dy*reach) in site[dest][2],(p,dest)

    def path(start,end):
        p,seen = start,set()
        while p!=end:
            assert p not in seen,p
            seen.add(p)
            d,ug = lanes[p]
            dx,dy = STEP[d]
            x,y = p
            if ug=='in':
                options = [(x+i*dx,y+i*dy) for i in range(2,6)]
                p = next(q for q in options if lanes.get(q)==(d,'out'))
            else:
                p = x+dx,y+dy
        assert end in lanes
        return seen|{end}

    # First claim goes to the two finishers. Both shops can also fill the
    # passive provider used by the engine line without blocking robot output.
    arm((-53,10),(-54,10),(-51,10))
    for y in (13,14):
        arm((-50,y),(-49,y),(-52,14))
    for x in (-52,-51):
        arm((x,12),(-52,14),(-51,10))
    arm((-51,8),(-51,10),(-51,6))
    assert dict(site[-34,6][0].attrs)['output_priority']=='left'
    primary = path((-51,6),DESK)
    assert (-34,5) in primary
    arm((-58,16),(-57,14),(-58,17))
    spill = path((-34,6),(-20,10))
    west = path((-58,17),(-20,10))
    assert (-33,10) in spill & west
    assert set(lanes)&pads == primary|spill|west
    arm((-18,10),(-20,10),(-16,10))
    # At the starter's eastern port, only the chest is inside the orange area.
    # The long arm must keep exporting even without a logistics connection.
    export = dict(site[-18,10][0].attrs)
    assert 'logistic_condition' not in export and 'connect_to_logistic_network' not in export
    radius = cat.entity('roboport')['logistic_radius']
    assert -18 < 8-radius <= -16 and site[8,8][0].name=='roboport'
    assert site[-16,10][0].name=='passive-provider-chest'

    # Preserve all four frame machines and both original AM2 finishers.
    for bench,hand in [((-22,1),(-20,1)),((-19,-2),(-19,0)),
                       ((-19,4),(-19,2)),((-16,1),(-18,1))]:
        assert dict(site[bench][0].attrs)['recipe']=='flying-robot-frame'
        arm(hand,(-19,1),bench)
    arm((-24,1),(-22,1),(-25,1))
    arm((-19,-4),(-19,-2),(-19,-5))
    arm((-19,6),(-19,4),(-19,7))
    arm((-14,1),(-16,1),(-13,1))
    path((-19,-5),(-25,-5))
    path((-13,1),(-25,-5))
    path((-19,7),(-25,-5))
    for y,hand in [(-5,-3),(1,-1)]:
        assert site[-28,y][0].name=='assembling-machine-2'
        arm((-28,hand),DESK,(-28,y))
        arm((-26,y),(-25,y),(-28,y))
        arm((-30,y),(-28,y),(-31,y))
        path((-31,y),(-14,-27))
    arm((-14,-26),(-14,-27),(-14,-23))
    assert site[-14,-23][0].name=='roboport'

    anchors = {(-57,16)}
    for a,b in TIES:
        assert dist(a,b)<=7.5
        assert all(site[p][0].name=='small-electric-pole' for p in (a,b))
        anchors.add(b)
    assert dist((-53,8),(-50,12))<=7.5
    anchors.add((-50,12))
    for p in pads & site.keys():
        e,d,cells = site[p]
        if 'inserter' in e.name or e.name.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in anchors for x,y in cells),p

    for file in ('kilnway-open.plan','kilnway.plan'):
        text = '\n'.join(s for s in Path(file).read_text().splitlines() if ' on platform-' not in s)
        orders = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',text)
        for stem,a,b in [('starter',0,0),*orders]:
            if stem in STEMS:
                assert a==b=='0'
                continue
            l = stamp(stem)
            for e in l.entities.values():
                for x,y in l.cells(cat,e):
                    q = x+int(a),y+int(b)
                    assert q not in pads or (stem=='starter' and q==DESK),(file,stem,q)
        if 'kw_hatchery_tip.fkp' in text:
            assert all(stem+'.fkp' in text for stem in STEMS)
            assert text.index('decon -28,-2,-28,-2')<text.index('kw_hatchery_tip.fkp')
            assert not any(s in text for s in ('decon -30,-5','decon -30,1','kw_airlift.fkp',
                        'turn @-24,1','recipe @-22,1 assembling-machine-2 construction-robot'))
            assert 'recipe @-28,1 assembling-machine-2 logistic-robot' in text
            for a,b in TIES:
                assert 'wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b) in text
        print(file,len(pads),'cells clear after the scheduled requester removal')
    print('Both green sources, the stock return, four frame outputs and both launch paths verified.')
    print(dict(order))


if __name__=='__main__':
    check()
