"""Collect surplus red circuits beyond blue science and fill the second robot press.

Run python -B kw_haulrun.py from ember with PYTHONPATH=C:/fk.
"""
from pathlib import Path
import json
import re
from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_haulrun'
OLD="""[
  when built hatchTip and research logistic-robotics
  recipe @-28,1 assembling-machine-2 logistic-robot
  carry advanced-circuit 24 in @-28,1 --slot 0
]
on courierRed repeat 160s when research logistic-robotics and built hatchTip and robots logistic < 500 and free advanced-circuit >= 69 do carry advanced-circuit 24 in @-28,1 --slot 0
"""
ORDERS="""# Only red circuits left after the final blue science pickup reach this bin.
# The engine lane stays on the belt. The first ten ports have first claim.
[
  # Collect the full belt before the explosives research completes.
  when made roboport >= 2 or time >= 106m
  blueTail: paste kw_haulrun.fkp @0,0 ghosts strict
]
# The north press keeps its two frame sources and makes builders. Feed
# the south press by deployments, one 20-hauler batch at a time. Give
# the next two ports a turn unless a full port's red stock would remain.
[
  when built hatchTip and research logistic-robotics and made roboport >= 10
  recipe @-28,1 assembling-machine-2 logistic-robot
  carry advanced-circuit 40 in @-28,1 --slot 0
  when robots logistic >= 70 and (made roboport >= 11 or free advanced-circuit >= 85)
  carry advanced-circuit 40 in @-28,1 --slot 0
  when robots logistic >= 90
  carry advanced-circuit 40 in @-28,1 --slot 0
  when robots logistic >= 110 and (made roboport >= 12 or free advanced-circuit >= 85)
  carry advanced-circuit 40 in @-28,1 --slot 0
  when robots logistic >= 130
  carry advanced-circuit 40 in @-28,1 --slot 0
]
on courierRed repeat 160s when research logistic-robotics and built hatchTip and made roboport >= 10 and robots logistic >= 150 and robots logistic < 500 and free advanced-circuit >= 69 do carry advanced-circuit 24 in @-28,1 --slot 0
"""


def integrated(text):
    if ORDERS in text:
        return text
    assert text.count(OLD)==1
    return text.replace(OLD,ORDERS)


def check(file,cat,base,tap):
    text=integrated(Path(file).read_text())
    assert integrated(text)==text
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells={}
    def add(layout,dx=0,dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            if -34<=x+dx<=60 and -30<=y+dy<=12:
                for a,b in layout.cells(cat,e):
                    cells[a+dx,b+dy]=(e.name,layout.dir(e) or 0,dict(e.attrs))
    add(base)
    assert cells[8,8][0]=='roboport' and cells[22,-14][0]=='small-electric-pole'
    for stem,a,b,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem!=NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(a),int(b))
    _,blocked,_,chunks=terrain()
    for e in tap.entities.values():
        x,y=tap.xy(e)
        assert (x,y) not in cells and (x,y) not in blocked and (x//32,y//32) in chunks
        assert max(abs(x-8),abs(y-8)) < cat.entity('roboport')['logistic_radius']
        assert max(abs(x-22),abs(y+14)) < cat.entity('small-electric-pole')['supply_area_distance']
    add(tap)
    # The mixed belt goes west past every blue press before the recovery arm.
    assert all(cells[x,-13][:2]==('transport-belt',12) for x in range(22,59))
    for x in range(25,59,3):
        assert cells[x,-10][2]['recipe']=='chemical-science-pack'
    assert cells[25,-12][:2]==('inserter',0)
    assert cells[21,-13][:2]==('inserter',4)
    attrs=cells[21,-13][2]
    assert attrs['use_filters']=='true'
    assert json.loads(attrs['filters'])==[{'index':1,'name':'advanced-circuit'}]
    assert json.loads(attrs['logistic_condition'])['constant']==90
    assert cells[20,-13][0]=='storage-chest'
    # Frames from the north and east approach only the builder. The west
    # and south feeds pass the hauler first, then continue to the builder.
    for pt in ((-19,-2),(-16,1),(-22,1),(-19,4)):
        assert cells[pt][2]['recipe']=='flying-robot-frame'
    assert all(cells[-25,y][:2]==('transport-belt',0) for y in range(-5,8))
    assert all(cells[x,-5][:2]==('transport-belt',12) for x in range(-24,-12))
    assert all(cells[-13,y][:2]==('transport-belt',0) for y in range(-4,2))
    assert all(cells[x,7][:2]==('transport-belt',12) for x in range(-24,-18))
    for y in (1,-5):
        assert cells[-28,y][2]['recipe']=='construction-robot'
        assert cells[-26,y][:2]==('inserter',4)
        assert cells[-30,y][:2]==('inserter',4)
        assert 'filters' not in cells[-30,y][2]
    assert all(cells[-31,y][:2]==('transport-belt',0) for y in range(-26,2))
    assert all(cells[x,-27][:2]==('transport-belt',4) for x in range(-31,-14))
    assert cells[-14,-26][:2]==('fast-inserter',0)
    assert 'filters' not in cells[-14,-26][2] and cells[-14,-23][0]=='roboport'
    print(file,'checked tail after all 12 blue presses, red filter, both frame routes and dispatch.')


if __name__=='__main__':
    cat=Catalog.load()
    tap=compile_site(cat,False,NAME)
    base=read_reading('history90_layout.json').layout
    for file in ('kilnway-open.plan','kilnway.plan'):
        check(file,cat,base,tap)
    red=cat.recipe('logistic-robot')['ingredients'][0]
    assert red['name']=='advanced-circuit' and red['amount']==2
    assert ORDERS.count('carry advanced-circuit 40 in @-28,1 --slot 0')*40==100*red['amount']
    assert next(x['amount'] for x in cat.recipe('roboport')['ingredients']
                if x['name']=='advanced-circuit')==45
    print('Five 40-board orders supply 100 haulers. The first ten ports precede the recipe switch.')
