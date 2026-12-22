"""Belt-fed military science. The local shop uses four direct transfers.

Run python -B kw_mineunlock.py from ember with PYTHONPATH=C:/fk.
Pass --build to refresh the issued FK net records. Pass --evidence to verify the field observations in the two saved logs.
integrated(plan, early_mines=True) queues land mines ahead of logistic robotics.
"""
from collections import Counter, defaultdict
from math import ceil, dist
from pathlib import Path
import json
import re
import sys

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser
from kw_masonry import terrain
from kw_westbelts import compile_site, DIRECTIONS

STEMS = ['kw_mineunlock_'+part for part in ('start','wall','arms','direct','supply')]
OUTPUT = (43,19)
PICKUP = (11,-1)
PACK = 'military-science-pack'
ORDERS = """# Direct transfers for the first land-mine research and a separate wall press.
[
  at 91m15s
  grayHandling: paste kw_mineunlock_arms.fkp @0,0 ghosts strict
  grayTransfers: paste kw_mineunlock_direct.fkp @0,0 ghosts strict
  wire @43,4 small-electric-pole @41,11 small-electric-pole copper
]
[
  at 92m20s
  gray: paste kw_mineunlock_start.fkp @0,0 ghosts strict
  when research military-2 and built gray
  recipe @35,16 assembling-machine-1 firearm-magazine
  recipe @39,16 assembling-machine-1 piercing-rounds-magazine
  recipe @47,16 assembling-machine-1 grenade
  carry steel-plate 32 in @39,16
  carry copper-plate 50 in @39,16
  carry iron-plate 80 in @35,16
  carry iron-plate 60 in @47,16
  carry coal 40 in @47,16
]
[
  at 90m55s
  grayWall: paste kw_mineunlock_wall.fkp @0,0 ghosts strict
  when research stone-wall and built grayWall
  wallRecipe: recipe @43,12 assembling-machine-1 stone-wall
  carry stone-brick 100 in @43,12
]
# Tap both brick outputs below the quarry. The west end feeds the wall
# press directly, leaving the line to the starter storage bin intact.
[
  at 101m
  when done grayHandling and done eastpit and (research stone-wall or made steel-furnace >= 4 or time >= 111m)
  wallFeed: paste kw_wallfeed.fkp @0,0 ghosts strict
  wire @41,11 small-electric-pole @45,11 small-electric-pole copper
  wire @69,7 small-electric-pole @67,9 small-electric-pole copper
]
# One starter stack, then at most five refills if brick delivery slows.
# The running belt alone can supply the wall press after construction.
[
  when done wallRecipe and finished @43,12 >= 10 and flow stone-wall < 6/min and made military-science-pack < 100
  carry stone-brick 100 in @43,12
  at +80s
  when finished @43,12 >= 30 and flow stone-wall < 6/min and made military-science-pack < 100
  carry stone-brick 100 in @43,12
  at +80s
  when finished @43,12 >= 50 and flow stone-wall < 6/min and made military-science-pack < 100
  carry stone-brick 100 in @43,12
  at +80s
  when finished @43,12 >= 70 and flow stone-wall < 6/min and made military-science-pack < 100
  carry stone-brick 100 in @43,12
  at +80s
  when finished @43,12 >= 90 and flow stone-wall < 6/min and made military-science-pack < 100
  carry stone-brick 100 in @43,12
]
[
  when research military-science-pack and built gray
  recipe @43,16 assembling-machine-1 military-science-pack
  request @11,-1 requester-chest military-science-pack=20 chemical-science-pack=100 automation-science-pack=40 logistic-science-pack=40
]
# Run the entire chain on basic machines. Improve its two slowest steps
# once the first packs prove all five recipes are running.
[
  when made military-science-pack >= 2 and have assembling-machine-2 >= 2
  upgrade @43,16 assembling-machine-1 assembling-machine-2
  upgrade @47,16 assembling-machine-1 assembling-machine-2
]
# Ship directly while the output arm or storage chest is outstanding.
on grayPickup repeat 25s when time < 158m and made military-science-pack < 116 and finished @43,16 >= 2 do carry military-science-pack 6 out @43,16
"""

FEEDS = """# Bridge the live copper belt with a long arm. The wall press sits north
# of the pack press, leaving an uninterrupted iron belt below the machines.
[
  at 96m05s
  when done primeCore and done grayHandling
  studyBoost: paste kw_mineunlock_supply.fkp @0,0 ghosts strict
  wire @37,15 small-electric-pole @37,18 small-electric-pole copper
  wire @49,15 small-electric-pole @47,18 small-electric-pole copper
  when built studyBoost and made military-science-pack >= 108
  turn @39,45 inserter E
  turn @38,27 inserter E
]
"""


