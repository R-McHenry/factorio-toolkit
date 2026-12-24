"""Size and trace the iron supply for the two starter belt presses.

Run python -B kw_pressore.py from ember with PYTHONPATH=C:/fk.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site, DIRECTIONS

MINE = 'kw_pressore'
CROSS = 'kw_pressore_cross'
ORDER = """# Feed both belt-press rows from eleven drills on the starter patch.
[
  at 90m40s
  pressOre: paste kw_pressore.fkp @0,0 ghosts strict
  when done ridge
  wire @-15,87 small-electric-pole @-16,81 small-electric-pole copper
]
# Remove the approach to the old mixing tile. The tunnel and the coal
# overpass can then be built at the same time without crossing inventories.
[
  when built beltMill and have underground-belt >= 2
  pressNorth: decon -1,68,-1,68
  pressSouth: decon -1,70,-1,70
  when built pressNorth and built pressSouth
  pressCross: paste kw_pressore_cross.fkp @0,0 ghosts strict
  clearCoal: decon -2,69,-1,69
  when built clearCoal
  coalMain: paste kw_pitcross.fkp @0,0 ghosts strict
]
"""


def integrated(plan):
    if 'pressOre: paste kw_pressore.fkp' in plan:
        return plan
    anchor = '# Second local ore feed for the starter construction presses.'
    assert plan.count(anchor) == 1
    return plan.replace(anchor, ORDER + anchor)


def check(plan):
    plan = integrated(plan)
    assert ORDER in plan
    for y in (52,55):
        assert f'turn @24,{y} long-handed-inserter' not in plan
    assert 'recipe @22,53 assembling-machine-1 splitter' in plan
    assert 'recipe @22,56 assembling-machine-1 underground-belt' in plan
    assert re.search(r'when built millClear[^\n]*\n  beltMill:',plan)
    assert 'when built relaySteel and research fast-inserter' in plan
    parsed = parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    cat = Catalog.load()
    stamps = {name:compile_site(cat,False,name) for name in (MINE,CROSS,'kw_speedway')}
    parts = {}
    holes = {(-1,68),(-1,70)}
    initial = read_reading('history90_layout.json').layout
    def add(layout, dx=0, dy=0, fresh=False):
        for e in layout.entities.values():
            x,y = layout.xy(e)
            if not (-22 <= x+dx <= 20 and 50 <= y+dy <= 95):
                continue
            for i,j in layout.cells(cat,e):
                q = (i+dx,j+dy)
                if fresh:
                    assert q not in parts, (q,parts.get(q))
                parts[q] = (e.name,layout.dir(e) or 0,dict(e.attrs))
    add(initial)
    assert parts[-7,54][0] == 'roboport'
    for f,dx,dy,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if f not in stamps and 'on platform' not in tail:
            add(read_layout(f+'.fkp'),int(dx),int(dy))
    for q in holes:
        assert parts.pop(q)[:2] == ('transport-belt',0)
        assert f'decon {q[0]},{q[1]},{q[0]},{q[1]}' in plan
    _,blocked,_,chunks = terrain()
    bill = Counter()
    occupied = set()
    for name,site in stamps.items():
        assert plan.count('paste '+name+'.fkp @0,0 ghosts strict') == 1
        add(site, fresh=True)
        for e in site.entities.values():
            bill[e.name] += 1
            for x,y in site.cells(cat,e):
                assert max(abs(x+7),abs(y-54)) < 55
                assert (x//32,y//32) in chunks and (x,y) not in blocked
                occupied.add((x,y))
    for box in re.findall(r'^\s*(?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',plan,re.M):
        a,b,c,d = map(int, box.split(','))
        assert not any(a<=x<=c and b<=y<=d for x,y in occupied-holes)
    assert bill == {'electric-mining-drill':5, 'small-electric-pole':2, 'inserter':3,
                    'transport-belt':32, 'underground-belt':2, 'passive-provider-chest':1}
    # The power chain joins the standing medium pole at the east end.
    poles = [(-4,85),(-10,87),(-15,87),(-16,81)]
    assert parts[-5,80][0] == 'medium-electric-pole'
    for x,y in poles:
        assert parts[x,y][0] == 'small-electric-pole'
    for (x,y),(i,j) in zip([(-5,80)]+poles,poles):
        assert dist((x,y),(i,j))<=7.5
        assert any(f'wire @{a},{b} ' in line and f' @{c},{d} ' in line
                   for a,b,c,d in ((x,y,i,j),(i,j,x,y)) for line in plan.splitlines())
    ore = {(int(x),int(y)):int(n) for x,y,n in
           re.findall(r'(-?\d+),(-?\d+)=(\d+)',Path('southiron.txt').read_text())}
    def trace(q,end):
        seen = set()
        while q != end:
            kind,d,attrs = parts[q]
            assert q not in seen and kind == 'transport-belt', (q,kind)
            seen.add(q)
            u,v = DIRECTIONS[d]
            q = q[0]+u,q[1]+v
        return seen
    drills = {stamps[MINE].xy(e) for e in stamps[MINE].entities.values()
              if e.name == 'electric-mining-drill'}
    assert len(drills)==5
    counts = {}
    for x,y in drills:
        counts[x,y] = sum(ore.get((x+a,y+b),0) for a in range(-2,3) for b in range(-2,3))
        assert counts[x,y] >= 2000
        assert any(max(abs(x-i),abs(y-j))<=3 for i,j in poles), (x,y)
    drills.update((x,y) for x in (-14,-11,-8) for y in (81,85))
    for x,y in drills:
        assert parts[x,y][0] == 'electric-mining-drill'
        u,v = DIRECTIONS[parts[x,y][1]]
        path = trace((x+2*u,y+2*v),(-1,70))
        assert {(-1,76),(-1,77)} <= path
    # The upper ore crossing leaves a coal-only belt at (-1,69).
    for y,end in ((70,'in'),(68,'out')):
        assert parts[-1,y][:2] == ('underground-belt',0) and parts[-1,y][2]['ug']==end
    assert parts[0,69][:2] == ('transport-belt',12)
    assert parts[-2,69][:2] == parts[-1,69][:2] == ('transport-belt',12)
    assert (-2,69) in trace((0,69),(-14,70))
    assert parts[-1,62][:2] == ('transport-belt',8)
    top = trace((-1,67),(7,63))
    assert (-1,64) in top and (-1,63) in top
    assert parts[0,70][:2] == ('inserter',0)
    bottom = trace((1,77),(13,74))
    assert (1,74) in bottom
    trace((0,71),(1,74))
    for y in (76,77):
        assert parts[0,y][:2] == ('inserter',12)
        assert f'upgrade @0,{y} inserter fast-inserter' in plan
    for y,n in ((66,4),(72,6)):
        for k in range(n):
            x = (1 if y == 66 else 3) + 2*k
            assert parts[x,y][0] == 'stone-furnace'
            assert f'upgrade @{x},{y} stone-furnace steel-furnace' in plan
            if y == 66:
                assert (x-1,63) in top and parts[x-1,64][:2]==('inserter',0)
                assert parts[x-1,67][:2]==('inserter',0)
            else:
                assert (x-1,74) in bottom and parts[x-1,73][:2]==('inserter',8)
                assert parts[x-1,70][:2]==('long-handed-inserter',8)
    trace((0,68),(16,68))
    for x in (12,16):
        assert parts[x,67][:2] == ('fast-inserter',8)
    assert parts[13,65][2].get('recipe') == 'iron-gear-wheel'
    assert parts[17,65][2].get('recipe') == 'transport-belt'
    # Check the transfers around the upgraded presses and their two outputs.
    for x in (13,17):
        assert f'upgrade @{x},65 assembling-machine-1 assembling-machine-2' in plan
    assert parts[15,65][0]=='medium-electric-pole'
    assert parts[19,66][0]=='small-electric-pole'
    assert 'wire @15,65 medium-electric-pole @19,66 small-electric-pole copper' in plan
    for x,y,dir_ in [(13,67,8),(15,64,12),(15,66,12),(19,64,12)]:
        assert parts[x,y][:2]==('inserter',dir_)
        assert min(max(abs(a-x),abs(b-y))-radius for a,b,radius in
                   [(15,65,3),(19,66,2)])<=0
    assert parts[17,63][:2]==('fast-inserter',8)
    assert parts[17,62][0]=='storage-chest' and parts[20,64][0]=='passive-provider-chest'
    assert int(parts[20,64][2]['bar'])==3
    # Western steel feeds a filtered pickup after the third furnace as well as the second.
    for x in (-21,-19):
        assert parts[x,55][:2]==('inserter',8)
        assert 'steel-plate' in str(parts[x,55][2].get('filters'))
        assert parts[x,54][:2]==parts[x,56][:2]==('transport-belt',4)
    assert 'request @-19,53 requester-chest advanced-circuit=45 steel-plate=24' in plan
    for x in (-75,-74):
        assert plan.count(f'upgrade @{x},61 inserter fast-inserter')==1
    assert 'when built bank and made roboport >= 2' in plan
    for x in range(-48,-33,2):
        for y in (48,53):
            assert f'upgrade @{x},{y} stone-furnace steel-furnace' in plan
    supply = len(drills)*0.5*60
    capacity = 10*2*60/3.2
    demand = (0.75*60/0.5)*3
    assert min(supply,capacity) >= demand
    print('Nominal per minute',supply,'ore,',capacity,'smelting capacity,',demand,'press demand')
    print('Ore in each new drill footprint at survey time',counts)
    print('Bill',dict(bill))


if __name__ == '__main__':
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text())
