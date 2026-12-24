"""Northern red circuit bank and two-source processor extension.

Compile from ember with PYTHONPATH=C:/fk. The two source variants take the
place of the original sb_surplus and kw_chipacid orders before placement.
"""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import json
import re
import sys
from fk.api import Catalog, read_layout
from spine_build import Parts

SPARE, ACID, RED, BLUE = ['kw_chip12_'+k for k in ('spare','acid','red','blue')]
SOURCES = {'sb_surplus':SPARE, 'kw_chipacid':ACID}
BELT,UG,SPLIT = 'transport-belt','underground-belt','splitter'
F,I,L = 'fast-inserter','inserter','long-handed-inserter'
A,P = 'assembling-machine-2','small-electric-pole'
GREEN,ADV,UNIT,CABLE = 'electronic-circuit','advanced-circuit','processing-unit','copper-cable'
CU,PLASTIC = 'copper-plate','plastic-bar'
STEP = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def build():
    # Keep the original southern mall feed. The second output crosses
    # both mall belts and the old red drop before turning north.
    p=Parts()
    source=Path('sb_surplus.ent').read_text()
    assert source.count('transport-belt 260,52 E')==1
    p.lines=source.replace('transport-belt 260,52 E','splitter 260,52 E').splitlines()
    p.save(SPARE)
    # The lower AM2s need surface acid. Retain the first tunnel and
    # replace both buried segments after its outlet with ordinary pipe.
    p=Parts()
    p.lines=Path('kw_chipacid.ent').read_text().splitlines()
    assert p.lines[-4:]==['pipe-to-ground 273,'+a for a in ('54 N','61 S','62 N','68 S')]
    p.lines=p.lines[:-4]
    for y in range(54,69):p.put('pipe',273,y)
    p.save(ACID)

    # Relative to the bottom left copper pickup at 238,24. The two
    # incoming circuit ingredients extend the two existing north belts.
    r=Parts()
    def put(n,x,y,d=''):r.put(n,x-238,y-24,d)
    def row(a,b,y,d='E'):r.row(a-238,b-238,y-24,d)
    def col(x,a,b,d='N'):r.col(x-238,a-24,b-24,d)
    def tunnel(x1,y1,x2,y2,d):
        put(UG,x1,y1,d+' ug=in')
        put(UG,x2,y2,d+' ug=out')

    for x in (238,239,240):put(F,x,24,'S')
    row(238,252,23)
    tunnel(253,23,256,23,'E')
    row(257,262,23)
    put(BELT,263,23,'N')
    for y in range(22,-14,-6):tunnel(263,y,263,y-5,'N')
    col(263,-15,-14)
    row(258,263,-16,'W')
    put(BELT,257,-16,'N')
    row(256,257,-17,'W')
    put(BELT,255,-17,'S')
    put(SPLIT,254,-16,'S')
    for x in (254,255):col(x,-15,-11,'S')

    # The old y26 power pole and cable machine stay in place.
    for x,y,end in ((237,26,254),(238,27,255)):
        col(x,y+1,y+4)
        put(BELT,x,y,'E')
        tunnel(x+1,y,x+6,y,'E')
        row(x+7,end-1,y)
        col(end,-8,y)

    # Two reflected stacks. Ten reds per side consume 300 cable/min,
    # with two 180/min wire machines on each side and direct plate feed.
    for x,s,d,back in ((251,-1,'E','W'),(258,1,'W','E')):
        arm,outer=x+2*s,x+4*s
        inner=x-2*s
        for y in (-14,-11):
            put(A,x,y,'recipe='+CABLE)
            put(F,inner,y,d)
            for j in (y-1,y):put(F,arm,j,d)
            for i in (inner,arm):put(P,i,y+1)
        col(x+3*s,-15,20,'S')
        for y in range(-7,21,3):
            put(A,x,y,'recipe='+ADV)
            put(I,inner,y,d)
            put(L,inner,y-1,d)
            put(F,arm,y,back)
            put(L,arm,y-1,d)
            for i in (inner,arm):put(P,i,y+1)
        col(outer,-11,19)
        tunnel(outer,-12,outer,-17,'N')
    row(247,265,-18)
    # The new machines consume reds first, the rest join the previous
    # red feed at its final turn into the southern processor bank.
    put(BELT,266,-18,'S')
    for y in range(-17,13,6):tunnel(266,y,266,y+5,'S')
    col(266,13,41,'S')
    tunnel(266,42,266,47,'S')
    col(266,48,49,'S')
    put(P,248,28)
    put(P,264,15)
    r.save(RED,'''module RedBank box (-1,-42) (28,25) {
  line = Literal<file="kw_chip12_red.ent"> @(0,0)
  port copper: in copper-plate @(0,0,s)
  port green: in electronic-circuit @(-1,6,s)
  port resin: in plastic-bar @(0,7,s)
  port surplus: out advanced-circuit @(28,25,s)
}
north = RedBank @(238,24)
''')

    # Processing units sit on the same centerline as the six originals.
    # One full green belt for the north ten, the original for the south nine.
    b=Parts()
    def put(n,x,y,d=''):b.put(n,x-270,y-14,d)
    put(BELT,261,51,'E')
    put(UG,262,51,'E ug=in')
    put(UG,267,51,'E ug=out')
    put(BELT,268,51,'N')
    put(BELT,268,50,'W')
    b.col(-3,0,36,'N')
    b.col(4,1,52,'S')
    # Pass under the uranium acid pump before merging with the south output.
    put(UG,274,67,'S ug=in')
    put(UG,274,71,'S ug=out')
    for y in range(14,44):put('pipe',273,y)
    for y in [*range(14,42,3),57,60,63]:
        put(A,270,y,'E recipe='+UNIT)
        put('pipe',272,y)
        put(F,268,y,'W')
        put(L,268,y-1,'W')
        put(L,272,y+1,'W')
        put(P,268,y+1)
        put(P,272,y-1)
    for y in (46,51):put(P,272,y)
    put(P,272,66)
    b.save(BLUE,'''module ProcessorBank box (-9,-1) (4,57) {
  line = Literal<file="kw_chip12_blue.ent"> @(0,0)
  port green: in electronic-circuit @(-9,37,w)
  port red: in advanced-circuit @(-2,-1,w)
  port acid: in sulfuric-acid @(3,29,s)
  port units: out processing-unit @(4,57,s)
}
processors = ProcessorBank @(270,14)
''')


