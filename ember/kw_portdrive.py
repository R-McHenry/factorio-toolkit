"""Route steel to the western port press during construction.

Apply integrated(text) to kw_westport.plan, kilnway.plan and kilnway-open.plan.
Run from ember with PYTHONPATH=C:/fk for read-only geometry, schedule and sizing checks.
"""
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import json
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from fk.planner import plan as parser
from fk.planner.conditions import Look, holds, parse_cond
from kw_masonry import terrain

STEM='kw_portdrive'
CAT=Catalog.load()
OLD="""# The seven western furnaces serve local roboports. The other five keep supplying the steel bin.
[
  when done relaySteel and done westLink and done machineFeed and (made roboport >= 3 or time >= 115m)
  westPort: paste kw_westport.fkp @0,0 ghosts strict
  wire @-60,59 small-electric-pole @-63,59 small-electric-pole copper
  wire @-85,70 small-electric-pole @-87,73 small-electric-pole copper
]
on westPortBoards repeat 75s when built westPort and have advanced-circuit >= 50 and have roboport < 8 do carry advanced-circuit 45 in @-56,66
"""
ORDERS="""# Keep the starter steel row hot while the coal lanes and their arms are going up.
on portFuel repeat 1200s when time >= 90m30s and have coal >= 90 and have roboport < 8 do [
  carry coal 30 in @-22,59 --inventory fuel
  carry coal 30 in @-20,59 --inventory fuel
  carry coal 30 in @-18,59 --inventory fuel
]
[
  when done steel
  at 95m
  carry coal 24 in @-24,59 --inventory fuel
]
# Give the western press its own gear maker and seven furnace outlets.
[
  when done relaySteel and done westLink and done machineFeed and (made roboport >= 2 or time >= 104m)
  westPort: paste kw_westport.fkp @0,0 ghosts strict
  wire @-60,59 small-electric-pole @-63,59 small-electric-pole copper
  wire @-85,70 small-electric-pole @-87,73 small-electric-pole copper
]
# Prime the local steel furnaces as soon as the western pit can supply iron.
[
  when done relaySteel and have coal >= 144
  at 106m
  carry coal 12 in @-103,69 --inventory fuel
  carry coal 12 in @-101,69 --inventory fuel
  carry coal 12 in @-98,69 --inventory fuel
  carry coal 12 in @-96,69 --inventory fuel
  carry coal 12 in @-93,69 --inventory fuel
  carry coal 12 in @-91,69 --inventory fuel
  carry coal 12 in @-88,69 --inventory fuel
  carry coal 12 in @-86,69 --inventory fuel
  carry coal 12 in @-83,69 --inventory fuel
  carry coal 12 in @-81,69 --inventory fuel
  carry coal 12 in @-78,69 --inventory fuel
  carry coal 12 in @-76,69 --inventory fuel
]
# The press can start without its output chest. Robots collect directly while the bin is missing.
# Reserve a single set of reds until the first gear delivery becomes a port.
[
  when done westPort and (finished @-60,66 >= 12 or time >= 119m) and have advanced-circuit >= 45
  carry advanced-circuit 45 in @-56,66 --slot 2
]
on westPortBoards repeat 90s when done westPort and finished @-56,66 >= 1 and have advanced-circuit >= 45 and have roboport < 8 do carry advanced-circuit 45 in @-56,66 --slot 2
on westDispatch repeat 45s when finished @-56,66 >= 1 and ghosts roboport >= 1 and have roboport < 2 do carry roboport 2 out @-56,66
on pressDispatch repeat 45s when finished @-16,53 >= 1 and ghosts roboport >= 1 and have roboport < 2 do carry roboport 2 out @-16,53
# Give the first two new fast arms to the other shops. The third inlet feeds all twelve furnaces.
[
  when done westPort and made fast-inserter >= 3
  westDraw: paste kw_portdrive.fkp @0,0 ghosts strict
  # Once the steel bin has coverage, return the five nearest furnaces to the mall.
  when built westBooster and done westDraw
  releaseWestSteel: decon -75,72,-75,72
]
[
  when finished @-60,66 >= 1 and made fast-inserter >= 6 and have fast-inserter >= 4
  upgrade @-63,60 inserter fast-inserter
  upgrade @-62,66 inserter fast-inserter
]
# Recover output left in the furnaces while the steel bin or return is blocked.
# All twelve are in construction range of the first pit relay.
on westRecovery repeat 150s when done relaySteel and finished @-81,69 >= 8 and have steel-plate < 90 do [
  carry steel-plate 32 out @-81,69
  carry steel-plate 32 out @-83,69
  carry steel-plate 32 out @-86,69
  carry steel-plate 32 out @-88,69
  carry steel-plate 32 out @-91,69
  carry steel-plate 32 out @-93,69
  carry steel-plate 32 out @-96,69
  carry steel-plate 32 out @-98,69
  carry steel-plate 32 out @-101,69
  carry steel-plate 32 out @-103,69
  carry steel-plate 32 out @-78,69
  carry steel-plate 32 out @-76,69
]
"""


