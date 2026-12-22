"""Offline check of the two mining branches, their furnaces, and the arm workshop.

Run from ember with PYTHONPATH=C:/fk. --build regenerates the four FK stamps.
"""
from kw_shopreach import REACH, EAST
from collections import defaultdict
from math import dist
from pathlib import Path
import re
import argparse

from fk.api import Catalog, read_layout, read_reading, place_into
from fk.geom.transform import Node
from fk.layout.record import Layout, InstRec
from fk.judge import carriers, lanes
from kw_masonry import terrain
from kw_westbelts import compile_site

SITES = {'feed':'iron', 'cuMill':'mill', 'coal':'coal', 'northpit':'copper'}
SUPPLY = '''entry spur east1 east2 east3 oreReach eastOre oreline balanced bridge coal lead
reach feed mill shopGrid steelrow cuMill n1 n2 n3 northpit armWing armSpan south busPort eastpit starterReach'''.split()
POLES = {(42,44), (56,-6), (25,-29)}
PITS = {'copper-ore':'northpit', 'iron-ore':'eastOre'}


def check_campaign(early, commands, required):
    """Check the expedition, both ore junctions and the north mine together."""
    plan=Path('kilnway-open.plan').read_text()
    blocks=re.findall(r'^\[\n([\s\S]*?)^\]',plan,re.M)
    district=[block for block in blocks if any(f'{t}: paste ' in block for t in
                                             ('plantWorks','plantEastIron','oreline','plantCopper'))]
    assert district
    prep='\n'.join(district)
    # Include independently scheduled starter equipment and its external ties.
    prep+='\n'+'\n'.join(line for line in plan.splitlines()
                          if line.strip().split(':')[0] in ('armWing','armSpan','starterReach','eastpit'))
    site=set()
    links=defaultdict(set)
    def add(a,b):
        assert dist(a,b)<=7.5
        links[a].add(b)
        links[b].add(a)
    def signature(l,e,x=0,y=0):
        a,b=l.xy(e)
        return (a+x,b+y),e.name,l.dir(e) or 0
    for stem,i,j in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',prep):
        l=read_layout(stem+'.fkp')
        at={k:signature(l,e,int(i),int(j)) for k,e in l.entities.items()}
        site.update(at.values())
        for w in l.wires:
            if w.colour=='copper':add(at[w.a][0],at[w.b][0])
    expected={signature(early,e) for e in early.entities.values()}
    assert expected<=site, ('missing in early deliveries', sorted(expected-site)[:5])
    for line in plan.splitlines():
        if not line.strip().startswith('wire ') or not line.endswith(' copper'):continue
        a,b=[(int(x),int(y)) for x,y in re.findall(r'@(-?\d+),(-?\d+)',line)]
        if a in required|POLES and b in required|POLES:add(a,b)
    live=POLES.copy()
    while (more:=live.union(*(links[p] for p in live)))!=live:
        live=more
    assert required<=live, ('open campaign power',required-live)
    assert all(plan.count(command)==1 for command in commands)
    print('Early district orders contain all mine and workshop parts with power, before the full bus.')


