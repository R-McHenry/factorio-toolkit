"""Give pipes a parallel iron feed ahead of the fast engine gear pickup.

At 123m50 in kw_bank124 all twelve blue machines lacked a full recipe.
Eleven held enough sulfur and red circuits but lacked engines. Five of
the first six engine machines held gears and steel but no pipes. At the
pipe machine 166 iron was outstanding, with 89 pipes at the underground
machine. The existing engine output is already connected to the labs.
"""
from pathlib import Path
import re
from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME = 'kw_bluerun'
STOCK = '  upgrade @-12,15 inserter fast-inserter\n'
ORDERS = """# Split iron ahead of the gear pickup. Both outlets of the existing
# north splitter still serve the pipe maker and the workshop.
[
  at 116m
  when built scienceIron and free splitter >= 1 and have transport-belt >= 3
  motorBranch: decon -5,21,-5,21
  when built motorBranch
  motorIron: paste kw_bluerun.fkp @0,0 ghosts strict
]
"""


def integrated(text):
    if 'motorIron: paste kw_bluerun.fkp' in text:
        return text
    assert text.count(STOCK)==1
    text=text.replace(STOCK,'  # Keep the engine outlet fast and the pipe stock outlet ordinary.\n')
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def check(text,cat,stamp):
    plan=integrated(text)
    assert integrated(plan)==plan and STOCK not in plan and ORDERS in plan
    node=parser.parse(plan)
    parser.check(node)
    parser.check_names(node)
    cells={}
    def add(l,dx=0,dy=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            if -46<=x+dx<=65 and -16<=y+dy<=24:
                for i,j in l.cells(cat,e):
                    cells[i+dx,j+dy]=e.name,l.dir(e) or 0,dict(e.attrs).get('recipe')
    add(read_reading('history90_layout.json').layout)
    for n,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if n!=NAME and 'on platform' not in tail:
            add(read_layout(n+'.fkp'),int(x),int(y))
    assert cells.pop((-5,21))[:2]==('transport-belt',12)
    _,blocked,_,chunks=terrain()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in cells and q not in blocked and (q[0]//32,q[1]//32) in chunks,q
    add(stamp)
    def belt(x,y,d):
        assert cells[x,y][:2]==('transport-belt',d),(x,y,cells[x,y])
    for x in (-3,-4,-6):
        belt(x,21,12)
    for y in (20,21):
        assert cells[-5,y][:2]==('splitter',12)
    for x in (-7,-6):
        for y in (18,19,20):
            belt(x,y,0)
        assert cells[x,17][:2]==('splitter',0)
        belt(x,16,0)
    for y,recipe in [(16,'pipe'),(20,'iron-gear-wheel')]:
        assert cells[-10,y][2]==recipe
        for x in (-8,-12):
            assert cells[x,y][:2]==('inserter',4)
            assert f'upgrade @{x},{y} inserter fast-inserter' in plan or (x,y)==(-12,20)
    for y in (16,17):
        belt(-13,y,8)
    for y in (19,20):
        belt(-13,y,0)
    for x in range(-43,-12):
        belt(x,18,12)
    for x in range(-43,-15,3):
        assert cells[x,15][2]=='engine-unit'
        assert cells[x,17][:2]==('inserter',8)
        assert cells[x+1,17][:2]==('long-handed-inserter',8)
        assert cells[x,13][:2]==('inserter',8)
        belt(x,12,4)
    assert 'turn @-14,11 transport-belt N' in plan
    for x in range(25,59,3):
        assert cells[x,-10][2]=='chemical-science-pack'
        belt(x,-13,12)
        assert cells[x,-12][:2]==('inserter',0)
        assert cells[x,-8][:2]==('inserter',0)
    print('Checked branch, paired press inputs, ten engine positions and twelve blue assemblers.')


if __name__=='__main__':
    cat=Catalog.load()
    stamp=compile_site(cat,False,NAME)
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text(),cat,stamp)
