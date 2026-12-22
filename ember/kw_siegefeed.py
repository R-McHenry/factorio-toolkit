"""Commission the two metal feeds before the eastern builds draw on the same stock.

At 117m55s in kw_directarms118 (30,28) and (27,52) were both ghosts,
as were both ends of the y52 underground. The magazine press had steel,
ammo and a request for 48 copper. The x28 drill feeder was already live.
"""
from pathlib import Path
import re
from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_siegefeed'
CORE='  primeCore: paste kw_techfeed_core.fkp @0,0 ghosts strict\n'
OLD='  when built drillCircuits and done primeCore and research fast-inserter and free fast-inserter >= 1'
NEW='  when time >= 106m and done primeCore and research fast-inserter and have fast-inserter >= 1'
ORDERS="""# Give the filter arms and the iron tunnel an early place in the build.
[
  at 92m05s
""" + CORE + """]
# Split the live drill feed before the gear and board shop. Jump across
# the board lane to the existing military iron belt. Release the full
# drill feed again after the first military research batch.
[
  at 96m35s
  when built pressFeed and built pitCrew and done studyBoost and free splitter >= 1 and have transport-belt >= 7
  siegeGap: decon 28,45,28,45
  when built siegeGap
  siegeFeed: paste kw_siegefeed.fkp @0,0 ghosts strict
  when built siegeFeed and made military-science-pack >= 108
  turn @29,44 long-handed-inserter N
]
# Cover the magazine press's initial copper order while the same export
# is filling the drill wire press.
[
  at 109m
  when finished @-44,28 >= 50 and made military-science-pack < 100
  carry copper-plate 50 out @-44,28
]
"""


def integrated(text):
    if 'siegeFeed: paste kw_siegefeed.fkp' in text:
        return text
    assert text.count(CORE)==text.count(OLD)==1
    text=text.replace(CORE,'').replace(OLD,NEW)
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def check(text,cat,stamp):
    plan=integrated(text)
    assert integrated(plan)==plan and plan.count(CORE)==1
    node=parser.parse(plan)
    parser.check(node)
    parser.check_names(node)
    cells={}
    def add(l,dx=0,dy=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            if 22<=x+dx<=52 and 11<=y+dy<=58:
                for i,j in l.cells(cat,e):
                    cells[i+dx,j+dy]=e.name,l.dir(e) or 0,dict(e.attrs)
    add(read_reading('history90_layout.json').layout)
    for n,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if n!=NAME and 'on platform' not in tail:
            add(read_layout(n+'.fkp'),int(x),int(y))
    assert cells.pop((28,45))[:2]==('transport-belt',0)
    _,blocked,_,chunks=terrain()
    for e in stamp.entities.values():
        for q in stamp.cells(cat,e):
            assert q not in cells and q not in blocked and (q[0]//32,q[1]//32) in chunks,q
    add(stamp)
    def belt(x,y,d):
        assert cells[x,y][:2]==('transport-belt',d),(x,y,cells[x,y])
    assert 'copper-plate' in cells[30,28][2]['filters']
    assert cells[30,28][:2]==('inserter',12)
    belt(29,28,4)
    for x in range(31,39):
        belt(x,28,4)
    assert cells[38,27][:2]==('inserter',8)
    for y in range(21,27):
        belt(38,y,0)
    assert cells[38,18][:2]==('long-handed-inserter',8)
    assert cells[27,54][:2]==('inserter',12)
    for y,t in [(54,'in'),(51,'out')]:
        assert cells[28,y][2]['ug']==t
    for y in range(46,51):
        belt(28,y,0)
    assert cells[27,45][:2]==cells[28,45][:2]==('splitter',0)
    belt(28,44,0)
    belt(27,44,0)
    assert cells[29,42][0]=='medium-electric-pole'
    assert cells[29,44][:2]==('long-handed-inserter',12)
    belt(30,44,8)
    for x in range(31,37):
        belt(x,44,4)
    for y in range(31,45):
        belt(37,y,0)
    assert cells[37,29][:2]==('long-handed-inserter',8)
    for y in range(22,28):
        belt(37,y,0)
    for x in (36,46):
        assert cells[x,18][:2]==('inserter',8)
    print('Verified iron split and transfer, both filtered supply lines and military pickups.')


if __name__=='__main__':
    cat=Catalog.load()
    stamp=compile_site(cat,False,NAME)
    for name in ('kilnway-open.plan','kilnway.plan'):
        print(name)
        check(Path(name).read_text(),cat,stamp)
