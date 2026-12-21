"""Reinforce existing research rows while the eastern campus is building.

Run python -B kw_blueshift.py from ember with PYTHONPATH=C:/fk.
"""
from collections import Counter
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_blueshift'
ORDERS = """# The second local iron row now feeds the belt press. Return its old
# share of the split to the gears, boards and arms serving green science.
[
  at 103m
  when built study and built beltMill and built pressCross
  turn @9,57 transport-belt N
]
# The first copper split supplies both the south reserve and the science
# trunk. One yellow arm shifts up to about 50 plates/min back north.
[
  at 103m
  when done hatchery and done scienceCopper and done sideLanes
  upperCopper: paste kw_blueshift.fkp @0,0 ghosts strict
  wire @-53,8 small-electric-pole @-47,9 small-electric-pole copper
]
# Keep both gears and iron flowing on the original red and green rows.
[
  when built techGears and research fast-inserter
  upgrade @2,29 inserter fast-inserter
  upgrade @3,33 inserter fast-inserter
]
[
  at 107m
  upgrade @-10,16 assembling-machine-1 assembling-machine-2
  upgrade @-8,20 inserter fast-inserter
]
# The eastern eight blue machines add 30 packs/min. The west has twelve
# already. Bring the original six western front machines up to AM2.
[
  when built westMotors and (made assembling-machine-2 >= 55 or time >= 127m)
  upgrade @16,25 assembling-machine-1 assembling-machine-2
  upgrade @24,25 assembling-machine-1 assembling-machine-2
  upgrade @25,-10 assembling-machine-1 assembling-machine-2
  upgrade @28,-10 assembling-machine-1 assembling-machine-2
  upgrade @31,-10 assembling-machine-1 assembling-machine-2
  upgrade @34,-10 assembling-machine-1 assembling-machine-2
  upgrade @37,-10 assembling-machine-1 assembling-machine-2
  upgrade @40,-10 assembling-machine-1 assembling-machine-2
]
"""


def integrated(plan):
    if 'upperCopper: paste kw_blueshift.fkp' in plan:
        return plan
    # Release the four green upgrades locally, even with the east bus incomplete.
    pairs = [
        ('  when built labLine and have assembling-machine-2 >= 6',
         '  when built study and (made assembling-machine-2 >= 44 or time >= 118m)'),
        ('  upgrade @-10,16 assembling-machine-1 assembling-machine-2\n',''),
        ('  when research worker-robots-speed-2\n  turn @20,34 inserter N',
         '  when research worker-robots-speed-2 and built armWing and time >= 135m\n  turn @20,34 inserter N')
    ]
    for old,new in pairs:
        assert plan.count(old) == 1,old
        plan = plan.replace(old,new)
    i = plan.rindex('\n)\nend ')
    return plan[:i] + '\n' + ORDERS + plan[i:]


def check(plan):
    plan = integrated(plan)
    parsed = parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    cat = Catalog.load()
    stamp = compile_site(cat,False,NAME)
    cells = {}
    machines = Counter()
    def add(layout,dx=0,dy=0):
        for e in layout.entities.values():
            kind,d = e.name,layout.dir(e) or 0
            recipe = dict(e.attrs).get('recipe')
            if recipe == 'chemical-science-pack':
                machines[kind] += 1
            x,y = layout.xy(e)
            if -55<=x+dx<=60 and -29<=y+dy<=74:
                for u,v in layout.cells(cat,e):
                    cells[u+dx,v+dy] = (kind,d,recipe)
    add(read_reading('history90_layout.json').layout)
    for f,dx,dy,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if f != NAME and 'on platform' not in tail:
            add(read_layout(f+'.fkp'),int(dx),int(dy))
    _,blocked,_,chunks = terrain()
    dy = 11 if 'upperCopper: paste kw_blueshift.fkp @0,11 ' in plan else 0
    for e in stamp.entities.values():
        for x,y in stamp.cells(cat,e):
            p=(x,y+dy)
            assert p not in cells and p not in blocked and (p[0]//32,p[1]//32) in chunks,p
    add(stamp,0,dy)
    assert cells[-53,8+dy][0] == cells[-47,9+dy][0] == 'small-electric-pole'
    assert dist((-53,8),(-47,9)) < 7.5 and dist((-47,9),(-48,8)) < 2
    assert cells[-50,8][:2] == ('splitter',4)
    assert all(cells[-49,y][:2]==('transport-belt',8) for y in range(8,9+dy))
    assert cells[-48,8+dy][:2] == ('inserter',12)
    assert cells[-47,8+dy][:2] == ('transport-belt',0)
    assert cells[-47,7][:2] == ('transport-belt',4)
    if dy:
        assert (-47,18) not in cells
        assert 'when built upperCopper\n  turn @-47,19 transport-belt E' in plan
        assert all(cells[-50,y][:2] == ('inserter',4) for y in (13,14))
    assert all(cells[-46,y][:2] == ('transport-belt',0) for y in range(-27,20 if dy else 8))
    assert all(cells[x,-28][:2] == ('transport-belt',4) for x in range(-46,-10))
    # The original splitter feeds x9 at both y56 and y57. The upper belt
    # already runs north, so only the second outlet needs a turn.
    assert cells[8,57][:2] == ('splitter',4)
    assert cells[9,57][:2] == ('transport-belt',4)
    assert all(cells[9,y][:2] == ('transport-belt',0) for y in range(39,57))
    assert all(cells[8,y][:2] == ('inserter',4) for y in (38,39))
    assert cells[11,36][:2] == ('long-handed-inserter',8)
    assert cells[11,33][:2] == ('inserter',8)
    assert cells[12,31][2]=='electronic-circuit' and cells[20,32][2]=='inserter'
    assert all(cells[22,y][2]=='logistic-science-pack' for y in (41,44,47,50))
    for x,y,kind in re.findall(r'upgrade @(-?\d+),(-?\d+) (\S+)',ORDERS):
        x,y = int(x),int(y)
        assert cells[x,y][0] == kind,(x,y,cells[x,y])
        assert plan.count(f'upgrade @{x},{y} {kind} ') == 1,(x,y)
    assert machines == {'assembling-machine-1':12,'assembling-machine-2':8},machines
    print('West and east blue machines after upgrades, nominal packs/min',6*2.5+6*3.75,8*3.75)


if __name__ == '__main__':
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text())
