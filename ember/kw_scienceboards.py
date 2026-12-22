"""Make construction circuits from the two exits of military science.

Both plate branches feed the science inputs before this cell. The long
output arm shares the science store. No new bin or splitter is required.
"""
from pathlib import Path
from dataclasses import replace
from math import dist
import re
import sys
from collections import Counter

from fk.api import Catalog, Oracle, force, read_layout, read_reading
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_scienceboards'
ORDERS="""# Recover iron after the final military pickup and copper after the ammo shop.
[
  when done primeMetals and done studyBoost
  scienceBoards: paste kw_scienceboards.fkp @0,0 ghosts strict
  wire @39,25 small-electric-pole @42,23 small-electric-pole copper
]
on boardReserve repeat 15s when done scienceBoards and finished @44,23 >= 2 and have electronic-circuit < 12 do carry electronic-circuit 4 out @44,23
"""


def integrated(text):
    if ORDERS in text:
        return text
    assert text.count('  turn @39,45 inserter E\n')==1
    text=text.replace('  turn @39,45 inserter E\n','  # Keep iron flowing through the science line to the circuit shop.\n')
    return text.replace('\n)\nend ', '\n'+ORDERS+'\n)\nend ')


def scene(text,cat,site):
    text=integrated(text)
    assert text.count(ORDERS)==1 and 'turn @39,45' not in text
    assert text.count('turn @38,27 inserter E')==1
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells={}
    points={}
    def add(layout,x0=0,y0=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            pt=x+x0,y+y0
            if not (29<=pt[0]<=51 and 13<=pt[1]<=46):
                continue
            points[pt]=e.name,layout.dir(e) or 0,dict(e.attrs)
            for i,j in layout.cells(cat,e):
                cells[i+x0,j+y0]=pt
    add(read_reading('history90_layout.json').layout)
    for f,x,y,t in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if 'on platform' not in t and f!=NAME:
            add(read_layout(f+'.fkp'),int(x),int(y))
    _,blocked,_,seen=terrain()
    assert points[39,25][0]=='small-electric-pole'
    assert points[43,19][0]=='storage-chest'
    assert points[46,18][:2]==points[38,27][:2]==('inserter',8)
    assert points[46,19][:2]==points[40,28][:2]==('transport-belt',4)
    assert max(abs(x-y) for x,y in zip((43,19),(33,41)))<25
    assert dist((39,25),(42,23))<=7.5
    assert {frozenset([site.xy(site.entities[w.a]),site.xy(site.entities[w.b])]) for w in site.wires}=={frozenset([(42,23),(46,23)])}
    for e in site.entities.values():
        footprint=site.cells(cat,e)
        for x,y in footprint:
            assert (x,y) not in cells and (x,y) not in blocked and (x//32,y//32) in seen,(x,y,cells.get((x,y)))
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            assert any(max(abs(u-x),abs(v-y))<=2 for u,v in footprint for x,y in [(42,23),(46,23),(39,25),(39,27)])
    add(site)
    ids={q:'test/z'+str(i) for i,q in enumerate(points)}
    entities={ids[q]:site.entity(ids[q],n,*q,d,a) for q,(n,d,a) in points.items()}
    g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
    def path(q,item):
        return {k for k,_ in lanes.reach(g,[i for i in g.nodes if i[0]==ids[q]],items=(item,))}
    assert {ids[46,18],ids[44,23]}<=path((46,19),'iron-plate')
    assert {ids[38,27],ids[40,23]}<=path((38,28),'copper-plate')
    assert ids[44,23] in path((40,23),'copper-cable')
    assert ids[43,19] in path((44,23),'electronic-circuit')
    print('Military inputs, both plate exits, cable and board outputs, power, coverage and clearances checked.')


def lab(site):
    from unittest.mock import patch
    extra=[]
    def put(n,x,y,d=None):
        extra.append(site.entity('lab/n'+str(len(extra)),n,x,y,d,{}))
    put('roboport',33,41)
    put('small-electric-pole',36,41)
    put('storage-chest',43,19)
    put('small-electric-pole',39,25)
    put('small-electric-pole',39,27)
    put('transport-belt',40,28,4)
    put('fast-inserter',39,28,12)
    put('steel-chest',38,28)
    put('transport-belt',46,19,4)
    put('fast-inserter',45,19,12)
    put('steel-chest',44,19)
    put('small-electric-pole',45,18)
    with Oracle(research='none') as o:
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            o.paste(site.with_entities(add=extra))
        o._send("""local s=game.get_surface('oracle')
        s.find_entity('steel-chest',{38.5,28.5}).insert{name='copper-plate',count=350}
        s.find_entity('steel-chest',{44.5,19.5}).insert{name='iron-plate',count=200}""")
        for m in (2,4):
            o.advance(7200)
            a=o.reading(None)
            n=sum(n for k,e in a.layout.entities.items() if a.layout.xy(e)==(43,19)
                  for _,item,n in a.seen[k].holds if item=='electronic-circuit')
            print(m,'minutes',n,'circuits')
            assert (65<=n<=82 if m==2 else 120<=n<=122),n


if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=compile_site(cat,False,NAME)
    for f in ('kilnway.plan','kilnway-open.plan'):
        scene(Path(f).read_text(),cat,site)
    if '--lab' in sys.argv:
        lab(site)