def expected(text):
    orders=ORDERS
    if 'plantWorks: paste ' in text:
        # Both power ties are ready with the mill. The machine shop
        # and the next port can be under construction at the same time.
        orders=orders.replace('when done relaySteel and done westLink and done machineFeed and (made roboport >= 2 or time >= 104m)',
                              'when done relaySteel and done westLink')
    if 'labPush: paste ' in text:
        from kw_labpush import BOOST,NEW
        assert text.count(BOOST)==1 and NEW in text
        return orders.replace(BOOST,'')
    return orders


def integrated(text):
    if expected(text) in text:
        return text
    assert text.count(OLD)==1
    return text.replace(OLD,ORDERS)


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
def read(stem):
    if stem=='90':
        return read_reading('history90_layout.json').layout
    return read_layout(stem+'.fkp')


CENTRES=(-103,-101,-98,-96,-93,-91,-88,-86,-83,-81,-78,-76)


def controls():
    line=next(s for s in ORDERS.splitlines() if s.startswith('on westPortBoards '))
    test=parse_cond(line.split(' when ')[1].split(' do ')[0].replace('(', '( ').replace(')', ' )').split())[0]
    def ready(made=1,red=45,ports=0,minute=108):
        return holds(test,Look(tick=minute*3600,done=frozenset({'westPort'}),
                               finished={(-56,66):made},stock={'advanced-circuit':red,'roboport':ports}))[0]
    assert ready() and not ready(0) and not ready(0,minute=145)
    assert not ready(red=44) and not ready(ports=8)
    assert 'when done westPort and made fast-inserter >= 3' in ORDERS
    assert 'when built westBooster and done westDraw' in ORDERS
    assert 'carry advanced-circuit 45 in @-56,66 --slot 2' in ORDERS
    assert all(f'carry coal 12 in @{x},69 --inventory fuel' in ORDERS for x in CENTRES)
    assert all(ORDERS.count(f'carry steel-plate 32 out @{x},69')==1 for x in CENTRES)