def check(build=False):
    cat=Catalog.load()
    ref=Path('kilnway.plan').read_text()
    sites={k:compile_site(cat,build,'kw_headwater_'+v) for k,v in SITES.items()}
    placements=re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',ref,re.M)
    placed={k:(s,int(x),int(y)) for k,s,x,y in placements}
    early=Layout('headwater',Node('headwater'),insts={t:InstRec(t,'module',*placed[t][1:],0) for t in SUPPLY})
    for tag in SUPPLY:
        name,x,y=placed[tag]
        l=sites[tag] if tag in sites else read_layout(name+'.fkp')
        early=place_into(early,l,x,y,prefix=tag)

    # Test physical tiles against every other surface placement. Both long
    # ore lines retain all previous crossings, including the west stone line.
    _,blocked,_,chunks=terrain()
    extra,position,centres={},{},{}
    for k,e in early.entities.items():
        tag=k.split('/')[0]
        q=early.xy(e)
        centres[q]=k
        for p in early.cells(cat,e):
            assert p not in position, (k,p,position.get(p))
            position[p]=k
            if tag in sites:
                extra[p]=k
                assert p not in blocked and (p[0]//32,p[1]//32) in chunks, ('terrain',p)
    assert (30,-166) not in position
    base=read_reading('history90_layout.json').layout
    sources={base.xy(e):e.name for e in base.entities.values()}
    assert all(sources[q].endswith('electric-pole') for q in POLES)
    assert sources[50,26]=='transport-belt' and sources[-14,-23]=='roboport'
    for tag,stem,x,y in [('base',None,0,0),*placements]:
        if tag in SUPPLY:continue
        l=base if not stem else read_layout(stem+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                q=i+int(x),j+int(y)
                assert q not in extra, (q,tag,e.name,extra.get(q))
    print('Four native FK stamps clear history90 and',len(placements),'plan placements.')

    poles={early.xy(e) for e in early.entities.values() if e.name.endswith('electric-pole')}
    graph=defaultdict(set)
    def join(a,b):
        assert dist(a,b)<=7.5,(a,b)
        graph[a].add(b)
        graph[b].add(a)
    for w in early.wires:
        if w.colour=='copper':
            join(early.xy(early.entities[w.a]),early.xy(early.entities[w.b]))
    for line in ref.splitlines():
        if not line.strip().startswith('wire ') or not line.endswith(' copper'):continue
        a,b=[(int(x),int(y)) for x,y in re.findall(r'@(-?\d+),(-?\d+)',line)]
        if a in poles|POLES and b in poles|POLES:
            join(a,b)
    live=POLES.copy()
    while (more:=live.union(*(graph[p] for p in live)))!=live:
        live=more
    relays=set()
    for e in early.entities.values():
        n=e.name
        if n=='roboport':relays.add(early.xy(e))
        if e.key.startswith(('eastpit/','starterReach/')) and n!='roboport':continue
        if 'inserter' in n or n in ('electric-mining-drill','roboport') or n.startswith('assembling-machine'):
            assert any(max(abs(i-a),abs(j-b))<=2 for i,j in early.cells(cat,e)
                       for a,b in live), ('power',early.xy(e),n)
    for chain in [[(-14,-23),(22,-72),(22,-121),(22,-170)],
                  [(33,41),REACH,(127,88),EAST,(198,3),(248,-23)]]:
        for (i,j),(a,b) in zip(chain,chain[1:]):
            assert (a,b) in relays and max(abs(i-a),abs(j-b))<=50,('relay',a,b)
    print('Power and relay chains reach both pits, both mills and the arm shop.')

    routes=lanes.build(carriers.graph(early,cat),cat)
    def reach(key):
        return lanes.reach(routes,[(key,'')])
    furnaces={k for k,e in early.entities.items() if e.name=='stone-furnace' and k.startswith(('mill/','cuMill/'))}
    assert len(furnaces)==26
    coal=reach(centres[51,26])
    assert all((k,'') in coal for k in furnaces)
    assert early.dir(early.entities[centres[51,26]])==12
    for item,tag in PITS.items():
        source='gantryore.txt' if item=='iron-ore' else 'ember2survey.txt'
        line=next(s for s in Path(source).read_text().splitlines() if s.startswith('resource '+item+' '))
        resource={(int(x),int(y)):int(v) for x,y,v in re.findall(r'(-?\d+),(-?\d+)=(\d+)',line)}
        if item=='iron-ore':
            bank,goal,drill_count,x0='mill/',[(95,65),(102,70)],8,90
        else:
            bank,goal,drill_count,x0='cuMill/',[(102,66)],12,105
        targets={k for k in furnaces if k.startswith(bank)}
        drills=[k for k,e in early.entities.items() if k.startswith(tag+'/') and e.name=='electric-mining-drill']
        assert len(drills)==drill_count
        cover=set()
        for k in drills:
            i,j=early.xy(early.entities[k])
            mined={(x,y) for x in range(i-2,i+3) for y in range(j-2,j+3)} & resource.keys()
            assert mined and any(max(abs(i-a),abs(j-b))<=53 for a,b in relays), ('drill',i,j)
            cover.update(mined)
            flow=reach(k)
            assert {f for f in furnaces if (f,'') in flow}==targets, (k,len(flow))
            for x,side,fuel in [(x0-5,'L','R'),(x0+5,'R','L')]:
                belt=centres[x,34]
                assert (belt,side) in flow and (belt,fuel) in coal
                assert (belt,fuel) not in flow and (belt,side) not in coal
        for furnace in targets:
            plates=reach(furnace)
            assert all((centres[q],'') in plates for q in goal), (furnace,goal)
        print(item,len(drills),'drills on',sum(resource[q] for q in cover),'ore reach',
              len(targets),'furnaces and all arm shop inputs.')
    upgrades=Path('kw_headwater.plan').read_text()
    commands=[s.strip() for s in upgrades.splitlines() if s.strip().startswith('upgrade ')]
    assert len(commands)==13
    integrated=all(placed[t][0]=='kw_headwater_'+s for t,s in SITES.items())
    if integrated:
        assert all(command in ref for command in commands)
        check_campaign(early, commands, poles & live)
    for command in commands:
        _,q,src,_=command.split()
        pos=tuple(map(int,q[1:].split(',')))
        assert early.entities[centres[pos]].name==src
        assert ref.count('upgrade '+q+' ')<=1, q


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true')
    check(parser.parse_args().build)
