"""Export surplus hatchery cable to the existing pole and circuit requesters.

At 104m55 through 131m50 in kw_district136 the wire press was full, its
plate line stocked and the adjacent west bin empty. The other two sources
were waiting for a storage chest at (-13,-30) and four tunnels at x=-4.
"""
from pathlib import Path
import re
from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_polewire'
ORDERS = """# Use the hatchery cable reserve for poles. The long arm crosses iron.
# One AM2 can supply all three ordinary output arms at a time.
[
  at 101m
  when done westBuffer and done hatchery and done redOre
  poleWire: paste kw_polewire.fkp @0,0 ghosts strict
  wire @-53,19 small-electric-pole @-52,16 small-electric-pole copper
  when research automation-2 and finished @-52,14 >= 1 and (have assembling-machine-2 >= 2 or time >= 108m)
  upgrade @-52,14 assembling-machine-1 assembling-machine-2
]
# Collect only a backed-up batch. The circuit inserters keep the first twelve.
on wireOverflow repeat 20s when done poleWire and have copper-cable < 48 and ghosts small-electric-pole >= 4 and finished @-52,14 >= 24 do carry copper-cable 12 out @-52,14
"""


def integrated(text):
    if 'poleWire: paste kw_polewire.fkp' in text:
        return text
    i = text.rindex('\n)\nend ')
    return text[:i] + '\n' + ORDERS + text[i:]


def check(plan,cat,stamp):
    text = integrated(plan)
    assert integrated(text)==text and text.count('upgrade @-52,14 ') == 1
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    cells={}
    def add(l,i=0,j=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            if -60<=x+i<=10 and -5<=y+j<=45:
                for a,b in l.cells(cat,e):
                    cells[a+i,b+j]=e.name,l.dir(e) or 0,dict(e.attrs).get('recipe')
    add(read_reading('history90_layout.json').layout)
    for n,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text,re.M):
        if n!=NAME and 'on platform' not in tail:
            add(read_layout(n+'.fkp'),int(x),int(y))
    _,blocked,_,chunks=terrain()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in cells and q not in blocked and (q[0]//32,q[1]//32) in chunks,q
    add(stamp)
    for y in [13,14]:
        assert cells[-49,y][:2]==('transport-belt',8)
        assert cells[-50,y][:2]==('inserter',4)
    assert cells[-52,14][2]=='copper-cable' and cells[-51,10][2]=='electronic-circuit'
    for x in [-52,-51]:
        assert cells[x,12][:2]==('inserter',8)
    assert cells[-53,15][2]=='copper-cable'
    assert cells[-53,16][:2]==('inserter',0)
    for x,y,d in [(-53,17,8),(-53,18,8),(-57,18,8),(-57,19,4),(-56,19,0),(-54,18,0)]:
        assert cells[x,y][:2]==('transport-belt',d),(x,y,cells[x,y])
    assert cells[-55,18][:2]==('long-handed-inserter',4)
    assert cells[-56,18][:2]==('inserter',8)
    assert cells[-56,17][0]=='storage-chest'
    assert 'recipe @4,-4 assembling-machine-1 small-electric-pole' in text and cells[3,-1][0]=='requester-chest'
    assert cells[3,-2][:2]==('inserter',8)
    for x,y in [(-53,19),(-52,16),(-57,16)]:
        assert cells[x,y][0]=='small-electric-pole'
    print('Checked copper, direct circuit feed, wire export, iron crossing, storage and pole input.')


if __name__=='__main__':
    cat=Catalog.load()
    site=compile_site(cat,False,NAME)
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text(),cat,site)
