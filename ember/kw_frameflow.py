"""Check the short green-circuit lift and the unchanged frame return.

Run from ember with PYTHONPATH=C:/fk using python -B kw_frameflow.py.
"""
from pathlib import Path
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_frameflow'


def integrated(text):
    orders=Path(NAME+'.plan').read_text()
    if orders in text:
        return text
    assert 'frameLift:' not in text
    assert text.count('hatchery: paste kw_hatchery_boards.fkp')==1
    mark=text.rindex('\n)\nend ')
    return text[:mark]+'\n'+orders+text[mark:]


def check(file, cat, stamp):
    text=integrated(Path(file).read_text())
    assert integrated(text)==text
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    assert text.count('frameLift: paste kw_frameflow.fkp @0,0 ghosts strict')==1
    at={}
    def add(layout, dx=0, dy=0):
        for e in layout.entities.values():
            x,y=layout.xy(e)
            if not (-36<=x+dx<=-6 and -10<=y+dy<=16):
                continue
            for u,v in layout.cells(cat,e):
                at[u+dx,v+dy]=(e.name,layout.dir(e) or 0,dict(e.attrs),(x+dx,y+dy))
    base=read_reading('history90_layout.json').layout
    add(base)
    for stem,a,b,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
        if stem!=NAME and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(a),int(b))
    _,blocked,_,chunks=terrain()
    poles=((-21,6),(-21,3))
    assert all(at[p][0]=='small-electric-pole' for p in poles)
    for e in stamp.entities.values():
        for x,y in stamp.cells(cat,e):
            assert (x,y) not in at and (x,y) not in blocked,(file,x,y)
            assert (x//32,y//32) in chunks
            assert max(abs(x-8),abs(y-8))<cat.entity('roboport')['construction_radius']
            if 'inserter' in e.name:
                assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles)
    add(stamp)
    def arm(pos,source,destination):
        name,d,_,_=at[pos]
        r={'inserter':1,'long-handed-inserter':2}[name]
        u,v={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
        x,y=pos
        assert at[x+r*u,y+r*v][3]==source,(pos,source)
        assert at[x-r*u,y-r*v][3]==destination,(pos,destination)
    assert all(at[x,10][:2]==('transport-belt',4) for x in range(-32,-19))
    arm((-22,8),(-22,10),(-22,6))
    assert all(at[-22,y][:2]==('transport-belt',0) for y in (4,5,6))
    arm((-22,3),(-22,4),(-22,1))
    arm((-21,4),(-22,4),(-19,4))
    assert all(at[q][2]['recipe']=='flying-robot-frame' for q in ((-22,1),(-19,4)))
    arm((-24,1),(-22,1),(-25,1))
    arm((-19,6),(-19,4),(-19,7))
    assert all(at[x,7][:2]==('transport-belt',12) for x in range(-24,-18))
    arm((-18,10),(-20,10),(-16,10))
    assert 'logistic_condition' not in at[-18,10][2]
    assert at[-16,10][0]=='passive-provider-chest'
    print(file,'checked two direct feeds, both frame outputs, overflow and power.')


if __name__=='__main__':
    cat=Catalog.load()
    stamp=compile_site(cat,False,NAME)
    compile_site(cat,False,'kw_hatchery_boards')
    rate=2*60*cat.craft_rate('flying-robot-frame','assembling-machine-2')['flying-robot-frame']
    print('Combined machine limit',rate,'frames/min on the two direct feeds.')
    for file in ('kilnway-open.plan','kilnway.plan'):
        check(file,cat,stamp)