def orders():
    return """[
  # Extend both northern red inputs before placing the processor banks.
  when done redWorks
  extraRed: paste kw_chip12_red.fkp @0,0 ghosts strict
  wire @243,29 small-electric-pole @248,28 small-electric-pole copper
]
[
  when done extraRed and done spareGreens and done processors
  extraBlue: paste kw_chip12_blue.fkp @0,0 ghosts strict
  wire @264,15 small-electric-pole @268,15 small-electric-pole copper
  wire @272,66 small-electric-pole @272,70 small-electric-pole copper
]
[
  when built processors
  upgrade @274,94 inserter fast-inserter
]
[
  when built goldSupply
  upgrade @274,96 inserter fast-inserter
]"""


def check():
    from kw_leach import LINE,MINE
    cat=Catalog.load()
    plan=Path('kilnway.plan').read_text()
    if 'paste '+RED+'.fkp' in plan:
        if 'paste kw_ore_service.fkp' in plan:
            from kw_ore_start import partition
            partition()
            # The acid inlet and poles ship with the first bank. Prove
            # the installed split, then check the reunited processor rows.
            expected=orders().replace('  wire @243,29',
                '  oreService: paste kw_ore_service.fkp @0,0 ghosts strict\n'
                '  chipAcid: paste kw_chip12_acid.fkp @0,0 ghosts strict\n'
                '  wire @264,15 small-electric-pole @268,15 small-electric-pole copper\n'
                '  wire @243,29')
            expected=expected.replace('  extraBlue: paste kw_chip12_blue.fkp @0,0 ghosts strict\n'
                '  wire @264,15 small-electric-pole @268,15 small-electric-pole copper\n'
                '  wire @272,66 small-electric-pole @272,70 small-electric-pole copper',
                '  extraBlue: paste kw_blue_assembly.fkp @0,0 ghosts strict')
            assert expected in plan and plan.count('paste kw_chip_assembly.fkp ')==1
            plan=plan.replace('kw_blue_assembly.fkp',BLUE+'.fkp').replace(
                'kw_chip_assembly.fkp','kw_processors.fkp').replace(
                '  oreService: paste kw_ore_service.fkp @0,0 ghosts strict\n','')
        else:
            assert orders() in plan
        for src,dst in SOURCES.items():
            assert dst+'.fkp' in plan and 'paste '+src+'.fkp' not in plan
    else:
        plan+=orders()
        for src,dst in SOURCES.items():plan=plan.replace(src+'.fkp',dst+'.fkp')
    own={RED,BLUE,SPARE,ACID}
    grid={}
    ports=[]
    modules={}
    for name,a,b in sorted(set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan))):
        l=read_layout(name+'.fkp')
        modules[name]=l
        for e in l.entities.values():
            x,y=l.xy(e)
            center=x+int(a),y+int(b)
            if e.name=='roboport':ports.append(center)
            for i,j in l.cells(cat,e):
                q=i+int(a),j+int(b)
                if q in grid:assert not own&{name,grid[q][3]},(name,q,grid[q])
                grid[q]=(e.name,l.dir(e) or 0,dict(e.attrs),name,center)
    with Path('../.game/ember/plays/kw_switch124.jsonl').open() as stream:
        base=[json.loads(line) for line in stream if 'kw_range.lua' in line and 'hostiles' in line][-1]
    survey=json.loads(base['changed']['lines'][0])
    wet=set(map(tuple,survey['wet']))
    for (x,y),(_,_,_,m,_) in grid.items():
        if m not in own:continue
        assert (x,y) not in wet and not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in survey['cliffs'])
        assert any(-55<=x-i<55 and -55<=y-j<55 for i,j in ports),(x,y)
    live={(243,29),(239,26),(272,70)}
    wires=[((243,29),(248,28)),((264,15),(268,15)),((272,66),(272,70))]
    for name in (RED,BLUE):
        l=modules[name]
        wires.extend((l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper')
    for _ in wires:
        for a,b in wires:
            assert grid[a][0]==grid[b][0]==P and dist(a,b)<=7.5
            if a in live or b in live:live.update((a,b))
    # Trace every transport line, including all cross-module undergrounds.
    items={}
    def walk(start,finish,item):
        q=start
        visited=set()
        while True:
            assert q not in visited,(q,finish)
            visited.add(q)
            n,d,attrs,_,_=grid[q]
            assert n in (UG,BELT,SPLIT) and items.setdefault(q,item)==item,(q,n,item)
            if q==finish:return
            x,y=q
            dx,dy=STEP[d]
            if attrs.get('ug')=='in':
                for steps in range(1,6):
                    t=(x+dx*steps,y+dy*steps)
                    z=grid.get(t)
                    if z and z[:2]==(UG,d) and z[2].get('ug')=='out':break
                else:raise ValueError(('unpaired',q))
                q=t
            else:q=x+dx,y+dy
    walk((237,25),(241,25),CU)
    walk((238,23),(255,-16),CU)
    for x in (254,255):walk((x,-16),(x,-11),CU)
    walk((237,31),(254,-8),GREEN)
    walk((238,32),(255,-8),PLASTIC)
    for x in (248,261):walk((x,-15),(x,20),CABLE)
    for x in (247,262):walk((x,19),(266,91),ADV)
    walk((259,52),(263,52),GREEN)
    walk((260,51),(267,14),GREEN)
    walk((264,55),(267,91),GREEN)
    walk((274,15),(274,93),UNIT)
    assert grid[274,94][:2]==grid[274,96][:2]==(I,0)
    assert grid[274,95][0]=='storage-chest'
    pickup=defaultdict(set)
    output=set()
    for (x,y),(n,d,attrs,m,c) in grid.items():
        if m not in (RED,BLUE,'kw_processors'):continue
        if n==P and m in own:assert c in live,c
        if n in (A,I,F,L) and m in own:
            assert min(max(abs(x-i),abs(y-j)) for i,j in live)<=2,(n,c)
        if n not in (I,L,F) or c==(274,94):continue
        dx,dy=STEP[d]
        a=2 if n==L else 1
        src,dst=(x+dx*a,y+dy*a),(x-dx*a,y-dy*a)
        if grid[src][0]==A:
            assert grid[src][2]['recipe']==items[dst],(c,src,dst)
            output.add(grid[src][4])
        elif grid[dst][0]==A:
            pickup[grid[dst][4]].add(items[src])
        else:assert items[src]==items[dst]==CU
    assert set(pickup)==output
    for q,got in pickup.items():
        need={i['name'] for i in cat.recipe(grid[q][2]['recipe'])['ingredients'] if i['type']=='item'}
        assert got==need,(q,got,need)
    assert Counter(grid[q][2]['recipe'] for q in pickup)=={CABLE:4,ADV:20,UNIT:19}
    buried,contacts,links={},{},defaultdict(set)
    for name in ('kw_framefeed','kw_air12_feed','kw_air12',ACID,'kw_processors',BLUE,'kw_propellant',LINE,MINE):
        if name not in modules:continue
        lay=modules[name]
        for e in lay.entities.values():
            q=lay.xy(e)
            for box in cat.fluid_boxes(e.name,q,lay.dir(e),recipe=dict(e.attrs).get('recipe'),
                                       resource='uranium-ore' if e.name=='electric-mining-drill' else None):
                for c in box.conns:
                    if c.type=='underground':buried[c.tile,c.dir]=((q,box.box),c.reach)
                    elif c.target:contacts[c.tile,c.target]=(q,box.box)
    for (a,b),v in contacts.items():
        if (b,a) in contacts:links[v].add(contacts[b,a])
    for ((x,y),d),(src,n) in buried.items():
        dx,dy=STEP[d]
        for steps in range(1,n+1):
            partner=buried.get(((x+steps*dx,y+steps*dy),(d+8)%16))
            if partner:
                links[src].add(partner[0])
                break
    reached=set()
    todo=[contacts[(2,-23),(2,-22)]]
    while todo:
        q=todo.pop()
        if q in reached:continue
        reached.add(q)
        todo.extend(links[q])
    for q in pickup:
        if q[0]==270:assert (q,1) in reached,q
    assert ((274,69),1) in reached and ((274,69),2) not in reached
    assert all(q[0]!=285 for q,_ in reached)
    print('19 processors, 20 extra reds. Belt transfers, arm reach, pipe and power continuity checked.')
    print(Counter(e.name for k in (BLUE,RED) for e in modules[k].entities.values()))


if __name__=='__main__':
    if '--build' in sys.argv:build()
    if '--plan' in sys.argv:print(orders())
    else:check()