def integrated(plan, early_mines=True):
    if 'kw_mineunlock_start.fkp' not in plan:
        for marker,replacement in [('# One land-mine unlock.',ORDERS),
                                   ('# Borrow iron and copper from the two eastward belts',FEEDS)]:
            start = plan.index(marker)
            end = plan.index('\n]\n',start)+3
            plan = plan[:start]+replacement+plan[end:]
        # Preserve other early pickups in the same area of the active plan.
        plan = re.sub(r'(?m)^on grayPickup repeat 25s when [^\n]*< 112 [^\n]*\n','',plan)
    # The refills for concrete and uranium have their own queue positions.
    # Swap only the two technology orders that participate in the comparison.
    mines,robots = ('  research '+tech+'\n' for tech in ('land-mine','logistic-robotics'))
    assert plan.count(mines)==plan.count(robots)==1
    if (plan.index(mines)<plan.index(robots)) == early_mines:
        return plan
    return ''.join(robots if line==mines else mines if line==robots else line
                   for line in plan.splitlines(keepends=True))


def rate_check(cat):
    # Derive demand from this install's recipes, including the two-round batch.
    tech = json.loads(Path('../fk/facts/data/research.json').read_text())['technologies']['land-mine']
    count = tech['unit']['count'] * tech['unit']['ingredients'][PACK]
    presses = {PACK:'assembling-machine-1','grenade':'assembling-machine-1',
               'firearm-magazine':'assembling-machine-1','piercing-rounds-magazine':'assembling-machine-1',
               'stone-wall':'assembling-machine-1'}
    base,seconds=Counter(),{}
    def demand(item,n):
        if item not in presses:
            base[item]+=n
            return
        recipe=cat.recipe(item)
        cycles=ceil(n/next(p['amount'] for p in recipe['products'] if p['name']==item))
        speed={'assembling-machine-1':0.5,'assembling-machine-2':0.75}[presses[item]]
        seconds[item]=cycles*recipe['energy']/speed
        for i in recipe['ingredients']:
            demand(i['name'],cycles*i['amount'])
    demand(PACK,count)
    assert base=={'copper-plate':50,'steel-plate':25,'stone-brick':500,'iron-plate':450,'coal':500}
    assert count==100
    print('Inputs for 100 packs',dict(base),'parallel machine time',round(max(seconds.values())/60,2),'min')


def check_service(plan,cat):
    # Use game slot order for the robot fallback. Check both the item and
    # the destination before the first robot dispatch.
    recipes={(35,16):'firearm-magazine',(39,16):'piercing-rounds-magazine',
             (43,16):PACK,(47,16):'grenade',(43,12):'stone-wall'}
    deliveries=set()
    for item,amount,x,y,slot in re.findall(
            r'carry ([\w-]+) (\d+) in @(\d+),(\d+) --slot (\d+)',plan):
        pos=int(x),int(y)
        if pos not in recipes:continue
        ingredients=cat.recipe(recipes[pos])['ingredients']
        assert ingredients[int(slot)]['name']==item,(pos,item,ingredients)
        deliveries.add((pos,item))
    for pos in ((39,16),(43,16),(47,16)):
        for ingredient in cat.recipe(recipes[pos])['ingredients']:
            assert (pos,ingredient['name']) in deliveries
    assert 'at 90m50s\n  when done foundryArms\n  grayHandling:' in plan
    assert 'on grayPickup repeat 25s when made military-science-pack < 116' in plan
    print('Fallback delivery slots checked for piercing rounds, grenades and packs.')


