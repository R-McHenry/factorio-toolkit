"""Export copper at the first western relay for ammunition and circuits."""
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

NAME='kw_copperbin'
ORDERS="""# Export from the full copper lane after both wire pickups. Keep collecting
# the upper shelf until the chest can supply the ammunition and wire shops.
[
  when done westRelay and done sideLanes and done upperCopper
  copperExport: paste kw_copperbin.fkp @0,0 ghosts strict
]
on shelfCopper repeat 300s when done northCopperRow and finished @-63,0 >= 60 and free copper-plate < 40 and made military-science-pack < 110 do [
  carry copper-plate 75 out @-63,0
  carry copper-plate 75 out @-61,0
  carry copper-plate 75 out @-59,0
  carry copper-plate 75 out @-57,0
]
"""


def integrated(text):
    if ORDERS in text: return text
    assert 'copperExport:' not in text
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
    assert points[-47,20][0]=='small-electric-pole'
    assert points[-49,21][:2]==('transport-belt',8)
    assert points[-56,41][0]=='roboport'
    for e in site.entities.values():
        x,y=site.xy(e)
        assert (x,y) not in cells and (x,y) not in blocked and (x//32,y//32) in seen
        assert max(abs(x+56),abs(y-41))<25
    add(site)
    assert max(abs(-48+47),abs(21-20))<=2
    assert points[-48,21][:2]==('inserter',12)
    assert points[-47,21][0]=='storage-chest'
    for x in (-57,-59,-61,-63):
        assert re.search(r'stone-furnace '+str(x)+r',0\b',Path('kw_cured.fkp').read_text())
    ids={q:'test/z'+str(i) for i,q in enumerate(points)}
    entities={ids[q]:site.entity(ids[q],n,*q,d,a) for q,(n,d,a) in points.items()}
    g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
    def path(q,item):
        return {k for k,_ in lanes.reach(g,[i for i in g.nodes if i[0]==ids[q]],items=(item,))}
    assert ids[-47,21] in path((-49,21),'copper-plate')
    # The carrier graph reads singular filter. The game's inserter uses filters.
    import json
    attrs=points[-48,21][2]
    assert attrs['use_filters']=='true'
    assert json.loads(attrs['filters'])==[dict(index=1,name='copper-plate')]
    assert ids[-49,23] in path((-49,21),'copper-plate')
    print('Western copper reaches both the new store and the original outlet.')


def lab(site):
    from unittest.mock import patch
    extra=[]
    def put(n,x,y,d=None):
        extra.append(site.entity('lab/s'+str(len(extra)),n,x,y,d,{}))
    put('roboport',-56,41)
    put('small-electric-pole',-53,41)
    put('small-electric-pole',-47,20)
    put('steel-chest',-49,18)
    put('fast-inserter',-49,19,0)
    for y in (20,21,22): put('transport-belt',-49,y,8)
    put('inserter',-49,23,0)
    put('small-electric-pole',-47,23)
    put('steel-chest',-49,24)
    with Oracle(research='none') as o:
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            o.paste(site.with_entities(add=extra))
        o._send("""game.get_surface('oracle').find_entity('steel-chest',{-49+0.5,18.5}).insert{name='iron-plate',count=40}""")
        o.advance(3600)
        a=o.reading(None)
        iron={a.layout.xy(e):sum(n for _,item,n in a.seen[k].holds if item=='iron-plate')
              for k,e in a.layout.entities.items() if a.layout.xy(e) in [(-47,21),(-49,24)]}
        print('Iron at bin and original outlet',iron)
        assert iron=={(-47,21):0,(-49,24):40}
        o._send("""game.get_surface('oracle').find_entity('steel-chest',{-48.5,18.5}).insert{name='copper-plate',count=600}""")
        o.advance(21600)
        a=o.reading(None)
        stored={a.layout.xy(e):sum(n for _,item,n in a.seen[k].holds if item=='copper-plate')
                for k,e in a.layout.entities.items() if a.layout.xy(e) in [(-47,21),(-49,24)]}
        print('Upper bin and existing line after six minutes', stored)
        assert 200<=stored[-47,21]<=202 and stored[-49,24]>=250

if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=compile_site(cat,'--build' in sys.argv,NAME)
    for f in ('kilnway.plan','kilnway-open.plan'):
        scene(Path(f).read_text(),cat,site)
    if '--lab' in sys.argv: lab(site)
