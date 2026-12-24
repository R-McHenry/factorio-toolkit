"""Dedicated iron for the thermal shop. Compile with PYTHONPATH=C:/fk."""
from collections import Counter
from math import dist
from pathlib import Path
import json
import re
import sys

from fk.api import Catalog, read_layout, read_reading
from spine_build import Parts

FEED, PRESS, SHOP = ('kw_steamfeed_' + s for s in ('iron', 'press', 'shop'))
BELT, UG = 'transport-belt', 'underground-belt'
ARM, LONG = 'inserter', 'long-handed-inserter'
POLE, MEDIUM = 'small-electric-pole', 'medium-electric-pole'
AM = 'assembling-machine-2'
FURNACE, BIN = 'stone-furnace', 'storage-chest'
CAPS = {'steam-engine': 10, 'boiler': 5, 'pipe': 100}
TAPS = (-59, -57, -55, -53)
PLATES = (-42, -38, -34)
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
TIES = [((-60,56),(-58,51)), ((-56,56),(-54,51)),
        ((-24,-16),(-29,-16)), ((-36,-24),(-40,-24)), ((-40,-24),(-45,-24))]


def output(p, x, y, d, item):
    condition = dict(comparator='<', constant=CAPS[item], first_signal=dict(name=item, type='item'))
    data = json.dumps(condition, separators=(',',':'))
    p.put(ARM, x, y, f"{d} connect_to_logistic_network=true logistic_condition='{data}'")


def build():
    # Four independent smelters take ore and coal from the north edge
    # of the original mixed lane. No work on the y60 plate outputs.
    p = Parts()
    for x in TAPS:
        p.put(ARM, x, 54, 'S')
        p.put(FURNACE, x+1, 53)
        p.put(ARM, x, 51, 'S')
    for x in (-58, -54):
        p.pole(x, 51)
    p.row(-59, -55, 50)
    p.row(-53, -53, 50, 'W')
    # One arm spans the crossing and the gap on the pickup side. The
    # northbound arms are powered from the relay, pit and board workshop.
    for a,b in ((41,50),(33,37),(10,29),(-25,6)):
        p.col(-54, a, b, 'N')
    for y in (39,31,8):
        p.put(LONG, -54, y, 'S')
    p.row(-54, -49, -26)
    p.put(LONG, -47, -26, 'W')
    p.row(-45, -34, -26)
    p.pole(-45,-24)
    p.save(FEED)

    p = Parts()
    p.put(AM, -34, -23, 'recipe=pipe')
    p.put(ARM, -34, -25, 'N')
    output(p, -35, -21, 'N', 'pipe')
    p.put(BIN, -35, -20)
    for x,y in ((-29,-16),(-36,-16),(-36,-19),(-36,-24)):
        p.pole(x,y)
    p.save(PRESS)

    p = Parts()
    for x,y,item in ((-42,-23,'iron-gear-wheel'),(-38,-23,'steam-engine'),
                     (-38,-17,'stone-furnace'),(-34,-17,'boiler')):
        p.put(AM, x, y, 'recipe='+item)
    for x in PLATES[:2]:
        p.put(ARM, x, -25, 'N')
    p.put(ARM, -40, -23, 'W')
    p.put(ARM, -36, -23, 'E')
    p.put(ARM, -36, -17, 'W')
    # The boiler can still work when the shared bin has reached its pipe limit.
    p.put(LONG, -34, -20, 'N')
    output(p, -35, -19, 'S', 'boiler')
    output(p, -37, -21, 'N', 'steam-engine')
    p.put(BELT, -37, -20, 'E')
    p.put(ARM, -36, -20, 'W')
    p.pole(-40, -24)
    p.save(SHOP)


