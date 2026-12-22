"""Keep the east power line independent of the chemical science assemblers.

Run --build for the two native FK stamps. With --field check the line
against the original live break at 210 minutes in kw_swarmworks240.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from math import dist
from pathlib import Path
import sys

from fk.api import Catalog, read_layout, write_layout
from fk.layout.text import dumps

WEST = (212, 67)
EAST = (232, 71)


def partition(build=False, field=False):
    cat = Catalog.load()
    source = read_layout('sb_science.fkp')
    poles = {k:e for k,e in source.entities.items() if e.name=='small-electric-pole'}
    assert all(w.a in poles and w.b in poles and w.colour=='copper' for w in source.wires)
    pieces = {
        'kw_bay_power': replace(source, entities=poles),
        'kw_bay_science': replace(source, entities={k:e for k,e in source.entities.items() if k not in poles}, wires=())
    }
    saved = {}
    for name,layout in pieces.items():
        layout = replace(layout, name=name)
        if build:
            write_layout(layout, name+'.fkp', catalog=cat)
        actual = read_layout(name+'.fkp')
        assert Counter(dumps(actual,cat).splitlines()) == Counter(dumps(layout,cat).splitlines())
        saved[name] = actual
    power, other = saved.values()
    assert set(power.entities).isdisjoint(other.entities)
    def parts(l):
        return Counter(r for r in dumps(l,cat).splitlines() if r.startswith(('e ','w ')))
    assert parts(power)+parts(other)==parts(source)

    links = defaultdict(set)
    def join(p,q):
        assert dist(p,q)<=7.5
        links[p].add(q)
        links[q].add(p)
    at = {k:power.xy(e) for k,e in power.entities.items()}
    for w in power.wires:
        join(at[w.a],at[w.b])
    for p,q in ((WEST,(216,69)), ((228,71),EAST)):
        join(p,q)
        if not build:
            plan = Path('kilnway-open.plan').read_text()
            wire = 'wire '+' '.join(f'@{x},{y} small-electric-pole' for x,y in (p,q))+' copper'
            assert plan.count(wire)==1
            group = plan.split(wire)[0].rsplit('[',1)[1]
            assert 'bayPower' in group and 'blueBay' not in group,group
    live = {WEST}
    while (more:=live.union(*(links[p] for p in live)))!=live:
        live=more
    assert set(at.values())|{EAST} <= live
    print(len(poles),'poles connect',WEST,'to',EAST,'before',len(other.entities),'science placements.')

    if field:
        from kw_census import final_view
        v = final_view('kw_swarmworks240',210)['result']
        states = {(e['x'],e['y']):v['seen'][k] for k,e in v['layout']['entities'].items()}
        assert states[WEST]['grid'] != states[EAST]['grid']
        assert all(states[q]['doing']=='no_power' for q in ((251,42),(251,89)))
        ports = [(e['x'],e['y']) for k,e in v['layout']['entities'].items()
                 if e['name']=='roboport' and v['seen'][k]['doing']=='working']
        d = max(min(max(abs(x-a),abs(y-b)) for a,b in ports) for x,y in at.values())
        assert d<=55,d
        print('Field grids',states[WEST]['grid'],states[EAST]['grid'],'separate. Farthest new pole',d,'tiles from working port.')


if __name__=='__main__':
    partition('--build' in sys.argv, '--field' in sys.argv)
