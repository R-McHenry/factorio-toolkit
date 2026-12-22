"""A western steel branch and independent outlets for engines and research.

At 139m50 in kw_beyond140 all ten local engines had pipe and gears and
none had steel. Steel backed up in two places. The y77 return and western
stock held 288. The y43 machine branch held another 103 in transit.
The AM2/blank branch and the western roboport press keep their pickups.
Run python -B kw_motorsupply.py --check from ember with PYTHONPATH=C:/fk.
"""
from collections import Counter
from pathlib import Path
from math import dist
import re

from fk.api import Catalog,read_layout,read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site

LINE='kw_motorsupply'
SPLIT=LINE+'_split'
UPPER=(-88,-91,-93,-96,-98,-101,-103)
LOWER=(-76,-78,-81,-83,-86)
MARKER='  when built relaySteel and made steel-furnace >= 60'
ORDERS="""# The steel belt to the western port press has two pickups at its tip.
# Cross the ore and iron lines, then join the engine lift above the
# port splitter. Leave both western AM2 and chest pickups untouched.
[
  at 107m
  when done westPort and done steelLift
  motorSteelLine: paste kw_motorsupply.fkp @0,0 ghosts strict
  wire @-58,68 small-electric-pole @-55,68 small-electric-pole copper
  wire @-51,56 medium-electric-pole @-50,61 small-electric-pole copper
]
# Keep a direct engine route into the twelve blue machines. The other
# branch feeds the robot workshop. A full workshop releases the surplus.
[
  at 117m
  when built steelLift and free splitter >= 1 and free underground-belt >= 2 and have transport-belt >= 3
  motorWestCut: decon -20,12,-19,12
  motorEastCut: decon -15,12,-15,12
  when built motorWestCut and built motorEastCut
  motorQueue: paste kw_motorsupply_split.fkp @0,0 ghosts strict
]
"""


def upgrades():
    # Seven ovens feed the return before the other five add steel to stock.
    lines=['  # Advance the seven steel ovens upstream of the return pickup.',
           '  when built relaySteel and research advanced-material-processing and (time >= 118m or made steel-furnace >= 60)']
    for x in UPPER:
        lines += ['  when have steel-furnace >= 1',
                  f'  upgrade @{x},69 stone-furnace steel-furnace','  at +5s']
    lines.append('  when made steel-furnace >= 60')
    for x in LOWER:
        lines += ['  when have steel-furnace >= 1',
                  f'  upgrade @{x},69 stone-furnace steel-furnace','  at +5s']
    return '\n'.join(lines[:-1])


def integrated(text):
    if 'motorSteelLine: paste kw_motorsupply.fkp' in text:
        return text
    assert text.count(MARKER)==1
    a=text.index(MARKER)
    b=text.index('\n]',a)
    assert sorted(map(int,re.findall(r'upgrade @(-?\d+),69 stone-furnace steel-furnace',text[a:b])))==sorted(UPPER+LOWER)
    text=text[:a]+upgrades()+text[b:]
    i=text.rindex('\n)\nend ')
    return text[:i]+'\n'+ORDERS+text[i:]