def check(plan):
    plan=integrated(plan)
    for early in (False,True):
        candidate=integrated(plan,early)
        assert integrated(candidate,early)==candidate
        parsed=parser.parse(candidate)
        parser.check(parsed)
        parser.check_names(parsed)
        assert (candidate.index('  research land-mine\n') < candidate.index('  research logistic-robotics\n')) == early
    cat=Catalog.load()
    pieces={stem:compile_site(cat,False,stem) for stem in STEMS}
    _,blocked,_,chunks=terrain()
    parts,own,links={},{},defaultdict(set)
    def connect(a,b):
        assert dist(a,b)<=7.5
        links[a].add(b)
        links[b].add(a)
    def add(layout,dx=0,dy=0,new=False):
        def shift(p):
            return p[0]+dx,p[1]+dy
        for e in layout.entities.values():
            q=shift(layout.xy(e))
            if not (8<=q[0]<=60 and -8<=q[1]<=53):continue
            data=(e.name,layout.dir(e) or 0,q)
            for cell in layout.cells(cat,e):
                p=shift(cell)
                if new:
                    assert p not in parts and p not in blocked and (p[0]//32,p[1]//32) in chunks,p
                parts[p]=data
            if new:own[q]=e.name
        if new:
            for w in layout.wires:
                if w.colour=='copper':connect(*(shift(layout.xy(layout.entities[k])) for k in (w.a,w.b)))
    add(read_reading('history90_layout.json').layout)
    for stem,x,y,tail in re.findall(r'^  (?:\w+: )?paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',plan,re.M):
        if stem not in pieces and 'on platform' not in tail:add(read_layout(stem+'.fkp'),int(x),int(y))
    for stem,layout in pieces.items():
        assert plan.count('paste '+stem+'.fkp @0,0 ghosts strict')==1,stem
        add(layout,new=True)
    for a,b,c,d in re.findall(r'wire @(-?\d+),(-?\d+) \S+ @(-?\d+),(-?\d+) \S+ copper',plan):
        x,y=map(int,(a,b))
        i,j=map(int,(c,d))
        if (x,y) in own or (i,j) in own:connect((x,y),(i,j))
    live={(43,4),(42,44)}
    while (more:=live.union(*(links[q] for q in live)))!=live:live=more
    for q in live:
        assert parts[q][0].endswith('electric-pole'),q
    supply=set()
    for x,y in live:
        r=3 if parts[x,y][0].startswith('medium') else 2
        supply.update((i,j) for i in range(x-r,x+r+1) for j in range(y-r,y+r+1))
    assert all(q in live for q,n in own.items() if n=='small-electric-pole')
    for q,n in own.items():
        if 'inserter' in n or 'assembling-machine' in n:
            assert any(parts.get(p,(None,None,None))[2]==q for p in supply),q
    flows=defaultdict(set)
    for (x,y),(kind,d,q) in parts.items():
        if kind.endswith('inserter'):
            u,v=DIRECTIONS[d]
            s=2 if kind=='long-handed-inserter' else 1
            a,b=(x+s*u,y+s*v),(x-s*u,y-s*v)
            if q in own:assert a in parts and b in parts,(q,a,b)
            if a in parts and b in parts:flows[parts[a][2]].add(parts[b][2])
        elif kind=='transport-belt':
            u,v=DIRECTIONS[d]
            p=(x+u,y+v)
            if p in parts and parts[p][0]=='transport-belt':flows[q].add(parts[p][2])
    def route(a,b):
        reached={a}
        todo=[a]
        while todo:
            for q in flows[todo.pop()]-reached:
                reached.add(q)
                if parts[q][0]=='transport-belt':todo.append(q)
        assert b in reached,(a,b)
    pack=(43,16)
    for dest in ((35,16),(47,16)):route((39,46),dest)
    route((38,28),(39,16))
    route((50,16),(47,16))
    route((35,16),(39,16))
    for origin in ((39,16),(47,16),(43,12)):route(origin,pack)
    route(pack,OUTPUT)
    assert parts[OUTPUT][0]=='storage-chest' and parts[PICKUP][0]=='requester-chest'
    for q in (OUTPUT,PICKUP):
        assert any(max(abs(q[0]-a),abs(q[1]-b))<25 for a,b in ((33,41),(8,8)))
    for dest in ((12,-4),(12,2)):route(PICKUP,dest)
    # Both the bridge landing and the blind corner keep the y28 copper line clean.
    assert (37,30) not in parts and parts[37,29][:2]==('long-handed-inserter',8)
    assert parts[37,28][:2]==('transport-belt',4)
    assert all(parts[q][0]=='transport-belt' for q in ((39,46),(38,28),(50,16)))
    bill=Counter(own.values())
    assert not bill['fast-inserter'] and not bill['underground-belt']
    assert all(parts[q][0]=='inserter' for q in ((37,16),(41,16),(45,16),(43,14)))
    print('Connected to both lab rows',dict(bill))


def evidence():
    for name,times in [('fullpower140',(6595,7430,7910)),('supplyfirst105b',(6295,))]:
        with Path('../.game/ember/plays/kw_'+name+'.jsonl').open('rb') as f:
            for line in f:
                if b'view' not in line:continue
                event=json.loads(line)
                if event.get('row')!='view' or event['tick']//60 not in times:continue
                view=event['result']['seen']
                old=[view['?/'+str(x)+','+str(y)+',inserter'] for x,y in
                     [(37,16),(41,16),(45,16),(49,16),(43,18),(43,14)]]
                gaps=sum(e['state']=='ghost' for e in old)
                stock=sum(c for _,n,c in view['?/-14,46,assembling-machine-1']['holds'] if n=='fast-inserter')
                delivered=sum(c for k,v in view.items() if k.endswith(',lab')
                              for _,n,c in v['holds'] if n==PACK)
                print(name,event['tick']//60,'missing hands',gaps,'fast in west press',stock,'packs in labs',delivered)


if __name__=='__main__':
    cat=Catalog.load()
    rate_check(cat)
    check_service(Path('kilnway-open.plan').read_text(encoding='utf8'),cat)
    if '--build' in sys.argv:
        for stem in STEMS:compile_site(cat,True,stem)
    for file in ('kilnway-open.plan','kilnway.plan'):
        print(file)
        check(Path(file).read_text())
    if '--evidence' in sys.argv:evidence()
