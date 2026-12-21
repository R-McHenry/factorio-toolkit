"""One automatic furnace press off the stone-brick and steel lines.

The first stamp completes the seven-drill quarry with three short belts.
The next stamp takes surplus brick toward the furnace press. The remaining
rail and science feeds can follow on the same route. Run with --check or --plan in ember.
"""
from kw_shopreach import REACH
from collections import Counter
import json
import re
import sys
from math import dist
from pathlib import Path
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts
from kw_armwing import SHOP_PORT

EARLY='kw_firebox_brick'
TRANSFER='kw_firebox_transfer'
LATE='kw_firebox_tail'
PRESS='kw_firebox_press'
TIES=[((64,-14),(69,-18)),((87,72),(83,72)),((103,64),(106,67))]
STARTS=[(54,0),REACH,(127,88),SHOP_PORT]


def plan():
    return '''[
  when done nearStone
  quarryHead: paste kw_firebox_brick.fkp @0,0 ghosts strict
  wire @64,-14 small-electric-pole @69,-18 small-electric-pole copper
]
[
  when built eastpit and research fast-inserter and free fast-inserter >= 1
  upgrade @65,0 inserter fast-inserter
]
[
  # Keep the early brick stream local until the first steel furnaces and walls.
  when done quarryHead and built shopPort and research fast-inserter
  fireBrick: paste kw_firebox_transfer.fkp @0,0 ghosts strict
]
[
  when done fireBrick and done armWing and built busPort
  firePress: paste kw_firebox_press.fkp @0,0 ghosts strict
  wire @87,72 small-electric-pole @83,72 small-electric-pole copper
  wire @103,64 small-electric-pole @106,67 small-electric-pole copper
]
[
  when done fireBrick and done steelPort and research advanced-material-processing-2
  stoneLine: paste kw_firebox_tail.fkp @0,0 ghosts strict
]'''


def control(item,op,n):
    condition={'comparator':op,'constant':n,'first_signal':{'name':item,'type':'item'}}
    return " connect_to_logistic_network=true logistic_condition='"+json.dumps(condition,separators=(',',':'))+"'"


def build():
    early,bus,late=Parts(),Parts(),Parts()
    for line in Path('kw_quarryfeed.ent').read_text().splitlines():
        kind,pos,*_=line.split()
        x,y=map(int,pos.split(','))
        if x in (80,81) and y in (60,61,62):
            if y==60:(bus if x==80 else late).under(x,60,62)
            continue
        # Keep the three power poles together. They are also the ties for the
        # later rail drills. Both fast brick arms respect the starter reserve.
        feeder=(x==66 or x==68) and y<0 or kind=='small-electric-pole'
        brick=(y==10 and x<80) or (x==80 and 10<=y<=78)
        if kind=='fast-inserter':
            bus.lines.append(line+control('stone-brick','>',70))
        elif feeder:early.lines.append(line)
        elif brick:bus.lines.append(line)
        else:late.lines.append(line)
    early.save(EARLY)
    bus.save(TRANSFER)
    late.save(LATE)

    p=Parts()
    # A normal arm bounds the withdrawal from the 60/min steel belt.
    p.put('inserter',114,67,'N'+control('steel-plate','>',24))
    p.col(114,68,74)
    # Bridge the earlier (110,75) starter return, including its ghost.
    p.row(112,114,75,'W')
    p.put('underground-belt',111,75,'W ug=in')
    p.put('underground-belt',109,75,'W ug=out')
    p.row(102,108,75,'W')
    for a,b in ((101,97),(96,91)):
        p.put('underground-belt',a,75,'W ug=in')
        p.put('underground-belt',b,75,'W ug=out')
    p.row(87,90,75,'W')
    p.put('inserter',86,75,'E')
    for y in (74,75):p.put('long-handed-inserter',82,y,'W')
    p.put('assembling-machine-2',84,75,'recipe=steel-furnace')
    p.put('inserter',84,77,'N'+control('steel-furnace','<',54))
    p.put('storage-chest',84,78,'bar=2')
    for q in [(83,72),(83,77),(86,77),(106,67),(112,67)]:p.pole(*q)
    p.save(PRESS,'''module FurnacePress box (82,67) (114,78) {
  parts = Literal<file="kw_firebox_press.ent"> @(0,0)
  port steel: in steel-plate @(114,67,n)
  port brick: in stone-brick @(82,75,w)
}
site = FurnacePress @(0,0)
''')


