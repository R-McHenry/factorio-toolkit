"""Three additional iron furnaces feed both circuit shops and frame steel.

Run python -B kw_boostiron.py in ember with PYTHONPATH=C:/fk.
--build regenerates the FK source, literal and compiled stamp.
"""
from dataclasses import replace
from pathlib import Path
from collections import Counter
from math import dist
import re
import sys

from fk.api import Catalog, read_layout, read_reading
from fk.judge import carriers, lanes
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_boostiron'
LONG = 'long-handed-inserter'
BELT = 'transport-belt'
POLE = 'small-electric-pole'
ORE = 'iron-ore'
IRON = 'iron-plate'
ORDERS = """# The three extra furnaces have their own ore pickup and hopper arm.
# Long arms feed the circuit return across both sides of the row.
[
  when done steamIron and done rowFuel
  frameIron: paste kw_boostiron.fkp @0,0 ghosts strict
  wire @-58,51 small-electric-pole @-61,51 small-electric-pole copper
]
"""


def integrated(text):
    if ORDERS in text:
        return text
    assert 'frameIron:' not in text
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def sources():
    # Relative to (-62,45). The ore arm reaches over the hopper arm.
    # The west ore belt sometimes has coal on its other lane.
    lines=[
        'long-handed-inserter 1,9 S use_filters=true filters=\'[{"index":1,"name":"iron-ore"}]\'',
        'transport-belt 1,7 W',
        'inserter 1,8 E',
        'small-electric-pole 1,6',
        'small-electric-pole 1,2',
        'small-electric-pole 7,2',
    ]
    lines.extend(f'transport-belt 0,{y} N' for y in range(8,-1,-1))
    for y in (4,2,0):
        lines.extend((f'long-handed-inserter 2,{y} W',
                      f'stone-furnace 4,{y} recipe=iron-plate fuel=coal',
                      f'long-handed-inserter 6,{y} W'))
    source="""module CircuitFurnaces box (0,-1) (7,9) {
  line = Literal<file="kw_boostiron.ent"> @(0,0)
  port ore: in iron-ore @(1,9,s)
  port fuel: in coal @(1,8,e)
  port north: out iron-plate @(6,0,e)
  port middle: out iron-plate @(6,2,e)
  port south: out iron-plate @(6,4,e)
}
extra = CircuitFurnaces @(-62,45)
"""
    return {NAME+'.fk':source, NAME+'.ent':'\n'.join(lines)+'\n'}


def check(text,cat,stamp):
    text=integrated(text)
    assert integrated(text)==text and text.count(ORDERS)==1
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    positions,occupied={},{}
    def add(layout,dx=0,dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            pos=x+dx,y+dy
            if -65<=pos[0]<=-48 and -11<=pos[1]<=58:
                positions[pos]=e.name,layout.dir(e) or 0,dict(e.attrs)
                for a,b in layout.cells(cat,e):
                    occupied[a+dx,b+dy]=pos
    add(read_reading('history90_layout.json').layout)
    for stem,dx,dy,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem!=NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(dx),int(dy))
    _,blocked,_,chunks=terrain()
    pads=set()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in occupied and q not in blocked and q not in pads,q
            assert (q[0]//32,q[1]//32) in chunks
            pads.add(q)
    add(stamp)
    assert positions[-60,53][0]=='iron-chest'
    assert positions[-61,56][:2]==(BELT,0)
    assert positions[-61,54][2]['use_filters']=='true' and ORE in positions[-61,54][2]['filters']
    assert positions[-61,53][:2]==('inserter',4)
    assert positions[-61,54][:2]==(LONG,8)
    assert positions[-61,52][:2]==(BELT,12)
    assert all(positions[-62,y][:2]==(BELT,0) for y in range(45,54))
    anchor=(-58,51)
    live={anchor,(-61,51)}
    assert dist(*live)<=7.5
    for _ in range(3):
        for w in stamp.wires:
            a,b=stamp.xy(stamp.entities[w.a]),stamp.xy(stamp.entities[w.b])
            assert w.colour=='copper' and dist(a,b)<=7.5
            if a in live or b in live:
                live.update((a,b))
    assert live=={anchor,(-61,51),(-61,47),(-55,47)}
    live.add((-60,56))
    assert all(positions[q][0]==POLE for q in live)
    for e in stamp.entities.values():
        if e.name in ('inserter',LONG):
            x,y=stamp.xy(e)
            assert any(max(abs(x-a),abs(y-b))<=2 for a,b in live), (x,y)

    ids={q:'test/p'+str(i) for i,q in enumerate(positions)}
    entities={ids[q]:stamp.entity(ids[q],n,*q,d,a) for q,(n,d,a) in positions.items()}
    g=lanes.build(carriers.graph(replace(stamp,entities=entities,wires=()),cat),cat)
    def downstream(q,item):
        inputs=[p for p in g.nodes if p[0]==ids[q]]
        return set(lanes.reach(g,inputs,items=(item,)))
    # Inspect both lanes after the side load and at all three pickups.
    ore=downstream((-61,54),ORE)
    fuel=downstream((-61,53),'coal')
    for y in range(45,53):
        belt=ids[-62,y]
        assert (belt,'R') in ore and (belt,'L') not in ore
        assert (belt,'L') in fuel and (belt,'R') not in fuel
    for y in (45,47,49):
        furnace=(-58,y)
        assert (ids[furnace],'') in ore&fuel
        path={k for k,lane in downstream(furnace,IRON)}
        for target in [(-54,43),(-54,10),(-51,10),(-54,-8)]:
            assert ids[target] in path,(furnace,target)
        if 'frameSteel: paste' in text:
            assert {ids[-51,0],ids[-51,-7]}<=path
    assert ids[-60,55] in {k for k,lane in downstream((-61,56),ORE)}
    assert ids[-60,55] in {k for k,lane in downstream((-60,54),'coal')}
    rate=3*60*cat.craft_rate(IRON,'stone-furnace')[IRON]
    pickup=60*g.nodes[(ids[-61,54],'')].cap
    print('Plate capacity per minute',rate,'ore pickup',pickup)
    assert pickup>=rate==56.25
    print('Separate fuel and ore lanes, three outputs, circuit and steam feeds and starter line checked.')


if __name__=='__main__':
    cat=Catalog.load()
    build='--build' in sys.argv
    for path,s in sources().items():
        if build:
            Path(path).write_text(s,encoding='utf-8')
        assert Path(path).read_text()==s
    site=compile_site(cat,build,NAME)
    print(Counter(e.name for e in site.entities.values()))
    for filename in ('kilnway-open.plan','kilnway.plan'):
        check(Path(filename).read_text(),cat,site)
