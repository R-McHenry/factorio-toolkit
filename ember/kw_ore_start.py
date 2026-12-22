"""Send the uranium pump's intake and power with the red circuit works.

The circuit lines keep their assembly orders. The FK schedules can deploy
the entire mine without making a processing unit or completing the mall.
"""
from collections import Counter,defaultdict
from dataclasses import replace
from math import dist
from pathlib import Path
import re
import sys

from fk.api import Catalog,read_layout,write_layout,place_into
from fk.layout.record import Layout,InstRec
from fk.geom.transform import Node
from fk.layout.text import dumps

EARLY='kw_ore_service'
SPLIT=[('north','kw_chip12_blue','kw_blue_assembly'),('south','kw_processors','kw_chip_assembly')]


def partition(save=False):
    cat=Catalog.load()
    early=Layout(EARLY,Node(EARLY),insts={k:InstRec(k,'module',0,0,0) for k,_,_ in SPLIT})
    def parts(l):
        return Counter((l.xy(e),l.dir(e) or 0,e.name,tuple(sorted(e.attrs))) for e in l.entities.values())
    def wires(l):
        return Counter((w.colour,tuple(sorted((l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))))) for w in l.wires)
    expected,connections=Counter(),Counter()
    pieces={}
    for tag,stem,name in SPLIT:
        original=read_layout(stem+'.fkp')
        expected.update(parts(original))
        connections.update(wires(original))
        ids={k for k,e in original.entities.items() if e.name=='small-electric-pole' or original.xy(e)==(273,69)}
        assert all(w.a in ids and w.b in ids and w.colour=='copper' for w in original.wires)
        selected=replace(original,entities={k:original.entities[k] for k in original.entities if k in ids})
        early=place_into(early,selected,0,0,prefix=tag)
        pieces[name]=replace(original.with_entities(remove=ids),name=name,wires=())
    pieces[EARLY]=early
    result=Counter()
    ties=Counter()
    for name,l in pieces.items():
        if save:write_layout(l,name+'.fkp',catalog=cat)
        file=read_layout(name+'.fkp')
        assert parts(l)==parts(file),name
        result.update(parts(file))
        ties.update(wires(file))
    assert result==expected and not connections-ties
    hardware={early.xy(e):e.name for e in early.entities.values()}
    assert hardware[273,69]=='pipe' and set(hardware.values())=={'pipe','small-electric-pole'}
    assert (272,59) in hardware and (272,70) in hardware
    print('Pump and northern relays',len(hardware),'positions ahead of',sum(expected.values())-len(hardware),'processor sites.')
    print('Preserved',sum(connections.values()),'internal links. Extra automatic copper links',list((ties-connections).elements())[:4])


def verify():
    text=Path('kilnway-open.plan').read_text()
    from kw_ordnance import check_queue
    order=check_queue(text)
    assert order.index('concrete')<order.index('uranium-mining')<order.index('logistic-robotics')<order.index('processing-unit')
    assert order.index('land-mine')<order.index('uranium-mining')
    assert order.index('railway')<order.index('advanced-material-processing-2')
    area={}
    links=defaultdict(set)
    def join(a,b):
        assert dist(a,b)<=7.5,(a,b)
        links[a].add(b)
        links[b].add(a)
    tags={'redWorks','extraRed','oreService','plantNuclear','oreBridge','uranium','chipAcid','plantCampus'}
    for t,f,x,y in re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',text,re.M):
        if t not in tags:continue
        tags.remove(t)
        assert int(x)==int(y)==0
        l=read_layout(f+'.fkp')
        at={k:l.xy(e) for k,e in l.entities.items()}
        for k,e in l.entities.items():area[at[k]]=e.name
        for w in l.wires:
            if w.colour=='copper':join(at[w.a],at[w.b])
    assert not tags
    for block in re.findall(r'^\[\n([\s\S]*?)^\]',text,re.M):
        if any('  '+tag+': paste ' in block for tag in ['plantNuclear','oreService','oreBridge','uranium']):
            assert not re.search(r'plantAdvanced|research processing-unit|done plantMall',block)
        for line in block.splitlines():
            if not line.startswith('  wire ') or not line.endswith(' copper'):continue
            a,b=[(int(x),int(y)) for x,y in re.findall(r'@(-?\d+),(-?\d+)',line)]
            if a in area and b in area:join(a,b)
    # The copper contact on the west end is in the already powered red circuit row.
    grid={(243,29)}
    while (more:=grid.union(*(links[p] for p in grid)))!=grid:grid=more
    assert {(272,59),(272,70),(279,59),(377,59),(378,65),(420,65)}<=grid
    cat=Catalog.load()
    for p,n in area.items():
        if n not in ('roboport','electric-mining-drill','pump') or p[0]<274:continue
        assert any(max(abs(x-a),abs(y-b))<=2 for x,y in cat.cells(n,p,4 if n=='pump' else 0)
                   for a,b in grid),(n,p)
    assert sum(n=='electric-mining-drill' and x>=417 for (x,y),n in area.items())==20
    print('Power from red circuits reaches four eastern ports, the pump and 20 drills.')


if __name__=='__main__':
    partition('--build' in sys.argv)
    if '--build' not in sys.argv:verify()
