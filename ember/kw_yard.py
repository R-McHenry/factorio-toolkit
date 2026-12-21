"""Turn the unused second iron through lane into an overflow building yard.

Compile with python -B kw_yard.py --build from ember. The mill keeps its
normal outlets and only replaces one straight belt before ghosts are sent.
"""
from collections import Counter, defaultdict
from pathlib import Path
from math import dist
import re
import sys
import json
from fk.api import Catalog, read_layout
from spine_build import Parts

MILL = 'kw_yard_mill'
SHOP = 'kw_yard'
ANCHOR = (158,47)
BELT,UG,SPLIT = 'transport-belt','underground-belt','splitter'
GEAR,IRON,GREEN = 'iron-gear-wheel','iron-plate','electronic-circuit'
CAPS = {BELT:1050,UG:160,SPLIT:64}
F = 'fast-inserter'
A = 'assembling-machine-2'
P = 'small-electric-pole'


def build():
    original = Path('sb_second.ent').read_text()
    cut = 'transport-belt 157,59 E'
    assert original.count(cut)==1
    m = Parts()
    m.lines = original.replace(cut,'splitter 157,59 E output_priority=right').splitlines()
    m.save(MILL,Path('sb_second.fk').read_text().replace('sb_second.ent',MILL+'.ent'))

    p = Parts()
    def bin_at(x,y,d,product,slots):
        dx,dy = {'E':(-1,0),'W':(1,0),'S':(0,-1)}[d]
        signal = dict(comparator='<',constant=CAPS[product],first_signal=dict(name=product,type='item'))
        rule = json.dumps(signal,separators=(',',':'))
        p.put(F,x,y,f"{d} connect_to_logistic_network=true logistic_condition='{rule}'")
        p.put('storage-chest',x+dx,y+dy,'bar='+str(slots))

    # The right output stays on the iron spine. The left output crosses
    # underneath engines and boards and turns east above the machine row.
    p.col(0,11,11,'N')  # Let both lanes turn before entering the tunnel.
    p.put(UG,0,10,'N ug=in')
    p.put(UG,0,6,'N ug=out')
    p.col(0,1,5,'N')
    p.row(0,29,0)
    for x in (3,11):
        p.put(A,x,3,'recipe='+GEAR)
        p.put(A,x+4,3,'recipe='+BELT)
        for i in (x-1,x+1,x+3):
            p.put(F,i,1,'N')
        p.put(F,x+2,3,'W')
        for i in (x+3,x+5):
            p.put(F,i,5,'N')
    # The belt lane supplies the underground press before the three
    # independent stock arms. The splitter uses any remaining belts.
    p.row(6,28,6)
    p.put(A,22,3,'recipe='+UG)
    p.put(A,29,3,'recipe='+SPLIT)
    for x in (22,28):
        p.put(F,x,1,'N')
        p.put(F,x,5,'S')
    # Reach past the local lane into the green return at y=55.
    p.put('long-handed-inserter',30,6,'S')
    bin_at(24,2,'W',UG,4)
    bin_at(27,2,'E',SPLIT,2)
    for x in (24,26,27):
        bin_at(x,5,'S',BELT,5)
    for x in (3,7,11,15,20,24,29):
        p.pole(x,1)
    for x in (3,7,11,15,20,25,29):
        p.pole(x,5)
    p.pole(4,7)
    p.pole(4,14)
    p.save(SHOP,'''module OverflowYard box (0,0) (30,14) {
  line = Literal<file="kw_yard.ent"> @(0,0)
  port plates: in iron-plate @(0,11,s)
  port boards: in electronic-circuit @(30,6,s)
}
yard = OverflowYard @(158,47)
''')


def orders():
    return """[
  # Charge the yard before releasing the big eastern construction orders.
  when done secondMill and done south
  yard: paste kw_yard.fkp @0,0 ghosts strict
  wire @162,67 small-electric-pole @162,61 small-electric-pole copper
]"""


def cells(cat,layout):
    result = {}
    for e in layout.entities.values():
        for q in layout.cells(cat,e):
            assert q not in result,q
            result[q] = (e.name,layout.dir(e) or 0,dict(e.attrs))
    return result