def orders():
    def wire(n):
        (x,y), (a,b) = TIES[n]
        return f'wire @{x},{y} {POLE} @{a},{b} {POLE} copper'
    return f"""[
  # Tap the mixed lane before the big bus orders. No plates in transit by bot.
  at 96m30s
  steamIron: paste {FEED}.fkp @0,0 ghosts strict
  {wire(0)}
  {wire(1)}
]
[
  at 97m30s
  pipePress: paste {PRESS}.fkp @0,0 ghosts strict
  {wire(2)}
]
[
  # The existing underground pipe machine needs a small iron charge.
  at 105m
  carry iron-plate 24 in @-10,12
  carry pipe 50 in @-10,12
]
[
  when done pipePress
  at 106m
  steamShop: paste {SHOP}.fkp @0,0 ghosts strict
  {wire(3)}
  {wire(4)}
  carry stone 50 in @-38,-17
  at 110m
  carry stone 50 in @-38,-17
]"""


def check():
    cat = Catalog.load()
    old, cells, ports = {}, {}, set()
    poles = {}
    starter = read_reading('history90_layout.json').layout
    for e in starter.entities.values():
        for q in starter.cells(cat,e):
            old[q] = (e.name, starter.dir(e) or 0)
        if e.name == 'roboport':
            ports.add(starter.xy(e))
        if e.name in (POLE, MEDIUM):
            poles[starter.xy(e)] = 2 if e.name == POLE else 3
    plan = Path('kilnway.plan').read_text()
    for stem,x,y,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if stem=='kw_hotline':
            # Check the starter feed here. Every later tunnel endpoint
            # has its own deconstruction order before the replacement.
            from kw_hotline import orders as lift_orders,LIFTS,span
            assert lift_orders() in plan and (x,y)==('0','0')
            upgrades=read_layout(stem+'.fkp')
            ends={p for q in LIFTS for p in span(*q)[::4]}
            assert {upgrades.xy(e) for e in upgrades.entities.values()}==ends
            continue
        if 'on platform-' in suffix or stem in (FEED,PRESS,SHOP,'kw_generation_pipe',
                                               'kw_crate_steam','kw_generation_shop'):
            continue
        l = read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                old[i+int(x), j+int(y)] = (e.name,l.dir(e) or 0)
            if e.name in (POLE, MEDIUM):
                i,j=l.xy(e)
                poles[i+int(x),j+int(y)]=2 if e.name==POLE else 3
    counts, routes, outputs = Counter(), {}, {}
    graph, electric = {}, []
    for stem in (FEED, PRESS, SHOP):
        l = read_layout(stem+'.fkp')
        for e in l.entities.values():
            pos = l.xy(e)
            name = e.name
            attr = dict(e.attrs)
            counts[name] += 1
            for q in l.cells(cat,e):
                assert q not in old and q not in cells,(q,name,old.get(q),cells.get(q))
                cells[q] = (name,l.dir(e) or 0,attr,pos)
            radius = 25 if name == BIN or 'logistic_condition' in attr else 55
            assert any(-radius <= pos[0]-x < radius and -radius <= pos[1]-y < radius
                       for x,y in ports), ('reach',pos,radius)
            if name == POLE:
                poles[pos] = 2
                graph[pos] = set()
            if name in (AM,ARM,LONG):
                electric.append((pos,l.cells(cat,e)))
            if name in (BELT,UG):
                routes[pos] = name,l.dir(e) or 0,attr.get('ug')
            if 'logistic_condition' in attr:
                c = json.loads(attr['logistic_condition'])
                assert c['comparator'] == '<' and attr.get('connect_to_logistic_network')
                outputs[c['first_signal']['name']] = c['constant']
        for w in l.wires:
            if w.colour != 'copper':
                continue
            a,b = l.xy(l.entities[w.a]), l.xy(l.entities[w.b])
            assert dist(a,b) <= 7.5
            graph[a].add(b)
            graph[b].add(a)
    assert outputs == CAPS and counts[BIN] == 1
    for a,b in TIES:
        assert dist(a,b) <= 7.5 and a in poles and b in graph
        graph[b].add(a)
        graph.setdefault(a,set()).add(b)
    power = set(poles)-set(q for q in graph if q in cells)
    for _ in graph:
        power.update(q for q in graph if power & graph[q])
    assert set(graph) <= power
    for pos,area in electric:
        assert any(max(abs(a-x),abs(b-y)) <= poles[a,b] for x,y in area for a,b in power),pos

    def walk(src,dst):
        path = set()
        p = src
        while p != dst:
            assert p not in path and p in routes,(src,p)
            path.add(p)
            name,d,end = routes[p]
            dx,dy = STEP[d]
            if p in transfers:
                p = transfers[p]
            elif end == 'in':
                choices = [(p[0]+dx*i,p[1]+dy*i) for i in range(2,6)]
                p = next(q for q in choices if routes.get(q) == (UG,d,'out'))
            else:
                p = p[0]+dx,p[1]+dy
        return path|{dst}
    pairs = {}
    for q,(name,d,attr,pos) in cells.items():
        if name not in (ARM,LONG):
            continue
        dx,dy = STEP[d]
        k = 2 if name == LONG else 1
        def endpoint(s):
            p = q[0]+dx*k*s,q[1]+dy*k*s
            if p in old:
                assert old[p] == (BELT,4)
                return p
            return cells[p][-1]
        pairs[q] = endpoint(1),endpoint(-1)
    lifts = [(-54,39),(-54,31),(-54,8),(-47,-26)]
    assert all(cells[p][0]==LONG for p in lifts)
    transfers = dict(pairs[p] for p in lifts)
    assert transfers == {(-54,41):(-54,37), (-54,33):(-54,29), (-54,10):(-54,6), (-49,-26):(-45,-26)}
    assert not counts[UG]
    for x in TAPS:
        assert pairs[x,54] == ((x,55),(x+1,53))
        assert pairs[x,51] == ((x+1,53),(x,50))
        path = walk((x,50),(-34,-26))
        for a in PLATES:
            assert (a,-26) in path and pairs[a,-25] == ((a,-26),(a,-23))
    assert pairs[-40,-23] == ((-42,-23),(-38,-23))
    assert pairs[-36,-23] == ((-34,-23),(-38,-23))
    assert pairs[-36,-17] == ((-38,-17),(-34,-17))
    assert pairs[-34,-20] == ((-34,-23),(-34,-17))
    assert pairs[-35,-21] == ((-34,-23),(-35,-20))
    assert pairs[-35,-19] == ((-34,-17),(-35,-20))
    assert pairs[-37,-21] == ((-38,-23),(-37,-20))
    assert pairs[-36,-20] == ((-37,-20),(-35,-20))

    print(counts)
    print('Iron path, machine links, power, logistics and caps verified.')
    replaced = set()
    for name in ('kw_generation_pipe','kw_generation_shop','kw_crate_steam'):
        l = read_layout(name+'.fkp')
        replaced.update((*l.xy(e),e.name) for e in l.entities.values())
    for run in ('kw_watch132','kw_foundry155'):
        seen = 0
        observed = Counter()
        with Path('../.game/ember/plays/'+run+'.jsonl').open() as stream:
            for line in stream:
                if 'seen' not in line or 'read ' not in line:
                    continue
                r = json.loads(line)
                if r['row'] != 'view':
                    continue
                belt = {}
                for k,b in r['result']['seen'].items():
                    x,y,n = k.split('/')[-1].split('#')[0].split(',')
                    x,y = int(x),int(y)
                    if not (-68<=x<=-28 and -31<=y<=57):
                        continue
                    if x in TAPS and y==55 and n==BELT:
                        belt[x] = {i[1] for i in b['holds']}
                    if (x,y,n) in replaced:
                        continue  # replacement workshop
                    assert not set(cat.cells(n,(x,y),0)) & cells.keys(), (x,y,n)
                if len(belt) == len(TAPS):
                    seen += 1
                    observed.update(set.intersection(*belt.values()))
        assert seen and observed['coal'] and observed['iron-ore']
        print(run,seen,'wide surveys clear, all four taps stocked in',dict(observed))


if __name__ == '__main__':
    if '--build' in sys.argv:
        build()
    if '--plan' in sys.argv:
        print(orders())
    else:
        check()
