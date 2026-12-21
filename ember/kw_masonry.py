"""West stone, automated brick smelting and two ties into the production belts.

Run python -B kw_masonry.py --plan in ember with PYTHONPATH=C:/fk.
Use --check to check the existing FK stamps without regenerating.
The scout route to the western seam is an upstream plan prerequisite.
"""
from collections import Counter
from pathlib import Path
from math import dist, floor, ceil
import json
import re
import sys
from fk.api import Catalog,read_layout,read_reading
from spine_build import Parts
from kw_basin import trunk
from kw_eastmill import STEP

ROOT=(25,-173)
PORTS=[(-28,-174),(-78,-174),(-128,-174),(-178,-174),(-223,-194)]
POLES=[[(x,-177) for x in range(a,b-1,-7)] for a,b in
       [(19,-30),(-37,-79),(-86,-128),(-135,-177),(-184,-226)]]
POLES[-1]+=[(-226,-184),(-226,-191)]
POSTS=['kw_masonry_post'+str(i) for i in range(1,6)]
WAVE='kw_masonry_wave'
PIT='kw_masonry_pit'
WEST='kw_masonry_west'
EAST='kw_masonry_east'
SOUTH='kw_masonry_south'
KILN='kw_masonry_kiln'
ROWS=[(-238,-222,3),(-244,-214,7),(-241,-206,5)]
TIES={stem:[(POLES[i-1][-1] if i else ROOT,POLES[i][0])] for i,stem in enumerate(POSTS)}
TIES[PIT]=[((-226,-191),(-226,-197))]
TIES[KILN]=[((73,-13),(75,-15)),((85,21),(85,24))]


