"""Give the machine and mining line its own draw before the belt press."""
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

NAME='kw_pitlift'
ORDERS="""# Take one arm of iron before the belt gear press. Run to the drill and
# machine splitter through either the tunnel or the long arm over the belt bin.
[
  at 92m
  pitLift: paste kw_pitlift.fkp @0,0 ghosts strict
  wire @15,65 medium-electric-pole @9,67 small-electric-pole copper
]
"""


def integrated(text):
    if ORDERS in text: return text
    assert 'pitLift:' not in text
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
            if not (5<=pt[0]<=36 and 27<=pt[1]<=76):
                continue
            points[pt]=e.name,layout.dir(e) or 0,dict(e.attrs)
            for i,j in layout.cells(cat,e):
                cells[i+x0,j+y0]=pt
    add(read_reading('history90_layout.json').layout)
    for f,x,y,t in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if 'on platform' not in t and f!=NAME:
            add(read_layout(f+'.fkp'),int(x),int(y))
    _,blocked,_,seen=terrain()
    assert points[15,65][0]=='medium-electric-pole'
    assert points[11,68][:2]==points[14,62][:2]==('transport-belt',4)
    assert points[23,63][:2]==('transport-belt',8)
    assert dist((15,65),(9,67))<=7.5
    for e in site.entities.values():
        for t in site.cells(cat,e):
            x,y=t
            assert t not in cells and t not in blocked and (x//32,y//32) in seen,(x,y,cells.get(t))
            assert max(abs(x+7),abs(y-54))<=55
            if 'inserter' in e.name:
                assert max(abs(x-9),abs(y-67))<=2 or max(abs(x-15),abs(y-65))<=3
    add(site)
    for skip in (set(),{(16,63)},{(16,62),(18,62)}):
        ids={q:'test/z'+str(i) for i,q in enumerate(points) if q not in skip}
        entities={ids[q]:site.entity(ids[q],n,*q,d,a) for q,(n,d,a) in points.items() if q in ids}
        g=lanes.build(carriers.graph(replace(site,entities=entities,wires=()),cat),cat)
        source=[i for i in g.nodes if i[0]==ids[11,68]]
        reach={k for k,_ in lanes.reach(g,source,items=('iron-plate',))}
        for q in [(13,65),(17,65),(23,63),(26,52),(26,51),(29,35),(23,35),(28,32),(24,32)]:
            assert ids[q] in reach,(q,skip)
        assert ids[17,62] not in reach
    print('Both belt presses and the drill and AM1 feeds pass with either crossing open.')


def lab(site):
    """Supply the real machine junction and collect downstream of both branches."""
    for tunnel in (False,True):
        extra=[]
        def put(n,x,y,d=None,a=None):
            extra.append(site.entity('field/s'+str(len(extra)),n,x,y,d,a or {}))
        put('medium-electric-pole',15,65)
        put('steel-chest',8,68)
        put('fast-inserter',9,68,12)
        for x in range(10,14):put('transport-belt',x,68,4)
        put('inserter',13,67,8)
        put('steel-chest',13,66)
        put('small-electric-pole',24,65)
        put('fast-inserter',23,65,0)
        put('steel-chest',23,66)
        for y in (63,64):put('transport-belt',23,y,8)
        # Reproduce both existing ends of the crossfeed belt.
        l=read_layout('kw_crossfeed.fkp')
        for e in l.entities.values():
            x,y=l.xy(e)
            if x<12 or y!=62 or (not tunnel and x in (16,18)):continue
            put(e.name,x,y,l.dir(e),dict(e.attrs))
        feed=site.with_entities(add=extra)
        if tunnel:
            feed=replace(feed,entities={k:e for k,e in feed.entities.items() if feed.xy(e)!=(16,63)})
        with Oracle(research='none') as o:
            o.paste(feed)
            o._send("""game.get_surface('oracle').find_entity('steel-chest',{8.5,68.5}).insert{name='iron-plate',count=750}""")
            o.advance(10800)
            a=o.reading(None)
            counts={a.layout.xy(e):sum(n for _,item,n in a.seen[k].holds if item=='iron-plate')
                    for k,e in a.layout.entities.items() if a.layout.xy(e) in [(13,66),(23,66)]}
            print('Tunnel only' if tunnel else 'Long arm only',counts)
            assert len(counts)==2 and min(counts.values())>=110,counts

if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=compile_site(cat,'--build' in sys.argv,NAME)
    for f in ('kilnway.plan','kilnway-open.plan'):
        scene(Path(f).read_text(),cat,site)
    if '--lab' in sys.argv: lab(site)
