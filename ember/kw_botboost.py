"""Dedicated steel feeds for the original flying-frame machines.

From ember with PYTHONPATH=C:/fk run python -B kw_botboost.py. Use
--build to regenerate the three FK assets before checking both plans.
"""
from dataclasses import replace
from math import dist
from pathlib import Path
from collections import Counter
import re
import sys

from fk.api import Catalog, read_layout, read_reading
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_botboost'
X, Y = -53, -7
BELT = 'transport-belt'
ARM = 'inserter'
LONG = 'long-handed-inserter'
POLE = 'small-electric-pole'
FURNACE = 'stone-furnace'
FRAME = 'flying-robot-frame'
ORDERS = """# Redistribute 30 of the 100 boards in the finisher chest at 1h30.
# The two motor and four frame machines share their respective inputs.
[
  at 92m
  carry electronic-circuit 12 out @-28,-2
  carry electronic-circuit 12 in @-20,-18
  at 94m
  carry electronic-circuit 18 out @-28,-2
  carry electronic-circuit 18 in @-19,1
]
# Two small furnaces tap the steam feed after the circuit shop.
# Long arms carry steel across the frame returns to the original machines.
[
  at 93m05s
  when done steamIron and done wingBridge
  frameSteel: paste kw_botboost.fkp @0,0 ghosts strict
  wire @-49,5 small-electric-pole @-52,1 small-electric-pole copper
  carry coal 24 in @-51,-7 --inventory fuel
  carry coal 24 in @-51,0 --inventory fuel
]
on frameFuel repeat 3000s when done frameSteel and have solid-fuel >= 48 do (
  carry solid-fuel 24 in @-51,-7 --inventory fuel
  carry solid-fuel 24 in @-51,0 --inventory fuel
)
"""


def integrated(text):
    if ORDERS in text:
        return text
    if 'frameSteel:' in text:
        old = '  at 106m\n  when done steamIron and done wingBridge'
        text = text.replace(old, old.replace('106m','93m05s'))
        wire = '  wire @-49,5 small-electric-pole @-52,1 small-electric-pole copper'
        if wire+'\n]' in text:
            text = text.replace(wire+'\n]', ORDERS[ORDERS.index(wire):ORDERS.index('\non frameFuel')])
        assert text.count(ORDERS)==1
        return text
    old = 'request @-28,-2 requester-chest electronic-circuit=20'
    assert text.count(old)==1
    text = text.replace(old, old[:-2]+'12')
    # A dry frame line left 196 boards in the idle finisher at 149m50s.
    # Only top it up while frames are moving and builders are not.
    old = 'on keepBuilders repeat 90s when time >= 97m and robots construction < 800'
    assert text.count(old)==1
    text = text.replace(old, old+' and flow flying-robot-frame >= 0.05/s')
    i = text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def sources():
    parts = []
    def put(kind,x,y,d=''):
        parts.append(f'{kind} {x-X},{y-Y} {d}'.rstrip())
    def east(a,b,y):
        for x in range(a,b+1):
            put(BELT,x,y,'E')
    for y in (-7,0):
        put(ARM,-53,y,'W')
        put(FURNACE,-51,y)
        put(ARM,-50,y,'W')
        put(POLE,-52,y+1)
    # Cross copper, steam, the construction robot belt, and the return.
    put(BELT,-49,-7,'E')
    put(LONG,-47,-7,'W')
    put(POLE,-47,-6)
    east(-45,-37,-7)
    put(LONG,-35,-7,'W')
    put(BELT,-33,-7,'N')
    put(BELT,-33,-8,'E')
    # A north-facing tip stops steel short of the west construction lane.
    put(BELT,-32,-8,'N')
    put(LONG,-30,-8,'W')
    put(BELT,-28,-8,'S')
    east(-28,-27,-7)
    put(LONG,-25,-7,'W')
    put(BELT,-23,-7,'S')
    east(-23,-20,-6)
    put(LONG,-20,-4,'N')
    # Reach across the two circuit feeds, then cross the lower return.
    put(BELT,-49,0,'E')
    for y in (0,1,2):
        put(BELT,-48,y,'S')
    put(LONG,-48,4,'N')
    put(BELT,-48,6,'W')
    put(BELT,-49,6,'W')
    put(LONG,-47,6,'W')
    put(BELT,-45,6,'S')
    east(-45,-36,7)
    put(LONG,-34,7,'W')
    for y in (7,8):
        put(BELT,-32,y,'S')
    east(-32,-22,9)
    put(BELT,-21,9,'N')
    east(-21,-20,8)
    put(LONG,-20,6,'S')
    source = f"""module FrameSteel box (0,-1) (33,16) {{
  works = Literal<file="{NAME}.ent"> @(0,0)
  port northIron: in iron-plate @(0,0,w)
  port southIron: in iron-plate @(0,7,w)
  port northFrame: out steel-plate @(33,3,s)
  port southFrame: out steel-plate @(33,13,n)
}}
steel = FrameSteel @({X},{Y})
"""
    return {NAME+'.fk':source, NAME+'.ent':'\n'.join(parts)+'\n'}


