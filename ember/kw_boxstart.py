"""Check the machine pickup and chest supply against both surface plans offline."""
from functools import lru_cache
import json
from pathlib import Path
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.layout.text import dumps
from kw_rim import terrain

CASES, WEST = 'kw_boxstart_cases', 'kw_boxstart_west'
PLATE = 'kw_boxstart_plate'
SPENT = (-16,-13)
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


@lru_cache(None)
def stamp(stem):
    return read_layout(stem+'.fkp')


def check():
    force(research='none')
    cat = Catalog.load()
    initial = read_reading('history90_layout.json').layout
    chunks,blocked,_ = terrain()
    pieces, pads = {}, set()
    for name in (CASES,WEST,PLATE):
        d = elaborate(name+'.fk')
        layout = standing_layout(d)
        table = asks(d)
        verdict = judge(d,layout,table)
        assert verdict.verdict.complete
        assert not [f for f in (*d.findings,*table.findings,*verdict.findings) if not f.warning]
        assert dumps(layout,cat)==Path(name+'.fkp').read_text()
        for e in layout.entities.values():
            cells = set(layout.cells(cat,e))
            assert not cells & (pads|blocked), e
            assert {(x//32,y//32) for x,y in cells} <= chunks
            pads.update(cells)

    for name in ('starter','kw_westmill_port','kw_relayworks_steel','kw_stores_west',
                 'kw_machinefeed','kw_portworks','kw_shopfeed','kw_cases_core',
                 'forge2steel',CASES,WEST,PLATE):
        l = initial if name=='starter' else stamp(name)
        for e in l.entities.values():
            pieces[l.xy(e)] = (e,l.dir(e) or 0,set(l.cells(cat,e)))

    def arm(p,src,dst):
        e,d,_ = pieces[p]
        dx,dy = STEP[d]
        reach = {'inserter':1,'long-handed-inserter':2}[e.name]
        x,y = p
        assert (x+dx*reach,y+dy*reach) in pieces[src][2],p
        assert (x-dx*reach,y-dy*reach) in pieces[dst][2],p

    def walk(start,end):
        p, seen = start,set()
        while p!=end:
            assert p not in seen,p
            seen.add(p)
            e,d,_ = pieces[p]
            assert 'belt' in e.name
            x,y = p
            dx,dy = STEP[d]
            if dict(e.attrs).get('ug')=='in':
                ends = [(x+dx*i,y+dy*i) for i in range(2,6)]
                p = next(q for q in ends if q in pieces and pieces[q][1]==d
                         and dict(pieces[q][0].attrs).get('ug')=='out')
            else:
                p = (x+dx,y+dy)
        return seen|{end}

    # Only the spent-cell inventory moves. Leave the thermostat and fuel feeder intact.
    provider = pieces[SPENT][0]
    assert provider.name=='passive-provider-chest'
    assert not any(provider.key in (w.a,w.b) for w in initial.wires)
    arm((-15,-13),(-12,-11),SPENT)
    bin_layout = stamp('braidbin')
    assert [(e.name,x,y-2) for e in bin_layout.entities.values()
            for x,y in [bin_layout.xy(e)]]==[('iron-chest',*SPENT)]

    # Both workshop outputs meet on the same belt before the shared long arm.
    for x,assembler in [(-73,-74),(-71,-70)]:
        arm((x,48),(assembler,46),(x,49))
        walk((x,49),(-72,51))
    arm((-72,53),(-72,51),(-72,55))
    walk((-72,55),(-72,56))
    # Machine outputs already have a bin. Give the recovered provider to the live iron lane.
    arm((-72,57),(-72,56),(-72,58))
    lane=stamp('kw_armfeed')
    belt=next(e for e in lane.entities.values() if lane.xy(e)==(13,37))
    assert belt.name=='transport-belt' and lane.dir(belt)==4
    pieces[13,37]=(belt,4,{(13,37)})
    assert pieces[13,39][0].name==provider.name
    assert pieces[12,38][0].name=='medium-electric-pole'
    assert any(e.name=='roboport' and max(abs(x-13),abs(y-39))<25
               for e in initial.entities.values() for x,y in [initial.xy(e)])
    arm((13,38),(13,37),(13,39))
    assert pieces[-72,58][0].name=='storage-chest'
    arm((-73,59),(-73,60),(-73,58))
    iron = walk((-73,58),(-73,39))
    assert {(-75,49),(-78,40)}<=iron
    arm((-72,39),(-73,39),(-70,39))
    for p,pole in [((13,38),(12,38)),((-73,59),(-73,61)),
                   ((-23,55),(-21,57)),((-22,55),(-21,57)),((-23,53),(-21,57))]:
        r = cat.entity(pieces[pole][0].name)['supply_area_distance']
        assert any(max(abs(x-pole[0]),abs(y-pole[1]))<r for x,y in pieces[p][2]),p

    # The steel line accepts both plates and blanks. Both plate arms are filtered.
    arm((-23,55),(-23,56),(-23,53))
    arm((-22,55),(-23,53),(-22,56))
    walk((-22,56),(-17,56))
    arm((-16,56),(-17,56),(-15,56))
    for p in [(-23,55),(-21,55)]:
        attrs = dict(pieces[p][0].attrs)
        assert attrs['use_filters']=='true'
        assert json.loads(attrs['filters'])==[dict(index=1,name='steel-plate')]
    rule = json.loads(dict(pieces[-23,55][0].attrs)['logistic_condition'])
    assert (rule['first_signal']['name'],rule['comparator'],rule['constant'])==('steel-chest','<',3)
    arm((-5,0),(-5,-1),(-4,2))
    arm((-3,0),(-4,2),(-3,-1))

    for name in ('kilnway-open.plan','kilnway.plan'):
        text = '\n'.join(s for s in Path(name).read_text().splitlines() if ' on platform-' not in s)
        orders = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',text)
        if WEST+'.fkp' in text:
            assert ('braidbin','0','-2') in orders and 'decon -16,-13,-16,-13' in text
        assert 'steel-chest=2' in text and 'recipe @-4,2 assembling-machine-1 storage-chest' in text
        for stem,a,b in [('starter',0,0),*orders]:
            if stem in (CASES,WEST,PLATE,'kw_crates') or (stem,a,b)==('braidbin','0','-2'):
                continue
            l = initial if stem=='starter' else stamp(stem)
            for e in l.entities.values():
                for x,y in l.cells(cat,e):
                    q = (x+int(a),y+int(b))
                    assert q not in pads and (q!=SPENT or stem=='starter'),(name,stem,q)
        print(name,len(pads),'clear cells, spent-cell bin aligned')
    print('Both machine outputs, iron intake, steel blanks, final chest press and local power verified.')


if __name__=='__main__':
    check()
