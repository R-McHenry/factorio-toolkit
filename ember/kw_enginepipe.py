"""Feed the pipe lane of the ten engine presses directly from western iron."""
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

NAME='kw_enginepipe'
ORDERS="""# Send the western plate surplus under the steel and copper lanes.
# The engine bank keeps its own pipes while the other shop fills the mall.
[
  when done frameIron and done westRelay and done steamIron
  enginePipe: paste kw_enginepipe.fkp @0,0 ghosts strict
  wire @-31,20 small-electric-pole @-28,22 small-electric-pole copper
]
"""


def integrated(text):
    if ORDERS in text: return text
    assert 'enginePipe:' not in text
    return text.replace('\n)\nend ', '\n'+ORDERS+'\n)\nend ')


def scene(text,cat,site):
    text=integrated(text)
    assert text.count(ORDERS)==1
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells={}
    points={}
    def add(layout,x0=0,y0=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            pt=x+x0,y+y0
            if not (-62<=pt[0]<=-10 and 8<=pt[1]<=56):
                continue
            points[pt]=e.name,layout.dir(e) or 0,dict(e.attrs)
            for i,j in layout.cells(cat,e):
                cells[i+x0,j+y0]=pt
    add(read_reading('history90_layout.json').layout)
    for f,x,y,t in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if 'on platform' not in t and f!=NAME:
            add(read_layout(f+'.fkp'),int(x),int(y))
    _,blocked,_,seen=terrain()
    assert points[-53,41][0]==points[-31,20][0]=='small-electric-pole'
    assert points[-54,42][:2]==('transport-belt',0)
    assert points[-26,18][:2]==('transport-belt',12)
    assert points[-29,42][:2]==('transport-belt',0)
    assert points[-26,37][:2]==('transport-belt',4)
    assert dist((-31,20),(-28,22))<=7.5
    for e in site.entities.values():
        footprint=site.cells(cat,e)
        for x,y in footprint:
            assert (x,y) not in cells and (x,y) not in blocked and (x//32,y//32) in seen,(x,y,cells.get((x,y)))
            assert max(abs(x+7),abs(y-54))<=55,(x,y)
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            assert any(max(abs(u-x),abs(v-y))<=2 for u,v in footprint for x,y in [(-28,22),(-53,41)])
    add(site)
    ids={q:'test/z'+str(i) for i,q in enumerate(points)}
    entities={ids[q]:site.entity(ids[q],n,*q,d,a) for q,(n,d,a) in points.items()}
    g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
    def path(q,item):
        return {k for k,_ in lanes.reach(g,[i for i in g.nodes if i[0]==ids[q]],items=(item,))}
    assert ids[-26,22] in path((-54,42),'iron-plate')
    assert ids[-54,39] in path((-54,42),'iron-plate')
    assert ids[-26,22] not in path((-29,42),'steel-plate')
    assert ids[-26,22] not in path((-26,37),'copper-ore')
    engines=path((-26,22),'pipe')
    assert all(ids[x,15] in engines for x in range(-43,-26,3))
    assert ids[-22,15] not in engines
    print('Both crossings, continued north feed, six engine inputs, power and terrain checked.')


def lab(site):
    """Build the original gear/pipe junction and both iron outlets around the tap."""
    extra=[]
    def put(n,x,y,d=None):
        extra.append(site.entity('field/s'+str(len(extra)),n,x,y,d,{}))
    put('small-electric-pole',-53,41)
    put('steel-chest',-54,45)
    put('fast-inserter',-54,44,8)
    for y in (43,42,41): put('transport-belt',-54,y,0)
    put('inserter',-54,40,8)
    put('steel-chest',-54,39)
    put('steel-chest',-20,21)
    put('small-electric-pole',-19,20)
    put('inserter',-20,20,8)
    put('transport-belt',-20,19,0)
    put('transport-belt',-20,17,8)
    for x in range(-20,-38,-1): put('transport-belt',x,18,12)
    put('fast-inserter',-38,18,4)
    put('steel-chest',-39,18)
    put('small-electric-pole',-38,19)
    with Oracle(research='none') as o:
        o.paste(site.with_entities(add=extra))
        o._send("""local s=game.get_surface('oracle')
        s.find_entity('steel-chest',{-53.5,45.5}).insert{name='iron-plate',count=900}
        s.find_entity('steel-chest',{-19.5,21.5}).insert{name='iron-gear-wheel',count=500}""")
        for m in (3,6):
            o.advance(10800)
            a=o.reading(None)
            stock=Counter()
            for k,e in a.layout.entities.items():
                if a.layout.xy(e) in [(-39,18),(-54,39)]:
                    for _,item,n in a.seen[k].holds: stock[item]+=n
            print(m,'minutes',dict(stock))
            if m==6: assert min(stock['pipe'],stock['iron-plate'],stock['iron-gear-wheel'])>=150, stock


if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=compile_site(cat,'--build' in sys.argv,NAME)
    for f in ('kilnway.plan','kilnway-open.plan'):
        scene(Path(f).read_text(),cat,site)
    if '--lab' in sys.argv: lab(site)