def check(text,cat,stamps):
    text=integrated(text)
    assert integrated(text)==text
    p=parser.parse(text)
    parser.check(p)
    parser.check_names(p)
    direct='motorQueue: paste kw_blueboost.fkp' in text
    if direct:
        from kw_blueboost import ORDER
        assert ORDERS.split('# Keep a direct engine route')[0]+ORDER in text
        stamps={k:v for k,v in stamps.items() if k!=SPLIT}
    else:
        assert ORDERS in text
    assert upgrades() in text
    assert 'turn @-14,11 transport-belt N' in text
    assert 'westBlanks: paste kw_caseflow.fkp' in text
    cells={}
    def add(l,dx=0,dy=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            if -110<=x+dx<=65 and -16<=y+dy<=80:
                k=(e.name,l.dir(e)or 0,dict(e.attrs))
                for a,b in l.cells(cat,e):
                    cells[a+dx,b+dy]=k
    add(read_reading('history90_layout.json').layout)
    for stem,dx,dy,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text,re.M):
        if stem not in stamps and 'on platform' not in tail:
            add(read_layout(stem+'.fkp'),int(dx),int(dy))

    _,blocked,_,chunks=terrain()
    bill=Counter()
    for x in (() if direct else (-20,-19,-15)):
        assert cells.pop((x,12))[:2]==('transport-belt',4)
    for stamp in stamps.values():
        for e in stamp.entities.values():
            bill[e.name]+=1
            for q in stamp.cells(cat,e):
                assert q not in cells and q not in blocked and (q[0]//32,q[1]//32) in chunks,q
        add(stamp)

    N,E,S,W=0,4,8,12
    def entity(x,y,k,d):
        assert cells[x,y][:2]==(k,d),(x,y,cells[x,y])
    def belt(x,y,d):
        entity(x,y,'transport-belt',d)
    def row(a,b,y,d):
        for x in range(a,b+1):belt(x,y,d)
    def col(x,a,b,d):
        for y in range(a,b+1):belt(x,y,d)
    def tunnel(x,y,u,v,d):
        assert 1 < abs(x-u)+abs(y-v) <=5
        for i,j,k in [(x,y,'in'),(u,v,'out')]:
            entity(i,j,'underground-belt',d)
            assert cells[i,j][2]['ug']==k
        for n in range(1,abs(x-u)+abs(y-v)):
            q=x+(u>x)*n,y-(v<y)*n
            if q in cells:
                kind,ori,_=cells[q]
                assert kind!='underground-belt' or ori%8!=d%8,q
    # Preserve both the original port pickup and two feeds to the blank shop.
    for x in UPPER+LOWER:
        assert text.count(f'upgrade @{x},69 stone-furnace steel-furnace')==1
        assert cells[x,69][0]=='stone-furnace'
        entity(x,70,'inserter',N)
    row(-103,-88,71,E)
    entity(-88,72,'inserter',N)
    col(-88,73,76,S)
    row(-88,-57,77,E)
    col(-56,69,77,N)
    entity(-56,68,'inserter',S)
    assert cells[-56,66][2]['recipe']=='roboport'
    for x in (-44,-43):
        belt(x,45,E)
        entity(x,44,'inserter',S)
        belt(x,43,W)
    assert cells[-65,46][2]['recipe']=='steel-chest'
    # The long transfer drops onto the mouth of the northbound tunnel.
    entity(-55,69,'inserter',W)
    belt(-54,69,E)
    col(-53,64,69,N)
    row(-53,-52,63,E)
    # Stop at an empty cell. A north-facing belt would dump steel onto ore.
    belt(-51,63,E)
    if 'steelExport: paste kw_steelexport.fkp' in text:
        entity(-50,63,'inserter',W)
        assert cells[-49,63][0]=='storage-chest'
    else:
        assert (-50,63) not in cells
    belt(-51,62,W)
    entity(-51,61,'long-handed-inserter',S)
    tunnel(-51,59,-51,54,N)
    col(-51,45,53,N)
    row(-51,-46,44,E)
    tunnel(-45,44,-40,44,E)
    belt(-39,44,N)
    row(-39,-30,43,E)
    for a,b,arm in [((-58,68),(-55,68),(-55,69)),((-51,56),(-50,61),(-51,61))]:
        assert cells[a][0].endswith('electric-pole') and cells[b][0]=='small-electric-pole'
        assert dist(a,b)<7.5 and dist(b,arm)==1
    col(-29,39,44,N)
    belt(-29,38,W)
    entity(-29,36,'long-handed-inserter',S)
    col(-29,23,34,N)
    row(-43,-29,22,W)
    col(-44,20,22,N)
    row(-44,-15,19,E)
    # All ten existing machines keep their pipe/gear and steel arms.
    for x in range(-43,-15,3):
        assert cells[x,15][2]['recipe']=='engine-unit'
        entity(x,17,'inserter',S)
        entity(x+1,17,'long-handed-inserter',S)
        belt(x,18,W)
        entity(x,13,'inserter',S)
    if direct:
        row(-43,-15,12,E)
        for x in (-30,-24,-18):entity(x,13,'long-handed-inserter',S)
        row(-30,-21,11,E)
        row(-19,-18,11,W)
        belt(-20,11,N)
        belt(-20,10,E)
        entity(-18,10,'long-handed-inserter',W)
        assert cells[-16,10][0]=='passive-provider-chest'
    else:
        row(-43,-21,12,E)
        for y in (11,12):entity(-20,y,'splitter',E)
        row(-19,-18,11,E)
        belt(-17,11,S)
        row(-17,-16,12,E)
        entity(-16,11,'inserter',S)
        assert cells[-16,10][0]=='passive-provider-chest'
        tunnel(-19,12,-15,12,E)
    col(-14,11,12,N)
    belt(-14,10,E)
    for x in range(25,59,3):
        belt(x,-13,W)
        entity(x,-12,'inserter',N)
        assert cells[x,-10][2]['recipe']=='chemical-science-pack'
    print('Steel return, machine shop, engine lift and both engine outlets checked.',dict(bill))


if __name__=='__main__':
    cat=Catalog.load()
    sites={s:compile_site(cat,False,s)for s in (LINE,SPLIT)}
    for name in ('kilnway-open.plan','kilnway.plan'):
        print(name)
        check(Path(name).read_text(),cat,sites)
