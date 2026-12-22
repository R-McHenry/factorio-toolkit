"""Supply the ten engine assemblers from the paired steel bank.

Run from ember with PYTHONPATH=C:/fk. This checks both plans in memory.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_researchdrive'
ORDER = """  # Build the engine belt with its steel bank, before the bus consumes belts.
  when done bank
  steelLift: paste kw_researchdrive.fkp @0,0 ghosts strict
  wire @-28,30 medium-electric-pole @-28,35 small-electric-pole copper
"""
OLD = (r'(?m)^  (?:at 110m\n  )?when done bank\n'
       r'  steelLift: paste kw_scholar_lift\.fkp @0,0 ghosts strict\n')


def integrated(plan):
    if 'steelLift: paste kw_researchdrive.fkp' in plan:
        return plan
    plan, changed = re.subn(OLD, ORDER, plan)
    assert changed == 1, 'expected one original steel lift'
    return plan


def check(plan):
    plan = integrated(plan)
    parsed = parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    assert plan.count('steelLift: paste ') == 1 and 'kw_scholar_lift.fkp' not in plan
    assert plan.count(ORDER)==1
    assert 'when done steelLift and made assembling-machine-2 >= 26 and (made roboport >= 2 or time >= 108m)' in plan
    cat = Catalog.load()
    lift = compile_site(cat, False, NAME)
    bill = Counter(e.name for e in lift.entities.values())
    assert bill == {'transport-belt':45, 'long-handed-inserter':1, 'small-electric-pole':1}, bill
    occupied = set()
    parts = {}
    def register(layout, dx, dy):
        for e in layout.entities.values():
            value = (e.name, layout.dir(e) or 0, dict(e.attrs).get('recipe'))
            for x,y in layout.cells(cat,e):
                q = x+dx,y+dy
                assert q not in occupied, (q, layout.name, value)
                parts[q] = value
    register(lift,0,0)
    occupied.update(parts)
    _,blocked,_,chunks = terrain()
    assert not occupied & blocked
    assert all((x//32,y//32) in chunks for x,y in occupied)
    register(read_reading('history90_layout.json').layout,0,0)
    for file,dx,dy,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if file != NAME and 'on platform' not in tail:
            register(read_layout(file+'.fkp'),int(dx),int(dy))
    for box in re.findall(r'^\s*(?:\w+: )?decon (-?\d+,-?\d+,-?\d+,-?\d+)',plan,re.M):
        x1,y1,x2,y2 = map(int, box.split(','))
        assert not any(x1<=x<=x2 and y1<=y<=y2 for x,y in occupied), box
    # The steel tail turns into a blind corner. Even with no inserter yet,
    # it cannot sideload onto the live eastbound copper belt at y=37.
    assert parts[-30,44][:2] == parts[-30,45][:2] == ('splitter',4)
    assert parts[-29,45][:2] == ('transport-belt',4)
    assert parts[-29,37][:2] == ('transport-belt',4)
    assert parts[-29,38][:2] == ('transport-belt',12) and (-30,38) not in parts
    assert parts[-29,36][:2] == ('long-handed-inserter',8)
    assert parts[-28,30][0] == 'medium-electric-pole'
    assert parts[-28,35][0] == 'small-electric-pole'
    assert dist((-28,30),(-28,35)) <= 7.5 and dist((-28,35),(-29,36)) <= 2
    # Trace every belt through the long-handed jump and the old steel line.
    seen = set()
    q = (-29,44)
    while q != (-14,19):
        assert q not in seen and parts[q][0] == 'transport-belt',q
        seen.add(q)
        u,v = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[parts[q][1]]
        q = (-29,34) if q == (-29,38) else (q[0]+u,q[1]+v)
    assert len(seen & occupied) == bill['transport-belt']
    for x in range(-43,-15,3):
        assert (x+1,19) in seen and parts[x+1,17][:2] == ('long-handed-inserter',8)
        assert parts[x,15][2] == 'engine-unit'
    print('Paired bank to ten engine assemblers, copper clear, bill',dict(bill))


if __name__ == '__main__':
    for filename in ('kilnway-open.plan','kilnway.plan'):
        print(filename)
        check(Path(filename).read_text())