def plan():
    lines=[]
    def track(label,stem,when):
        lines.extend(['[','  when '+when,f'  {label}: paste {stem}.fkp @0,0 ghosts strict'])
        for u,v in TIES.get(stem,[]):
            lines.append('  wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*u,*v))
        lines.append(']')
    for i,s in enumerate(POSTS):
        track('masonPost'+str(i+1),s,'done masonPost'+str(i) if i else 'done n3')
    lines.extend(['[','  when built masonPost5 and free land-mine >= 50 and (robots construction idle >= 50 or free land-mine >= 110)',
                  '  masonWave: paste kw_masonry_wave.fkp @0,0 ghosts',']'])
    track('masonPit',PIT,'done masonPost5')
    track('masonWest',WEST,'done masonPost5')
    track('masonEast',EAST,'done masonPost2')
    track('masonSouth',SOUTH,'done n3 and done fireBrick')
    track('masonKiln',KILN,'done stoneLine and done fireBrick and done masonSouth')
    return '\n'.join(lines)


def terrain():
    m=json.loads(Path('kw_masonry_survey.json').read_text())
    stone={(x,y):n for x,y,n in m['stone']}
    blocked={(x,y) for a,y,b in m['water'] for x in range(a,b+1)}
    for x,y,r,b in m['cliffs']:
        blocked.update((i,j) for i in range(floor(x),ceil(r)) for j in range(floor(y),ceil(b)))
    nests={(x,y) for x,y,k in m['nests'] if -252<x<-230 and -161<y<-140}
    return stone,blocked,nests,set(map(tuple,m['chunks']))


def wave():
    _,blocked,nests,_=terrain()
    assert len(nests)==2
    used=set()
    for i in range(25):
        for x,y in sorted(nests):
            choices=[(x+u,y+v) for u in range(-5,6) for v in range(-5,6)]
            q=min((q for q in choices if q not in used and q not in blocked
                   and all(max(abs(q[0]-a),abs(q[1]-b))>=3 for a,b in nests)),
                  key=lambda p:(dist(p,(x,y)),p))
            used.add(q)
            yield q


def pit():
    p=Parts()
    for x,y,n in ROWS:
        for i in range(x,x+3*n,3):
            p.put('electric-mining-drill',i,y-2,'S')
            p.put('electric-mining-drill',i,y+2,'N')
    p.row(-238,-224,-222)
    p.col(-223,-222,-216)
    p.row(-223,-223,-215)
    p.row(-244,-223,-214)
    p.put('splitter',-222,-214,'E')
    p.row(-221,-221,-214)
    p.col(-220,-214,-208)
    p.row(-220,-220,-207)
    p.row(-241,-220,-206)
    p.put('splitter',-219,-206,'E')
    p.col(-218,-206,-206)
    for y in (-218,-210,-202):
        for x in range(-243,-224,6):p.pole(x,y)
    for q in [(-226,-197),(-245,-206),(-246,-214),(-240,-222),(-237,-226),(-231,-226)]:
        p.pole(*q)
    p.save(PIT,'''module WestQuarry box (-246,-226) (-218,-197) {
  drills = Literal<file="kw_masonry_pit.ent"> @(0,0)
  port ore: out stone @(-218,-206,s)
}
site = WestQuarry @(0,0)
''')


def mill():
    p=Parts()
    # The new trunk splits between the rail line and a double-lane stone belt.
    # The existing four raw drills and five brick drills keep their own lines.
    p.put('splitter',74,-21,'S')
    p.col(74,-20,-2)
    p.col(75,-20,-20)
    p.row(75,93,-19)
    p.col(94,-19,-19)
    # Coal on the second belt, kept separate even at both end turns.
    p.put('inserter',84,25,'S')
    p.pole(85,24)
    p.col(84,-5,24,'N')
    p.row(84,94,-6)
    p.col(95,-13,-6,'N')
    p.put('underground-belt',95,-14,'N ug=in')
    p.put('underground-belt',95,-19,'N ug=out')
    p.row(77,95,-20,'W')
    p.col(76,-20,-20,'N')
    for x in range(75,96,5):
        p.pole(x,-18)
        p.pole(x,-15)
    for x in (77,79,82,84,87,89,92,94):
        p.put('steel-furnace',x,-16)
        p.put('fast-inserter',x,-18,'N')
        p.put('long-handed-inserter',x-1,-18,'N')
        p.put('inserter',x,-15,'N')
    p.row(76,94,-14,'W')
    p.col(75,-14,-3)
    p.under(75,-2,0)
    p.row(75,78,1)
    p.col(79,1,9)
    p.save(KILN,'''module BrickWorks box (74,-21) (95,25) {
  lines = Literal<file="kw_masonry_kiln.ent"> @(0,0)
  port stone: in stone @(74,-21,n)
  port fuel: in coal @(84,25,s)
  port raw: out stone @(74,-2,s)
  port brick: out stone-brick @(79,9,s)
}
site = BrickWorks @(0,0)
''')


def build():
    for stem,port,poles in zip(POSTS,PORTS,POLES):
        p=Parts()
        for q in poles:p.pole(*q)
        p.put('roboport',*port)
        p.save(stem)
    p=Parts()
    for q in wave():p.put('land-mine',*q)
    p.save(WAVE)
    pit()
    p=Parts()
    p.col(-218,-205,-167)
    p.row(-218,-79,-166)
    p.save(WEST)
    p=Parts()
    p.row(-78,73,-166)
    p.save(EAST)
    p=Parts()
    p.col(74,-166,-161)
    trunk(p,74,-160,'S',138)
    p.col(74,-22,-22)
    p.save(SOUTH)
    mill()


def budget(cat,total):
    # Normal quality, one second per raw stone, no mining productivity.
    # This compares sustained rates after filling, with both sides drawing.
    pack=cat.recipe('production-science-pack')
    cycles=12*60*cat.entity('assembling-machine-2')['crafting_speed']/pack['energy']
    def amount(recipe,item):
        return next(i['amount'] for i in cat.recipe(recipe)['ingredients'] if i['name']==item)
    raw=cycles*amount('production-science-pack','rail')*amount('rail','stone')/cat.recipe('rail')['products'][0]['amount']
    brick=cycles*amount('production-science-pack','electric-furnace')*amount('electric-furnace','stone-brick')
    drill=cat.entity('electric-mining-drill')['mining_speed']*60
    belt=cat.entity('transport-belt')['belt_speed']*8*60*60
    ore=min(drill*total['electric-mining-drill'],belt)
    new=total['steel-furnace']*60*cat.entity('steel-furnace')['crafting_speed']/cat.recipe('stone-brick')['energy']
    old=4*60*cat.entity('stone-furnace')['crafting_speed']/cat.recipe('stone-brick')['energy']
    fuel=total['steel-furnace']*cat.entity('steel-furnace')['energy']['usage_w']*60/4_000_000
    assert ore>=raw-4*drill+new*amount('stone-brick','stone')
    assert old*amount('stone-brick','stone')<=5*drill
    assert new>brick and max(raw,new+old)<belt/2
    print('Per minute at full pack duty: %.2f stone / %.2f bricks, %.1f extra coal at full fire.'%(raw,brick,fuel))
    print('Maximum spare bricks for construction: %.2f/min, assuming all four starter kilns run.'%(new+old-brick))


def check():
    cat=Catalog.load()
    stone,blocked,nests,chunks=terrain()
    occupied={}
    belts={}
    live={ROOT,(73,-13),(85,21)}
    relays={(22,-72),(22,-121),(22,-170),(54,0)}
    def collect(l,s,a=0,b=0):
        for e in l.entities.values():
            for x,y in l.cells(cat,e):
                q=x+a,y+b
                occupied[q]=s
                if e.name in ('transport-belt','underground-belt','splitter'):
                    belts[q]=e.name,l.dir(e) or 0,dict(e.attrs).get('ug')
    collect(read_reading('history90_layout.json').layout,'starter')
    text=Path('kilnway.plan').read_text()
    for stem,a,b in set(re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',text)):
        if stem.startswith('kw_masonry_'):continue
        collect(read_layout(stem+'.fkp'),stem,int(a),int(b))
    assert occupied[ROOT]=='reachn3'
    assert occupied[73,-13]=='kw_firebox_brick' and occupied[85,21]=='kw_firstmill_reach'
    head = 'kw_headwater_iron' if 'kw_headwater_iron.fkp' in text else 'kw_firsthead'
    assert occupied[84,26]==head
    assert belts[84,26][:2]==('transport-belt',4)
    if head=='kw_headwater_iron':
        # The fuel belt continues between the brick and iron pickups.
        assert occupied[84,27]==head and belts[84,28][:2]==('transport-belt',8)
    total=Counter()
    drills={}
    covered=set()
    def distance(p,q):return max(abs(i-j) for i,j in zip(p,q))
    for stem in (*POSTS,WAVE,PIT,WEST,EAST,SOUTH,KILN):
        l=read_layout(stem+'.fkp')
        poles=set()
        check_power=[]
        port=None
        for e in l.entities.values():
            q=x,y=l.xy(e)
            total[e.name]+=1
            for tile in l.cells(cat,e):
                assert tile not in occupied,(tile,stem,occupied.get(tile))
                assert tile not in blocked and (tile[0]//32,tile[1]//32) in chunks,('terrain',stem,tile)
                assert min(distance(tile,r) for r in relays)<55,('reach',stem,tile)
            if e.name=='small-electric-pole':poles.add(q)
            if e.name=='roboport':port=q
            if e.name=='electric-mining-drill':
                drill={(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3) if (i,j) in stone}
                assert sum(stone[p] for p in drill)>9000,q
                covered|=drill
                drills[q]=l.dir(e) or 0
            if 'inserter' in e.name or e.name in ('roboport','electric-mining-drill'):
                check_power.append((q,l.cells(cat,e)))
        if port:
            assert min(distance(port,r) for r in relays)<=50
            relays.add(port)
        links=[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.colour=='copper']+TIES.get(stem,[])
        for _ in links:
            for a,b in links:
                assert dist(a,b)<=7.5,(a,b)
                if a in live or b in live:live.update((a,b))
        assert poles<=live,poles-live
        for q,foot in check_power:
            assert any(distance(p,t)<=2 for p in live for t in foot),('power',q)
        collect(l,stem)
        print(stem,len(l.entities))
    for q in nests:
        assert min(distance(q,p) for p in wave())>=3
        assert sum(dist(q,p)<=5 for p in wave())>=25
    assert set(POLES[-1])<=live and total['land-mine']==50
    assert total['steel-furnace']==8
    assert Counter(drills.values())=={0:15,8:15}
    def walk(q,end):
        visited=set()
        while q!=end:
            assert q in belts and q not in visited,(q,end)
            visited.add(q)
            x,y=q
            kind,d,ug=belts[q]
            if kind=='splitter':
                assert x in (-222,-219)
                q=(-221,-214) if x==-222 else (-218,-206)
                continue
            dx,dy=STEP[d]
            if ug=='in':
                choices=((x+dx*i,y+dy*i) for i in range(2,6))
                peer=next((p for p in choices if belts.get(p)==(kind,d,'out')),None)
                assert peer,q
                q=peer
            else:q=x+dx,y+dy
        return visited|{end}
    for (x,y),d in drills.items():walk((x,y+2*STEP[d][1]),(74,-21))
    assert belts[74,-21]==belts[75,-21]==('splitter',8,None)
    walk((74,-20),(247,115))
    rock=walk((75,-20),(94,-19))
    coal=walk((84,24),(76,-20))
    brick=walk((94,-14),(249,107))
    for x in (77,79,82,84,87,89,92,94):
        assert (x,-19) in rock and (x-1,-20) in coal and (x,-14) in brick
    assert (79,10) in brick and (74,-1) in walk((72,-16),(247,115))
    print('Connected relays, protected mines, fuel and both production inlets checked.')
    print('Stone',sum(stone[q] for q in covered),'under',len(drills),'drills.')
    print('Total equipment',total)
    budget(cat,total)
    print('Nominal 900 new stone/min plus 120 rail and 150 kiln. 300+75 bricks/min.')


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
    if '--plan' in sys.argv:print(plan())