def check(text, cat, stamp):
    text = integrated(text)
    assert integrated(text) == text and text.count(ORDERS)==1
    p = parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    assert text.count('frameSteel: paste kw_botboost.fkp @0,0 ghosts strict')==1
    assert 'request @-28,-2 requester-chest electronic-circuit=12' in text
    assert 'and flow flying-robot-frame >= 0.05/s and have electronic-circuit' in text
    base = read_reading('history90_layout.json')
    positions, occupied = {}, {}
    def add(layout,dx=0,dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            pt=(x+dx,y+dy)
            if -58<=pt[0]<=-12 and -23<=pt[1]<=14:
                positions[pt]=(e.name,layout.dir(e) or 0,dict(e.attrs))
                for i,j in layout.cells(cat,e):
                    occupied[i+dx,j+dy]=pt
    add(base.layout)
    for stem,dx,dy,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem!=NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(dx),int(dy))
    _,blocked,_,chunks=terrain()
    pads=set()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in occupied and q not in pads and q not in blocked,q
            assert (q[0]//32,q[1]//32) in chunks
            pads.add(q)
    add(stamp)
    initial = next(base.seen[k] for k,e in base.layout.entities.items() if base.layout.xy(e)==(-28,-2))
    assert ('chest','electronic-circuit',100) in initial.holds
    for pt in [(-20,-18),(-19,1)]:
        assert positions[pt][0]=='requester-chest'
    for pt in [(-19,-2),(-19,4)]:
        assert positions[pt][2]['recipe']==FRAME
    # All three new power poles form a chain back to the circuit shop.
    link = {(-49,5),(-52,1)}
    assert dist(*link)<=7.5
    for w in stamp.wires:
        assert w.colour=='copper'
        assert dist(stamp.xy(stamp.entities[w.a]),stamp.xy(stamp.entities[w.b]))<=7.5
    for _ in range(3):
        for w in stamp.wires:
            a,b=stamp.xy(stamp.entities[w.a]),stamp.xy(stamp.entities[w.b])
            if a in link or b in link:
                link.update((a,b))
    assert link=={(-49,5),(-52,1),(-52,-6),(-47,-6)}
    poles=link|{(-35,-9),(-30,-7),(-26,-6),(-21,-4),(-35,9),(-21,6)}
    assert all(positions[q][0]==POLE for q in poles)
    for e in stamp.entities.values():
        if e.name in (ARM,LONG):
            x,y=stamp.xy(e)
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles), (x,y)
    # Reconstruct the final local transport graph. A stopped tip cannot
    # side-load onto the adjacent motor, frame or circuit belt.
    ids={q:'test/k'+str(i) for i,q in enumerate(positions)}
    entities={ids[q]:stamp.entity(ids[q],n,*q,d,a) for q,(n,d,a) in positions.items()}
    graph=lanes.build(carriers.graph(replace(stamp,entities=entities,wires=()),cat),cat)
    def downstream(q,item):
        inputs=[p for p in graph.nodes if p[0]==ids[q]]
        return {k for k,_ in lanes.reach(graph,inputs,items=(item,))}
    paths=[]
    for y,z in [(-7,-2),(0,4)]:
        assert positions[-54,y][:2]==(BELT,0)
        assert ids[-51,y] in downstream((-54,y),'iron-plate')
        path=downstream((-51,y),'steel-plate')
        assert ids[-19,z] in path,(y,z)
        assert not {q for q,k in ids.items() if k in path and q not in pads and q!=(-19,z)},y
        paths.append(path)
    assert not paths[0]&paths[1]
    assert ids[-54,-12] in downstream((-54,3),'iron-plate')
    assert ids[-46,-12] in downstream((-46,11),'copper-plate')
    assert ids[-31,-12] in downstream((-31,-5),'construction-robot')
    for pt in [(-19,-2),(-19,4)]:
        assert ids[-28,-5] in downstream(pt,FRAME)
    print('Steel reaches both frames independently. Iron, copper, robot and frame lanes verified.')


if __name__=='__main__':
    cat=Catalog.load()
    build='--build' in sys.argv
    for path,s in sources().items():
        if build:
            Path(path).write_text(s,encoding='utf-8')
        assert Path(path).read_text()==s
    stamp=compile_site(cat,build,NAME)
    rate=2*60*cat.craft_rate(FRAME,'assembling-machine-2')[FRAME]
    steel=2*60*cat.craft_rate('steel-plate',FURNACE)['steel-plate']
    assert steel>=rate==4.5
    print(Counter(e.name for e in stamp.entities.values()))
    print('Per minute with inputs supplied:',steel,'steel and',rate,'frames')
    for filename in ('kilnway-open.plan','kilnway.plan'):
        check(Path(filename).read_text(),cat,stamp)
