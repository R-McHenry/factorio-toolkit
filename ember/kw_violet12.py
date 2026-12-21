"""Production science district. Build from C:/fk/ember with PYTHONPATH=C:/fk.

One rail assembler feeds each lab-pack assembler directly. The two banks
stay on the original iron / stone / modules / steel / brick / red taps.
"""
from pathlib import Path
from collections import Counter
from math import dist
from fk.api import Catalog, read_layout
from spine_build import Parts
from make_kilnway import build as compile_fk

ORIGIN=(244,105)
ROWS=range(141,186,4)
MACHINES={'electric-furnace':(253,[107,110,113,116]),'iron-stick':(253,[119,123,127]),
          'rail':(249,ROWS),'production-science-pack':(253,ROWS)}
STEM='kw_violet12'


def build():
    # The ore belt continues south past the brick and iron taps.
    raw=Path('kw_violetfeed.ent').read_text()
    assert 'transport-belt 247,114 E' in raw
    Path(STEM+'_feed.ent').write_text(raw.replace('transport-belt 256,104 S','transport-belt 256,104 W\ntransport-belt 255,104 S').replace('transport-belt 247,114 E','transport-belt 247,114 S'))
    Path(STEM+'_feed.fk').write_text(Path('kw_violetfeed.fk').read_text().replace('kw_violetfeed.ent',STEM+'_feed.ent'))
    compile_fk(STEM+'_feed')
    p=Parts()
    def put(name,x,y,d=''):
        p.put(name,x-244,y-105,d)
    def belt(x,y,d='S'):put('transport-belt',x,y,d)
    def down(x,a,b):
        for y in range(a,b+1):belt(x,y)
    def tunnel(x,a,b):
        put('underground-belt',x,a,'S ug=in')
        put('underground-belt',x,b,'S ug=out')
    def arm(x,y,d,kind=''):
        put(kind+'inserter',x,y,d)
    def post(x,y):put('small-electric-pole',x,y)
    # Mix productivity modules and electric furnaces on opposite lanes.
    belt(256,105)
    belt(255,105)
    belt(255,106,'E')
    down(256,106,128)
    tunnel(256,129,131)
    belt(256,132,'E')
    down(257,132,185)
    down(257,105,129)
    down(249,107,115)
    down(250,105,116)
    # Turn into the last red pickup so red circuits cannot enter the stick lane.
    belt(250,117,'E')
    for y in (107,110,113,116):
        arm(251,115 if y==116 else y,'W','long-handed-')
        arm(251,y+1,'W','fast-')
        arm(255,y,'E','long-handed-')
        arm(255,y+1,'W')
    for y in (106,109,112,116,121,125,129,133,139):post(251,y)
    post(255,132)
    # Iron sticks run on their own belt to the merge with stone.
    down(248,112,116)
    belt(248,117,'E')
    down(249,117,127)
    down(250,118,128)
    for y in (119,123,127):
        arm(251,y,'W','long-handed-')
        for d in (-1,1):arm(251,y+d,'E','fast-')
    tunnel(250,129,131)
    for x in (250,249,248):belt(x,132,'W')
    belt(247,132)
    belt(247,133,'W')
    # Stone from the original brick works, one lane each at the T junction.
    down(247,115,125)
    for x in (247,246,245):belt(x,126,'W')
    down(244,126,132)
    belt(244,133,'E')
    belt(245,133,'E')
    down(246,133,185)
    # Carry the full steel belt across the two one-way underground pairs.
    for x in range(246,258):belt(x,130,'W')
    belt(245,130)
    tunnel(245,131,135)
    down(245,136,185)
    # One fast arm passes rails directly between each pair of machines.
    # No rail belt and no rail buffer. The front of the row never hoards
    # the rails needed by the back of the row.
    for y in ROWS:
        arm(247,y-1,'W','long-handed-')
        arm(247,y,'W','fast-')
        arm(247,y+1,'W','fast-')
        arm(251,y,'W','fast-')
        arm(255,y-1,'E','long-handed-')
        arm(255,y,'W')
        for x in (247,251,255):post(x,y+2)
    for x in (247,255):post(x,139)
    for y in range(138,186):belt(256,y,'N')
    arm(255,138,'E','fast-')
    lines=['import Assembler, Chest from "machines.fk"',
           'module Production12 box (0,0) (13,82) {',
           '  line = Literal<file="kw_violet12.ent"> @(0,0)']
    for key,(x,ys) in MACHINES.items():
        role={'electric-furnace':'kiln','iron-stick':'rod','production-science-pack':'pack','rail':'rail'}[key]
        for i,y in enumerate(ys):
            lines.append(f'  {role}{i} = Assembler<entity=assembling-machine-2,recipe={key}> @({x-244},{y-105})')
    lines+=['  finished = Chest<entity=storage-chest> @(10,33)',
            '  port brick: in stone-brick @(5,2,w)',
            '  port red: in advanced-circuit @(6,0,n)',
            '  port steel: in steel-plate @(13,0,n)',
            '  port moduleIn: in productivity-module @(11,0,n)',
            '  port rock: in stone @(3,10,n)',
            '  port plate: in iron-plate @(4,7,w)']
    def ends(name,quantity=12,port='feed',duty=''):
        return ', '.join(f'{name}{i}.{port}'+duty for i in range(quantity))
    rails=ends('rail',duty=' duty=0.358')
    rods=ends('rod',3,duty=' duty=0.716')
    kilns=ends('kiln',4,duty=' duty=0.715')
    packs=ends('pack')
    lines += [f'  net usebrick: brick -> {kilns}',f'  net usered: red -> {kilns}',
              f'  net usesteel: steel -> {kilns}, {rails}',f'  net userock: rock -> {rails}',
              f'  net useplate: plate -> {rods}',f'  net usemodule: moduleIn -> {packs}',
              f'  net sticks: {ends("rod",3,"take"," duty=0.716")} -> {rails}',
              f'  net furnaces: {ends("kiln",4,"take"," duty=0.715")} -> {packs}']
    for i in range(12):
        lines.append(f'  net direct{i}: rail{i}.take duty=0.358 -> pack{i}.feed')
    lines += [f'  net science: {ends("pack",12,"take")} -> finished.fill','}', 'row = Production12 @(244,105)']
    p.save(STEM,'\n'.join(lines)+'\n')


if __name__=='__main__':build()