def layout_check(text,pads):
    plan=integrated(text)
    assert integrated(plan)==plan and plan.count(expected(plan))==1
    parsed=parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    items={}
    pastes=re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M)
    for stem,a,b,tail in [('90',0,0,'')]+pastes:
        if 'on platform' in tail:continue
        l=read(stem)
        a,b=int(a),int(b)
        for e in l.entities.values():
            x,y=l.xy(e)
            q=x+a,y+b
            if not -112<=q[0]<=-15 or not 36<=q[1]<=84:continue
            if stem!=STEM and abs(q[0]+75)<=5 and 56<=q[1]<=82:
                assert not {(u+a,v+b) for u,v in l.cells(CAT,e)}&pads,(stem,q)
            items[q]=(e.name,l.dir(e) or 0,dict(e.attrs))
    def at(q,name,d=None):
        n,heading,a=items[q]
        assert n==name and (d is None or d==heading),(q,n,heading)
        return a
    for x in (-22,-20,-18,-24):
        at((x,59),'stone-furnace')
    at((-56,41),'roboport')
    for pos,pole in [((-76,61),(-78,61)),((-75,72),(-75,70))]:
        at(pole,'small-electric-pole')
        assert max(abs(x-y) for x,y in zip(pos,pole))<=2
    at((-76,60),'transport-belt',4)
    arm=at((-76,61),'fast-inserter',0)
    cap=json.loads(arm['logistic_condition'])
    assert arm['connect_to_logistic_network']=='true'
    assert (cap['first_signal']['name'],cap['constant'])==('steel-plate',180)
    assert max(abs(x-y) for x,y in zip((-76,61),(-56,41)))<CAT.entity('roboport')['logistic_radius']
    for x in (-75,-74):at((x,61),'inserter',0)
    for q,d in [((-76,62),4),((-74,62),12),((-75,62),8),((-75,63),8),((-75,64),4),
                ((-74,64),4),((-73,64),8),((-73,65),8),((-73,66),8),((-73,67),12),((-74,67),0)]:
        at(q,'transport-belt',d)
    for x in range(-103,-73):at((x,66),'transport-belt',12)
    for x in CENTRES:
        at((x,67),'inserter',0)
        at((x,69),'stone-furnace')
        at((x,70),'inserter',0)
    for x in range(-103,-74):at((x,71),'transport-belt',4)
    for x in (-88,-75):
        at((x,72),'inserter',0)
        for y in range(73,77):at((x,y),'transport-belt',8)
    at((-74,71),'inserter',12)
    at((-73,71),'storage-chest')
    for x in range(-88,-56):at((x,77),'transport-belt',4)
    for y in range(69,78):at((-56,y),'transport-belt',0)
    at((-56,68),'inserter',8)
    assert at((-56,66),'assembling-machine-1')['recipe']=='roboport'
    assert at((-60,66),'assembling-machine-1')['recipe']=='iron-gear-wheel'
    at((-63,60),'inserter',12)
    at((-62,66),'inserter',12)
    at((-58,66),'inserter',12)
    for a,b,c,d in re.findall(r'^  (?:\w+: )?decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)$',plan,re.M):
        removed={p for p in pads if int(a)<=p[0]<=int(c) and int(b)<=p[1]<=int(d)}
        assert not removed or removed=={(-75,72)}


def sizing():
    from math import ceil
    recipe=CAT.recipe('steel-plate')
    steel=60*CAT.entity('stone-furnace')['crafting_speed']/recipe['energy']
    iron_per=next(i['amount'] for i in recipe['ingredients'] if i['name']=='iron-plate')
    def pickup(name):
        return 3600/(2*ceil(.5/CAT.entity(name)['rotation_speed']))
    inlet=2*pickup('inserter')+pickup('fast-inserter')
    cost=CAT.recipe('roboport')['ingredients']
    assert [(i['name'],i['amount']) for i in cost]==[('steel-plate',45),('iron-gear-wheel',45),('advanced-circuit',45)]
    assert steel*12*iron_per<=inlet
    print(f'12 stone furnaces use {steel*12*iron_per:g} iron/min for {steel*12:g} steel/min.')
    print(f'Ideal full swings before stack bonuses give the three pickups {inlet:.1f} iron/min.')
    print(f'Up to {12*steel/45:.2f} ports/min with the temporary pickup, {7*steel/45:.2f} after release.')
    print('Both ceilings assume full incoming iron and fuel, local gear feed and red circuits.')


def check():
    assert integrated(Path('kw_westport.plan').read_text())==ORDERS
    controls()
    assert dumps(compiled(),CAT)==Path(STEM+'.fkp').read_text()
    l=read(STEM)
    pads={l.xy(e) for e in l.entities.values()}
    assert len(pads)==7
    _,blocked,_,surveyed=terrain()
    assert not pads&blocked and {(x//32,y//32) for x,y in pads}<=surveyed
    for filename in ('kilnway.plan','kilnway-open.plan'):
        layout_check(Path(filename).read_text(),pads)
    print('Both plans, recovery conditions, stock fuels and steel routes checked.')
    sizing()


if __name__=='__main__':
    check()