def check():
    cat = Catalog.load()
    plan = Path('kilnway.plan').read_text()
    old = cells(cat,read_layout('sb_second.fkp'))
    mill = cells(cat,read_layout(MILL+'.fkp'))
    from kw_stores import alias
    active=alias(SHOP,plan)
    yard = read_layout(active+'.fkp')
    grid = cells(cat,yard)
    assert old.pop((157,59))[:2]==(BELT,4)
    tee = {q:mill.pop(q) for q in ((157,58),(157,59))}
    assert old==mill
    assert all((n,d,a['output_priority'])==(SPLIT,4,'right') for n,d,a in tee.values())
    assert all(mill[x,59][:2]==(BELT,4) for x in (156,158))
    assert grid[158,58][:2]==(BELT,0)
    assert grid[158,57]==(UG,0,{'ug':'in'}) and grid[158,53]==(UG,0,{'ug':'out'})
    assert all(grid[158,y][:2]==(BELT,0) for y in range(48,53))
    assert all(grid[x,47][:2]==(BELT,4) for x in range(158,188))
    assert all(grid[x,53][:2]==(BELT,4) for x in range(164,187))
    assert not grid.keys() & (mill.keys()|tee.keys())
    installed = {}
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)):
        if stem in ('sb_second',MILL,active):continue
        l = read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                q = i+int(a),j+int(b)
                assert q not in grid and q not in tee,(q,stem,e.name)
                installed[q] = e.name
    assert installed[188,55]==BELT and installed[162,67]==P
    assert installed[207,74]=='roboport'
    # Check every electrical consumer, port radius, and actual copper path.
    starts = {(162,67)}
    wires = [((162,67),(162,61))]+[(yard.xy(yard.entities[w.a]),yard.xy(yard.entities[w.b]))
                                   for w in yard.wires if w.colour=='copper']
    for _ in wires:
        for a,b in wires:
            assert dist(a,b)<=7.5
            if a in starts or b in starts: starts.update((a,b))
    assert {q for q,(n,_,_) in grid.items() if n==P}==starts-{(162,67)}
    rad = cat.entity('roboport')['logistic_radius']
    totals = Counter()
    inputs = defaultdict(Counter)
    for e in yard.entities.values():
        x,y = yard.xy(e)
        n,d,a = grid[x,y]
        if n==A or 'inserter' in n:
            assert min(max(abs(i-x),abs(j-y)) for i,j in starts)<=2,(n,x,y)
        if n=='storage-chest' or 'logistic_condition' in a:
            assert -rad<=x-207<rad and -rad<=y-74<rad,(n,x,y)
        if 'inserter' not in n:continue
        dx,dy = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
        reach = 2 if n=='long-handed-inserter' else 1
        src = x+dx*reach,y+dy*reach
        dst = x-dx*reach,y-dy*reach
        n2,_,a2 = grid[dst]
        if src==(188,55): item = GREEN
        elif grid[src][0]==A: item = grid[src][2]['recipe']
        else:
            assert grid[src][0]==BELT
            item = {47:IRON,53:BELT}[src[1]]
        if n2=='storage-chest':
            assert a['connect_to_logistic_network']=='true'
            rule = json.loads(a['logistic_condition'])
            assert (rule['first_signal']['name'],rule['comparator'],rule['constant'])==(item,'<',CAPS[item])
            totals[item]+=1
        elif n2==BELT:
            assert item==BELT and dst[1]==53
        else:
            assert n2==A
            inputs[a2['recipe']][item]+=1
    assert totals=={UG:1,SPLIT:1,BELT:(3 if active==SHOP else 2)}
    for product in (BELT,GEAR,UG,SPLIT):
        assert set(inputs[product])=={i['name'] for i in cat.recipe(product)['ingredients']}
    assert inputs[GEAR][IRON]==4 and inputs[BELT][GEAR]==2
    with Path('../.game/ember/plays/kw_switch124.jsonl').open() as stream:
        base = [json.loads(line) for line in stream if 'kw_range.lua' in line and 'hostiles' in line][-1]
    survey = json.loads(base['changed']['lines'][0])
    wet = set(map(tuple,survey['wet']))
    for x,y in grid.keys()|tee.keys():
        assert (x,y) not in wet and not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs'])
    if 'paste kw_yard.fkp' in plan:
        assert orders() in plan and 'paste kw_yard_mill.fkp' in plan
    print('Overflow yard checked for through priority, reach, power, terrain, footprints and recipe inputs.')
    print(Counter(e.name for e in yard.entities.values()))


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()

# Shared stores
