"""Feed the pipe lane of the ten engine presses directly from western iron."""
from pathlib import Path
from dataclasses import replace
from math import dist
import re
import sys

from fk.api import Catalog, force, read_layout, read_reading
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_crank import extension, lab

NAME='kw_underdrive'
ORDERS="""# Four FK tunnels pass below two poles, the steel lift and the copper belt.
# The same plate net feeds pipe production and the standing gear press.
[
  # The dock takes the drill load before the 53 engine sites claim parts.
  # Plate pickup also works from the existing belt before the extra furnaces.
  at 101m30s
  when done bank and done steelLift
  enginePipe: paste kw_underdrive.fkp @0,0 ghosts strict
  when done westRelay and done steamIron
  wire @-35,46 small-electric-pole @-30,41 small-electric-pole copper
  wire @-14,20 small-electric-pole @-14,24 small-electric-pole copper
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
            if not (-62<=pt[0]<=-7 and 8<=pt[1]<=56):
                continue
            points[pt]=e.name,layout.dir(e) or 0,dict(e.attrs)
            for i,j in layout.cells(cat,e):
                cells[i+x0,j+y0]=pt
    add(read_reading('history90_layout.json').layout)
    for f,x,y,t in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if 'on platform' not in t and f!=NAME:
            add(read_layout(f+'.fkp'),int(x),int(y))
    _,blocked,_,seen=terrain()
    assert points[-53,41][0]==points[-14,20][0]=='small-electric-pole'
    assert points[-54,42][:2]==('transport-belt',0)
    assert points[-15,18][:2]==('transport-belt',12)
    assert points[-29,42][:2]==('transport-belt',0)
    assert points[-26,37][:2]==('transport-belt',4)
    assert dist((-35,46),(-30,41))<=7.5 and dist((-14,20),(-14,24))<=7.5
    poles={(-30,41),(-14,24),(-14,20),(-8,22),(-53,41),(-44,42),(-38,42),(-28,35)}
    assert all(points[p][0]=='small-electric-pole' for p in poles-{(-30,41),(-14,24)})
    for e in site.entities.values():
        footprint=site.cells(cat,e)
        for x,y in footprint:
            assert (x,y) not in cells and (x,y) not in blocked and (x//32,y//32) in seen,(x,y,cells.get((x,y)))
            assert max(abs(x+7),abs(y-54))<=55,(x,y)
        if 'inserter' in e.name or 'assembling-machine' in e.name:
            assert any(max(abs(u-x),abs(v-y))<=2 for u,v in footprint for x,y in poles)
    add(site)
    ids={q:'test/z'+str(i) for i,q in enumerate(points)}
    entities={ids[q]:site.entity(ids[q],n,*q,d,a) for q,(n,d,a) in points.items()}
    g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
    def path(q,item):
        return {k for k,_ in lanes.reach(g,[i for i in g.nodes if i[0]==ids[q]],items=(item,))}
    assert ids[-15,22] in path((-54,42),'iron-plate')
    assert ids[-10,20] in path((-54,42),'iron-plate')
    assert ids[-54,39] in path((-54,42),'iron-plate')
    assert ids[-15,22] not in path((-29,42),'steel-plate')
    assert ids[-15,22] not in path((-26,37),'copper-ore')
    engines=path((-15,22),'pipe')
    assert all(ids[x,15] in engines for x in range(-43,-15,3))
    print('Four crossings, continued north feed, ten engine inputs, power and terrain checked.')


if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=extension('--build' in sys.argv)
    for f in ('kilnway.plan','kilnway-open.plan'):
        scene(Path(f).read_text(),cat,site)
    if '--lab' in sys.argv: lab(site)
