"""Drop a belted circuit pair directly over the drill shop.

Run python -B kw_pitboards.py from ember with PYTHONPATH=C:/fk.
This only checks the FK stamp, both plans and the existing field readings.
"""
from collections import Counter
import json
from math import dist
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading, upgrades_in_place
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_pitboards'
CUT = {(28,29), (29,29)}
RELAY = (26,31)
POWER = (30,27)


def integrated(text):
    orders = Path(NAME+'.plan').read_text()
    if orders in text:
        return text
    assert 'drillCircuits:' not in text
    assert text.count('primeCore: paste kw_techfeed_core.fkp') == 1
    mark = text.rindex('\n)\nend ')
    return text[:mark]+'\n'+orders+text[mark:]


def check(file, cat, stamp, base):
    orig = Path(file).read_text()
    text = integrated(orig)
    assert integrated(text) == text
    assert text.count('drillCircuits: paste kw_pitboards.fkp @0,0 ghosts strict') == 1
    assert 'at 90m18s\n  turn @27,29 transport-belt S\n  gearTail: decon 28,29,29,29\n  when built gearTail' in text
    p = parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells = {}
    def add(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x,y = layout.xy(e)
            if 19 <= x+dx <= 40 and 18 <= y+dy <= 38:
                for a,b in layout.cells(cat,e):
                    cells[a+dx,b+dy] = e.name,layout.dir(e) or 0,dict(e.attrs)
    add(base)
    assert all(cells[q][:2] == ('transport-belt',4) for q in CUT | {(27,29)})
    assert cells[RELAY][0] == 'medium-electric-pole'
    assert cells[27,30][:2] == ('inserter',0)
    assert cells[31,29][0] == 'storage-chest'
    assert cells[30,29][:2] == ('inserter',12)
    assert json.loads(cells[30,29][2]['filters'])[0]['name'] == 'electronic-circuit'
    for q in CUT:
        del cells[q]
    for stem,dx,dy,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem != NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'), int(dx), int(dy))
    _,blocked,_,chunks = terrain()
    power = cat.entity('medium-electric-pole')
    assert dist(RELAY, POWER) <= power['max_wire_distance']
    assert any(e.name=='roboport' and base.xy(e)==(33,41) for e in base.entities.values())
    for e in stamp.entities.values():
        footprint = set(stamp.cells(cat,e))
        assert not footprint & cells.keys(), (file,e,footprint & cells.keys())
        assert not footprint & blocked
        for x,y in footprint:
            assert (x//32,y//32) in chunks
            assert max(abs(x-33), abs(y-41)) < 55
            assert max(abs(x-POWER[0]),abs(y-POWER[1])) < power['supply_area_distance']
    add(stamp)
    assert cells[POWER][0] == 'medium-electric-pole'
    assert cells[28,32][2]['recipe'] == 'electric-mining-drill'
    assert cells[28,25][2]['recipe'] == 'electronic-circuit'
    assert cells[32,25][2]['recipe'] == 'copper-cable'
    assert all(cells[x,28][:2] == ('transport-belt',4) for x in (26,27,28,29,31,32))
    assert cells[30,28][:2] == ('inserter',12)
    assert json.loads(cells[30,28][2]['filters'])[0]['name'] == 'copper-plate'
    assert upgrades_in_place('inserter','fast-inserter',cat)
    assert all(cells[x,27][:2] == ('inserter',8) for x in (29,31,32))
    assert all(cells[30,y][:2] == ('inserter',4) for y in (24,25,26))
    assert cells[28,27][:2] == ('long-handed-inserter',0)
    assert all(cells[q][:2] == ('transport-belt',4) for q in CUT)
    assert all(cells[x,30][:2] == ('inserter',0) for x in (27,28))
    assert cells[30,29][:2] == ('inserter',12)
    assert cells[31,29][0] == 'storage-chest'
    print(file, 'native plan, two belt replacements, complete footprint, power and both outputs checked.')


def toolfeed(stamp):
    from fk.api import judge
    from kw_firstshift import signatures
    from kw_nets_test import compiled, interrupt

    d,t,l=compiled('toolfeed')
    assert signatures(l)==signatures(stamp)+signatures(read_layout('kw_techfeed_core.fkp'))
    interrupt(d,t,l,[(31,28),(30,28),(29,27),(28,27),(28,29),(29,29),
                     (28,30),(29,52),(36,50),(38,28)])
    # Two of three cable arms suffice. A single working arm falls short.
    arms={l.xy(e):k for k,e in l.entities.items()}
    for y in (24,25,26):
        keep=[arms[30,i] for i in (24,25,26) if i!=y]
        assert judge(d,l.with_entities(remove=[arms[30,y]]),t).verdict.complete
        assert not judge(d,l.with_entities(remove=keep),t).verdict.complete
    for plan in ('kilnway-open.plan','kilnway.plan'):
        assert 'at 90m\n  primeCore: paste kw_techfeed_core.fkp' in Path(plan).read_text()
    print('FK verified both orders, ten cuts, and the spare cable arm.')


def readings(name):
    file = Path('../.game/ember/plays') / ('kw_'+name+'.jsonl')
    if not file.exists():
        return
    last = None
    for line in file.open('rb'):
        if b'"/28,32,' not in line and b'/28,32,' not in line:
            continue
        r = json.loads(line)
        if r['row']!='view' or not r['words'].startswith('read '):
            continue
        stock = {tuple(map(int,k.split('/')[-1].split(',')[:2])):
                 {item:n for _,item,n in v['holds']} for k,v in r['result']['seen'].items()}
        if all(p in stock for p in ((28,32),(27,29),(29,28),(31,28))):
            last = r['tick']/3600, [stock[p] for p in ((28,32),(27,29),(29,28),(31,28))]
    if last:
        print(name, round(last[0],1), 'drill, gears, mixed plates, copper', *last[1])


if __name__ == '__main__':
    cat = Catalog.load()
    stamp = compile_site(cat,False,NAME)
    toolfeed(stamp)
    base = read_reading('history90_layout.json').layout
    print('New stamp',dict(Counter(e.name for e in stamp.entities.values())))
    for file in ('kilnway-open.plan','kilnway.plan'):
        check(file,cat,stamp,base)
    for run in ('hotwest112','district136'):
        readings(run)
    def capacity(recipe):
        return 60*cat.craft_rate(recipe,'assembling-machine-2')[recipe]
    def demand(recipe,item):
        return next(i['amount'] for i in cat.recipe(recipe)['ingredients'] if i['name']==item)
    rate = min(capacity('electronic-circuit'),
               capacity('copper-cable')/demand('electronic-circuit','copper-cable'))
    print('Machine ceiling',rate,'boards/min, before transfer and plate supply limits.')
    print('For the first 28 drills',28*demand('electric-mining-drill','electronic-circuit'),'boards.')
