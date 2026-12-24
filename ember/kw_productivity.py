"""Rebuild or verify the six-module extension against the actual purple line.

Run from C:/fk/ember with PYTHONPATH=C:/fk. No play is started. The FK
rate model bounds the six new AM2s under supplied feeds. A separate static
path check uses the combined plan for the original three and all 12 sinks.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re

from fk.api import Catalog, asks, elaborate, force, judge, rate_plan, read_layout, standing_layout
from fk.planner import plan as parser

DIRECTION = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def flood(graph, starts):
    seen = set(starts)
    stack = list(seen)
    while stack:
        for nxt in graph[stack.pop()] - seen:
            seen.add(nxt)
            stack.append(nxt)
    return seen


def branch(build=False):
    """Verify the shared module belt in place and order only new hardware."""
    from kw_firstshift import signatures
    from kw_nets_test import compiled,check as netcheck
    from fk.api import write_layout
    d,t,l=compiled('productivity')
    netcheck(d,t,l)
    issued='kw_productivity.fkp'
    common=read_layout('kw_violet12_feed.fkp')
    ids=[k for k in l.entities if k.startswith('extension/row/shared/')]
    assert len(ids)==13
    new=l.with_entities(remove=ids)
    shared=signatures(l)-signatures(new)
    assert shared<=signatures(common)
    assert {l.xy(l.entities[k]) for k in ids}=={(256,y) for y in range(79,92)}
    if build:
        # Never order the shared belt twice.
        write_layout(new,issued,catalog=Catalog.load())
    assert signatures(new)==signatures(read_layout(issued))
    print(len(new.entities),'ordered and',len(ids),'shared sites in',len(d.nets),'nets')
    return d,t,l


def check(record):
    branch()
    cat = Catalog.load()
    plan = Path('kilnway.plan').read_text()
    if 'paste kw_productivity.fkp' not in plan:
        pos = plan.rindex('\n)\nend ')
        plan = plan[:pos]+'\n'+Path('kw_productivity.plan').read_text()+plan[pos:]
    parsed = parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    cells, added, loads, power = {}, set(), {}, defaultdict(set)

    def connect(a,b):
        assert math.dist(a,b) <= 7.5, (a,b)
        power[a].add(b)
        power[b].add(a)

    order = re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)
    for name,a,b in sorted(order,key=lambda row:row[0]=='kw_productivity'):
        if name in ('kw_orbit','kw_drive'):
            continue
        l = read_layout(name+'.fkp')
        new = name=='kw_productivity'
        if new:
            assert (int(a),int(b))==(0,0)
            for wire in l.wires:
                connect(l.xy(l.entities[wire.a]),l.xy(l.entities[wire.b]))
        for e in l.entities.values():
            x,y = l.xy(e)
            pos = x+int(a),y+int(b)
            if not (242<=pos[0]<=267 and 65<=pos[1]<=190 or new):
                continue
            footprint = {(i+int(a),j+int(b)) for i,j in l.cells(cat,e)}
            if new:
                assert not footprint.intersection(cells), (pos,footprint.intersection(cells))
                added.update(footprint)
                if 'inserter' in e.name or e.name=='assembling-machine-2':
                    loads[pos] = footprint
            for point in footprint:
                cells[point] = (pos,e.name,l.dir(e) or 0,dict(e.attrs))

    anchors = {(251,86),(255,76)}
    for a,b,c,d in re.findall(r'wire @(\d+),(\d+) small-electric-pole @(\d+),(\d+) small-electric-pole copper',plan):
        p,q = (int(a),int(b)),(int(c),int(d))
        if q in added or p in added:
            assert cells[p][1]==cells[q][1]=='small-electric-pole'
            connect(p,q)
    live = flood(power,anchors)
    assert all(q in live for q in added if cells[q][1]=='small-electric-pole')
    for pos,foot in loads.items():
        assert any(max(abs(i-x),abs(j-y))<=2 for i,j in live for x,y in foot),pos
    assert cells[251,89][1]=='roboport'
    assert all(max(abs(x-251),abs(y-89))<55 for x,y in added)
    print('Plan, collisions, construction coverage and power checked.')

    flow = defaultdict(set)
    machines = defaultdict(set)
    for point,(pos,name,d,attrs) in cells.items():
        if pos != point:
            continue
        x,y = pos
        dx,dy = DIRECTION[d]
        if name=='assembling-machine-2':
            machines[attrs.get('recipe')].add(pos)
        if 'inserter' in name:
            reach = 2 if name=='long-handed-inserter' else 1
            a,b = (x+dx*reach,y+dy*reach),(x-dx*reach,y-dy*reach)
            if a in cells and b in cells:
                flow[cells[a][0]].add(cells[b][0])
        if name not in ('transport-belt','underground-belt'):
            continue
        dst = (x+dx,y+dy)
        if attrs.get('ug')=='in':
            for jump in range(2,6):
                dst = x+jump*dx,y+jump*dy
                if dst in cells and cells[dst][1:3]==('underground-belt',d) and cells[dst][3].get('ug')=='out':
                    break
            else:
                continue
        if dst in cells and 'belt' in cells[dst][1]:
            flow[pos].add(dst)

    # Keep the original red continuation to the furnace makers. The opposite
    # side loads put green and red on separate lanes of the return belt.
    assert cells[253,92][2]==8 and cells[253,94][2]==0 and cells[253,93][2]==4
    assert cells[248,94][2]==cells[249,94][2]==4
    assert json.loads(cells[256,76][3]['filters'])[0]['name']=='productivity-module'
    presses = machines['productivity-module']
    assert len(presses)==9
    for src in ((249,68),(250,68)):
        assert presses<=flood(flow,[src]),(src,presses-flood(flow,[src]))
    assert (250,104) in flood(flow,[(250,68)])
    for machine in presses:
        assert (255,104) in flood(flow,[machine]),machine
    sinks = machines['production-science-pack']
    assert len(sinks)==12 and sinks<=flood(flow,[(255,104)])
    print('Both feeds reach nine module presses. All reach (255,104) and all twelve science benches.')

    if record:
        obs = None
        with Path('../.game/ember/plays',record+'.jsonl').open() as f:
            for row in f:
                if 'kw_range.lua' in row and 'hostiles' in row:
                    obs = json.loads(json.loads(row)['changed']['lines'][0])
        assert obs and not added.intersection(map(tuple,obs['wet']))
        for x,y in added:
            assert not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in obs['cliffs'])
        print('Survey clear of water and cliffs.')

    d = elaborate('kw_productivity.fk',module='Productivity6')
    t = asks(d)
    l = standing_layout(d)
    assert judge(d,l,t).verdict.complete
    rates = rate_plan(d,t,layout=l)
    assert not rates.short
    name,count,products = rates.recipes[0]
    assert count==6 and name=='productivity-module'
    rpm = 60*dict(products)[name]
    assert math.isclose(rpm,18)
    print('Supplied AM2s, modules/min',rpm,'additional',rpm*len(presses)/count,'total')


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',action='store_true')
    ap.add_argument('--record')
    args = ap.parse_args()
    force(research='none')
    if args.build:branch(True)
    check(args.record)
