"""Check the twin iron feed with native FK, the initial map and observed plate stock.

Run python -B kw_twintap.py from C:/fk/ember with PYTHONPATH=C:/fk.
To regenerate the stamp after changing the module, add --build.
"""
import json
import re
import sys
from pathlib import Path
from fk.api import Catalog, read_layout, read_reading
from make_kilnway import build

NAME = 'kw_twintap'
BASE = 'kw_crate_green'
B, I, L = 'transport-belt', 'inserter', 'long-handed-inserter'
P, M = 'small-electric-pole', 'medium-electric-pole'
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
NEW = {(-4,41):(L,4), (-6,41):(B,8), (-6,42):(B,8), (-6,43):(B,12),
       (-7,43):(B,12), (-7,42):(I,8)}


def check():
    cat = Catalog.load()

    def footprint(layout, dx=0, dy=0):
        return {(x+dx,y+dy):(e.name,layout.dir(e) or 0,dict(e.attrs))
                for e in layout.entities.values() for x,y in layout.cells(cat,e)}

    plan = Path('kilnway.plan').read_text().replace(BASE+'.fkp', NAME+'.fkp')
    line = 'robotBoards: paste '+NAME+'.fkp @0,0 ghosts strict'
    assert plan.count(line)==1 and plan.index('decon -7,38,-7,38') < plan.index(line)
    original = footprint(read_layout(BASE+'.fkp'))
    layout = read_layout(NAME+'.fkp')
    cells = footprint(layout)
    assert cells.keys()-original.keys()==NEW.keys()
    assert all(cells[q]==a for q,a in original.items())
    assert all(cells[q][:2]==a for q,a in NEW.items())
    assert json.loads(cells[-4,41][2]['filters'])[0]['name']=='iron-plate'
    assert cells[-4,41][2]['use_filters']=='true'
    assert json.loads(cells[-8,42][2]['logistic_condition'])['constant']==110

    initial = read_reading('history90_layout.json')
    starter = footprint(initial.layout)
    assert cells.keys() & starter.keys()=={(-9,39),(-8,39),(-7,39)}
    assert all(starter[q][0]=='roboport' for q in cells.keys() & starter.keys())
    assert starter[-2,41][:2]==starter[-3,40][:2]==(B,0)
    plate = lambda holds: sum(n for _,item,n in holds if item=='iron-plate')
    assert plate(initial.seen['?/-2,41,transport-belt'].holds)==8
    assert starter[-4,38][0]==M

    shared = dict(starter)
    for stamp,a,b,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if stamp==NAME or 'on platform-' in suffix:
            continue
        other = footprint(read_layout(stamp+'.fkp'), int(a), int(b))
        assert not cells.keys() & other.keys(), (stamp, cells.keys() & other.keys())
        shared.update(other)
    shared.update(cells)
    terrain = json.loads(Path('kw_rim_survey.json').read_text())
    for x,y in cells:
        assert [x//32,y//32] in terrain['chunks']
        assert not any(row==y and a<=x<=b for a,row,b in terrain['water'])
        assert not any(a<x+1 and x<c and b<y+1 and y<d for a,b,c,d in terrain['cliffs'])

    # A direct tap remains on x=-3. The second tap leaves both through belts intact.
    def hand(q,source,target):
        name,d,_ = shared[q]
        dx,dy = STEP[d]
        reach = {L:2, I:1, 'fast-inserter':1}[name]
        x,y = q
        assert (x+reach*dx,y+reach*dy)==source and source in shared
        assert (x-reach*dx,y-reach*dy)==target and target in shared

    hand((-5,40),(-3,40),(-7,40))
    hand((-4,41),(-2,41),(-6,41))
    hand((-7,42),(-7,43),(-7,41))
    route = [(-6,41),(-6,42),(-6,43),(-7,43)]
    for (x,y),nxt in zip(route,route[1:]):
        dx,dy = STEP[cells[x,y][1]]
        assert (x+dx,y+dy)==nxt
    assert shared[-7,41][2]['recipe']=='electronic-circuit'
    hand((-8,42),(-8,41),(-8,43))
    assert shared[-8,43][0]=='storage-chest'
    for y in (39,40,41):
        hand((-10,y),(-11,y),(-9,y))
    for x in (-12,-11):
        hand((x,38),(x,37),(x,39))
    assert 'wire @-4,38 medium-electric-pole @-10,38 small-electric-pole copper' in plan
    assert 'wire @-10,38 small-electric-pole @-9,42 small-electric-pole copper' in plan
    for q,p,pole in [((-4,41),(-4,38),M),((-7,42),(-9,42),P)]:
        assert shared[p][0]==pole
        assert max(abs(a-b) for a,b in zip(q,p)) <= cat.pole_supply(pole)
    print('Original machines, shared box, cap and wires preserved. Added',len(NEW),'tiles.')

    samples = []
    with Path('../.game/ember/plays/kw_lift105.jsonl').open() as stream:
        for line in stream:
            if 'seen' not in line or 'read ' not in line:
                continue
            r = json.loads(line)
            if r['row']!='view':
                continue
            view = {}
            for k,f in r['result']['seen'].items():
                x,y,name = k.split('/')[-1].split('#')[0].split(',')
                x,y = int(x),int(y)
                if -17<=x<=2 and 33<=y<=48:
                    view[x,y] = (name,f)
            if not {(-4,38),(-2,41),(-3,40),(-8,40),(-8,43)}<=view.keys():
                continue
            for q,(name,f) in view.items():
                assert not cat.cells(name,q,0) & NEW.keys(), (q,name)
            assert view[-4,38][0]==M and view[-4,38][1]['state']=='standing'
            assert view[-2,41][0]==view[-3,40][0]==B
            samples.append((r['tick']/3600,plate(view[-3,40][1]['holds']),plate(view[-2,41][1]['holds'])))
    assert len(samples)>=2 and samples[-1][1:]==(0,4), samples
    print('kw_lift105 minute, old iron pickup, second pickup',samples)
    print('Nominal second feed',round(60*min(cat.inserter_throughput(n) for n in (L,I)),1),'plates/min')


if __name__=='__main__':
    if '--build' in sys.argv:
        build(NAME)
    check()