def check():
    cat=Catalog.load()
    occupied={}
    lookup={}
    def collect(l,s,a=0,b=0):
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                occupied[x+a,y+b]=s
                lookup[x+a,y+b]=(e.name,l.dir(e) or 0,dict(e.attrs))
    collect(read_reading('history90_layout.json').layout,'bootstrap')
    text=Path('kilnway.plan').read_text()
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',text)):
        if stem in (EARLY,TRANSFER,LATE,PRESS,'kw_quarryfeed'):continue
        collect(read_layout(stem+'.fkp'),stem,int(a),int(b))
    for q in STARTS:assert lookup[q][0]=='roboport',q
    assert lookup[114,66][:2]==('transport-belt',4)
    assert all(lookup[x,8][:2]==('transport-belt',12) for x in (68,69))
    initial={q for q in ((64,-14),(69,7),(87,72),(103,64))}
    assert all(lookup[q][0]=='small-electric-pole' for q in initial)
    l=read_layout('kw_quarryfeed.fkp')
    original={(l.xy(e),e.name,l.dir(e) or 0,dict(e.attrs).get('ug')) for e in l.entities.values()}
    seen=set()
    poles=set()
    links=list(TIES)
    powered=[]
    total=Counter()
    reserve={}
    for stem in (EARLY,TRANSFER,PRESS,LATE):
        l=read_layout(stem+'.fkp')
        ports=STARTS+([(175,88)] if stem==LATE else [])
        for e in l.entities.values():
            q=l.xy(e)
            if stem!=PRESS:seen.add((q,e.name,l.dir(e) or 0,dict(e.attrs).get('ug')))
            if stem!=LATE:total[e.name]+=1
            for p in l.cells(cat,e):
                assert p not in occupied,(p,stem,occupied.get(p))
                assert any(max(abs(i-j) for i,j in zip(port,p))<55 for port in ports),p
            if 'logistic_condition' in dict(e.attrs) or e.name=='storage-chest':
                assert any(max(abs(i-j) for i,j in zip(port,q))<25 for port in ports),q
            if 'logistic_condition' in dict(e.attrs):
                c=dict(e.attrs)['logistic_condition']
                if isinstance(c,str):c=json.loads(c)
                reserve[q]=(c['first_signal']['name'],c['comparator'],c['constant'])
            if e.name=='small-electric-pole':poles.add(q)
            if 'inserter' in e.name or e.name in ('electric-mining-drill','assembling-machine-2'):
                powered.append((q,l.cells(cat,e)))
        links.extend((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper')
        collect(l,stem)
    for x in (80,81):
        for y in (60,61,62):original.remove(((x,y),'transport-belt',8,None))
        for y,end in [(60,'in'),(62,'out')]:original.add(((x,y),'underground-belt',8,end))
        assert occupied[x,61]=='kw_iron_return'
    assert seen==original,(seen-original,original-seen)
    assert reserve=={(68,9):('stone-brick','>',70),(69,9):('stone-brick','>',70),
                     (114,67):('steel-plate','>',24),(84,77):('steel-furnace','<',54)}
    live=initial.copy()
    for _ in links:
        for a,b in links:
            assert dist(a,b)<=7.5
            if a in live or b in live:live.update((a,b))
    assert poles<=live,poles-live
    for q,foot in powered:
        assert any(max(abs(i-x),abs(j-y))<=2 for i,j in live for x,y in foot),q

    def walk(q,end):
        path=set()
        while q!=end:
            assert q not in path,q
            path.add(q)
            kind,d,attrs=lookup[q]
            assert kind in ('underground-belt','transport-belt'),(q,kind)
            dx,dy=[(0,-1),(1,0),(0,1),(-1,0)][d//4]
            if attrs.get('ug')=='in':
                pairs=[(q[0]+i*dx,q[1]+i*dy) for i in range(2,6)]
                q=next(p for p in pairs if lookup.get(p,(None,None,{}))[:2]==(kind,d)
                       and lookup[p][2].get('ug')=='out')
            else:q=q[0]+dx,q[1]+dy
        return path|{end}
    brick=walk((68,10),(180,107))
    assert {(80,74),(80,75)}<=brick
    walk((72,-16),(180,106))
    walk((114,68),(87,75))
    assert lookup[84,75][2]['recipe']=='steel-furnace'
    for q,d in [((68,9),0),((69,9),0),((114,67),0),((82,74),12),((82,75),12),
                ((86,75),4),((84,77),0)]:assert lookup[q][1]==d,q
    assert lookup[84,78][0]=='storage-chest'
    print('Both original science belts preserved, press inputs, power, inventory and charge radius checked.')
    print('Early bill',total)
    print('192 furnace inputs',{i['name']:192*i['amount'] for i in cat.recipe('steel-furnace')['ingredients']})


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())
