"""Trace the four-belt coal bypass and both outputs of the starter foundry.

Run python -B kw_steelstart.py in ember with PYTHONPATH=C:/fk.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import json
import re

from fk.api import Catalog, read_layout, read_reading
from fk.physics.lanephys import drop_lane, fed
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_steelstart'
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
OLD = {(-17,62):'requester-chest', (-18,62):'inserter',
       (-17,63):'inserter', (-30,62):'inserter'}
BELT = 'transport-belt'


def check(path, build=False):
    cat = Catalog.load()
    stamp = compile_site(cat, build, NAME)
    plan = Path(path).read_text()
    hopper = compile_site(cat, build, 'kw_ironfork')
    assert Path('kw_ironfork.plan').read_text() in plan
    active = NAME+'.fkp' in plan
    if active:
        assert 'kw_coalbox.fkp' not in plan
        assert 'decon -18,62,-17,63' in plan and 'decon -30,62,-30,62' in plan
        for x,y in OLD:
            assert f'upgrade @{x},{y} ' not in plan
        if 'coalMain: paste kw_pitcross.fkp' in plan:
            assert 'clearCoal: decon -2,69,-1,69' in plan and 'when built clearCoal' in plan
        else:
            assert 'upgrade @-2,69 inserter fast-inserter' in plan

    layout = read_reading('history90_layout.json').layout
    cells, parts = {}, {}
    _, blocked, _, chunks = terrain()

    def put(l, x0=0, y0=0, check_new=False):
        for e in l.entities.values():
            x,y = l.xy(e)
            q = x+x0,y+y0
            if not (-67 <= q[0] <= 0 and 42 <= q[1] <= 73):
                continue
            for a,b in l.cells(cat, e):
                p = a+x0,b+y0
                if check_new:
                    assert p not in cells, ('collision', p, cells.get(p))
                    assert p not in blocked and (p[0]//32,p[1]//32) in chunks, ('terrain',p)
                cells[p] = q
            parts[q] = e.name,l.dir(e) or 0,dict(e.attrs)

    put(layout)
    assert {q:parts[q][0] for q in OLD} == OLD
    assert (-18,63) not in cells
    for q in OLD:
        del cells[q], parts[q]
    placements = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan)
    bins=[]
    for stem,dx,dy in placements:
        if stem not in {NAME, 'kw_coalbox', 'kw_ironfork'}:
            l=read_layout(stem+'.fkp')
            put(l,int(dx),int(dy))
            bins.extend((x+int(dx),y+int(dy)) for e in l.entities.values()
                        if e.name=='iron-chest' for x,y in [l.xy(e)])
    put(stamp,check_new=True)
    put(hopper,check_new=True)
    assert parts[-21,64][0]=='iron-chest'
    bins.append((-21,64))
    # The shared chest press changes recipe on its assigned deadline. Check the
    # entire bill, even the two bins that the flight shop will need later.
    assert {(-21,64),(-60,53),(-78,50),(54,51)}<=set(bins)
    cost=cat.recipe('iron-chest')['ingredients'][0]['amount']
    assert len(bins)==len(set(bins))==9,bins
    assert f"recipe @-4,2 assembling-machine-1 iron-chest\n  carry iron-plate {len(bins)*cost} in @-4,2" in plan
    deadline = '93m05s' if Path(path).name == 'kilnway-open.plan' else '91m30s'
    assert f"when made iron-chest >= {len(bins)} or time >= {deadline}" in plan
    assert parts[-20,64][0]=='medium-electric-pole'
    assert parts[-7,54][0]=='roboport'
    assert abs(-21-(-7)) < 25 and abs(64-54)<25
    assert len(stamp.entities)==4
    for q in OLD:
        assert parts[q][:2]==(BELT,0 if q==(-17,63) else 12)

    def advance(q,d,amount=1):
        dx,dy = STEP[d]
        return q[0]+amount*dx,q[1]+amount*dy

    def arm(q,src,dst,item=None):
        n,d,a = parts[q]
        assert 'inserter' in n
        r = 2 if n=='long-handed-inserter' else 1
        ends = tuple(cells[advance(q,d,k)] for k in (r,-r))
        assert ends==(src,dst), (q,ends,src,dst)
        if item:
            assert a['use_filters']=='true' and {f['name'] for f in json.loads(a['filters'])}=={item}
        if parts[dst][0]==BELT:
            return drop_lane((d+8)%16,parts[dst][1])

    inbound = defaultdict(list)
    for q,(n,d,_) in parts.items():
        if n==BELT:
            inbound[advance(q,d)].append((d,q))

    def path(start,end,held):
        q = start
        visited = {q}
        while q!=end:
            p = advance(q,parts[q][1])
            assert p not in visited and parts[p][0]==BELT, (q,p)
            feeds = [(d,held if other==q else {}) for d,other in inbound[p]]
            held,lost = fed('belt',parts[p][1],feeds)
            assert not lost, (q,p,lost)
            visited.add(p)
            q = p
        return held,visited

    # The filtered arm drops coal on the right. Both ore belts feed from
    # the south and can only reach the left lane of the westbound trunk.
    if 'coalMain: paste kw_pitcross.fkp' in plan:
        from kw_pitcross import crossing
        crossing()
        assert parts[-1,69][:2]==parts[-2,69][:2]==(BELT,12)
    else:
        assert arm((-2,69),(-1,69),(-3,69),'coal')=='R'
    trunk,route = path((-3,69),(-31,55),{'R':{'coal'}})
    assert set(OLD) <= route and trunk.get('R')=={'coal'} and not trunk.get('L')
    assert arm((-21,63),(-21,64),(-21,62))=='R'
    topup,spur=path((-21,62),(-31,55),{'R':{'coal'}})
    assert topup==trunk and spur <= route
    for x in (-32,-37):
        ore,feed = path((x,63),(-31,55),{'L':{'ore'},'R':{'ore'}})
        assert ore.get('L')=={'ore'} and not ore.get('R')
    if 'coreMine: paste kw_deepcut.fkp' in plan:
        assert 'coalHand: decon -16,62,-16,62' in plan
        assert 'when built burnerRow and built coalHand' in plan
        assert parts[-16,62][:2]==(BELT,4)
        assert parts[-16,63][:2]==(BELT,0)
        assert parts[-17,62][:2]==(BELT,12)
    else:
        assert parts[-16,62][0]=='fast-inserter'
        arm((-16,62),(-17,62),(-15,62))
    arm((-62,56),(-61,56),(-63,56),'coal')
    arm((-62,57),(-61,57),(-63,57),'coal')
    assert {(-61,56),(-61,57)} <= route
    # One filtered pickup sends the remaining coal to the steel furnaces.
    assert arm((-30,55),(-31,55),(-29,55),'coal')=='R'
    coal,second = path((-29,55),(-48,50),{'R':{'coal'}})
    assert coal.get('L')=={'coal'} and not coal.get('R')
    for x in range(-48,-33,2):
        assert (x,55) in route and (x,50) in second
        arm((x,54),(x,55),(x,53))
        assert arm((x,51),(x,53),(x,50))=='R'
        arm((x,49),(x,50),(x,48))
        arm((x,46),(x,48),(x,45))
    # Lower row plates feed the original steel taps and the roboport gears.
    _,plates = path((-59,60),(-14,61),{'L':{'plate'},'R':{'plate'}})
    lower = [x for x in range(-59,-30) if (x,56) in parts and parts[x,56][0]=='inserter']
    assert len(lower)==15
    for x in lower:
        assert (x,55) in route and (x,60) in plates
        furnace = cells[x,58]
        assert 'furnace' in parts[furnace][0]
        arm((x,56),(x,55),furnace)
        arm((x,59),furnace,(x,60))
    for x in (-15,-14):
        arm((x,60),(x,61),(-14,58))
    assert parts[-14,58][2]['recipe']=='iron-gear-wheel'
    arm((-14,56),(-14,58),(-14,55))
    path((-14,55),(-13,54),{'L':{'gear'},'R':{'gear'}})
    arm((-14,54),(-13,54),(-16,53))
    assert parts[-16,53][2]['recipe']=='roboport'
    print('Verified the independent hopper and four belts against history90 and',len(placements),'pastes.')
    print('Right coal, left ore. East pickup, west pickup, eight steel pairs and 15 plate furnaces.')
    print('Both iron arms and the complete gear feed reach the roboport assembler.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', default='kilnway-open.plan')
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    check(args.plan,args.build)
