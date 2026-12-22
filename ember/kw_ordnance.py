"""One requester, two chemistry plants, four mine assemblers.

Run python -B kw_ordnance.py --check to audit both Kilnway plans. build()
retains the original military shop for older plans. The current shop has its
own FK sources and end-to-end feed checks in kw_mineunlock.py.
"""
from collections import Counter
from math import dist
from pathlib import Path
import json, re, sys

from fk.api import Catalog, parse_plan, read_layout, read_reading, technologies
from spine_build import Parts

BAY, FEED, GREY, WEST, EAST = ('kw_ordnance_'+s for s in ('tools','plant','grey','west','east'))
AM1, AM2 = 'assembling-machine-1', 'assembling-machine-2'
P, I, B = 'small-electric-pole', 'inserter', 'transport-belt'
CP, BIN, REQ = 'chemical-plant', 'storage-chest', 'requester-chest'
STEEL, MINE = 'steel-plate', 'land-mine'
LIMIT = 1200
STEP = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
SOURCE = (-3,-27)
HUB = (4,-42)
PRESSES = (0,8)
ROWS = (-45,-39)
STORE='kw_ordnance_store'
PLANTS=('kw_ordnance_north','kw_ordnance_south')
START = """  # Both plants can use the water tee as soon as research finishes.
  at 95m
  when done chargeTools
  kilnNorth: paste kw_ordnance_north.fkp @0,0 ghosts strict
  kilnSouth: paste kw_ordnance_south.fkp @0,0 ghosts strict
]
[
  when research explosives and built kilnNorth
  recipe @4,-45 chemical-plant explosives
  carry sulfur 16 in @4,-45 --slot 1
  carry coal 16 in @4,-45 --slot 0
]
[
  when research explosives and built kilnSouth
  recipe @4,-39 chemical-plant explosives
  carry sulfur 16 in @4,-39 --slot 1
  carry coal 16 in @4,-39 --slot 0"""
HANDLING='kw_ordnance_arms'
ALL = (BAY, *PLANTS, FEED, STORE, GREY, HANDLING, WEST, EAST)
OLD = ('kw_blast','kw_blastfinish','kw_gray','kw_redtap')


def cap(d):
    c = dict(comparator='<',constant=LIMIT,first_signal=dict(name=MINE,type='item'))
    return d+" connect_to_logistic_network=true logistic_condition='"+json.dumps(c,separators=(',',':'))+"'"


def build_plants():
    for stem,y,direction in zip(PLANTS,ROWS,('N','S'),strict=True):
        machine=Parts()
        machine.put(CP,4,y,direction)
        machine.save(stem)


def build():
    # Keep the guns on their original machine. An independent toolmaker
    # supplies both plants through the western mine chest.
    p = Parts()
    for x,y in [(-3,-33),(0,-32),(5,-32),(9,-32),(-3,-39),(-3,-44),(0,-42)]:
        p.pole(x,y)
    p.put(AM1,-4,-42,'recipe=chemical-plant')
    p.put(I,-2,-42,'W')
    p.put(BIN,-1,-42)
    p.save(BAY)

    # Keep the original water tee to the remote sulfur plant at (8,-36).
    p = Parts()
    for x in range(-8,8):
        p.put('pipe',x,-36)
    for y in range(-47,-36):
        p.put('pipe',-6,y)
    for x in range(-5,4):
        p.put('pipe',x,-47)
    p.put('pipe',5,-37)
    for x,y in ((2,-44),(6,-44),(2,-40),(6,-40),(8,-42)):
        p.pole(x,y)
    build_plants()
    p.put(I,4,-43,'S')
    p.put(I,4,-41,'N')
    for x,d in ((3,'E'),(5,'W')):
        p.put(I,x,-42,d+""" use_filters=true filters='[{"index":1,"name":"steel-plate"}]'""")
    p.row(1,2,-42,'W')
    p.row(6,7,-42,'E')
    p.save(FEED)
    p=Parts()
    p.put(REQ,*HUB)
    p.save(STORE)

    # Relative mirrored wings. Empty machines can be built as soon as
    # automation-2 is available. Each wing is commissioned independently.
    for stem,x,s in ((WEST,0,-1),(EAST,8,1)):
        p = Parts()
        for j in (-1,1):
            p.put(AM2,0,3*j)
            p.put(I,-2*s,3*j,'E' if s<0 else 'W')
            p.put(I,-s,j,'S' if j<0 else 'N')
            p.put(I,s,j,cap('N' if j<0 else 'S'))
        if s>0:
            p.put(BIN,s,0)
        p.save(stem,f"""module MineWing box (-2,-4) (2,4) {{
  machines = Literal<file="{stem}.ent"> @(0,0)
}}
wing = MineWing @({x},-42)
""")

    p = Parts()
    handling=Parts()
    for row in Path('kw_gray.ent').read_text().splitlines():
        if row.startswith(AM1):
            machine=AM2 if row.endswith(('recipe=grenade','recipe=military-science-pack')) else AM1
            p.lines.append(machine+' '+row.split()[1])
        else:
            handling.lines.append(row)
    source=Path('kw_gray.fk').read_text()
    p.save(GREY,source.replace('kw_gray.ent',GREY+'.ent'))
    handling.save(HANDLING,source.replace('kw_gray.ent',HANDLING+'.ent'))


def hardware():
    return f"""[
  # Reserve four AM2s before the large eastern mill orders.
  at 97m
  charges: paste {WEST}.fkp @0,0 ghosts strict
  chargeEast: paste {EAST}.fkp @0,0 ghosts strict
]
[
  at 99m
  chargeTools: paste {BAY}.fkp @0,0 ghosts strict
  wire @-3,-27 {P} @-3,-33 {P} copper
  when done chargeTools
  # A ghost starts every unslotted order at slot zero. Specify all four.
  carry steel-plate 20 in @-4,-42 --slot 0
  carry iron-gear-wheel 20 in @-4,-42 --slot 1
  carry electronic-circuit 20 in @-4,-42 --slot 2
  carry pipe 20 in @-4,-42 --slot 3
  # Draw the spare stock before underground pipe and storage orders.
  at 100m
  carry pipe 13 out @7,-1
  carry electronic-circuit 10 out @7,-1
  carry iron-gear-wheel 10 out @5,25 --inventory crafter_input
]
[
{START}
]
[
  # Power and pipes build independently of the research clock.
  at 108m
  when done pitFuel and done chargeTools
  blast: paste {FEED}.fkp @0,0 ghosts strict
  wire @0,-42 {P} @2,-44 {P} copper
  wire @0,-42 {P} @2,-40 {P} copper
  when research explosives
  blastStore: paste kw_ordnance_store.fkp @0,0 ghosts strict
  when built blastStore
  request @4,-42 requester-chest coal=64 sulfur=36 steel-plate=48
]
[
  when done blastStore
  carry chemical-plant 2 out @-4,-42
  # Pull from the plant while the permanent sulfur pickup is going in.
  carry sulfur 50 out @8,-24
  # Collect directly from a full press while the storage chest is unbuilt.
  carry pipe 4 out @-34,-23
  at +20s
  carry pipe 4 out @-34,-23
  at +20s
  carry pipe 4 out @-34,-23
  at +20s
  carry pipe 4 out @-34,-23
  at +20s
  carry pipe 4 out @-34,-23
  at +20s
  carry sulfur 50 out @8,-24
]
[
  when done chargeTools
  recoverBelts: paste kw_reclaim.fkp @0,0 ghosts strict
]
[
  when research land-mine and built charges
  recipe @0,-45 {AM2} land-mine
  recipe @0,-39 {AM2} land-mine
]
[
  when research land-mine and built chargeEast
  recipe @8,-45 {AM2} land-mine
  recipe @8,-39 {AM2} land-mine
]"""


def grey():
    # One unlock costs 50 enhanced rounds, 50 grenades and 100 walls.
    # Input capacities limit each brick or iron charge to one stack.
    return f"""# One land-mine unlock. The grenade machine draws coal from x50.
[
  # Install the transfers before the smelter orders consume the first arm stock.
  at 92m50s
  grayHandling: paste {HANDLING}.fkp @0,0 ghosts strict
  gray: paste {GREY}.fkp @0,0 ghosts strict
  wire @43,4 {P} @43,11 {P} copper
  when research military-science-pack and built gray
  recipe @35,16 assembling-machine-1 firearm-magazine
  recipe @39,16 assembling-machine-1 piercing-rounds-magazine
  recipe @43,16 assembling-machine-2 military-science-pack
  recipe @47,16 assembling-machine-2 grenade
  recipe @43,20 assembling-machine-1 stone-wall
  request @11,-1 requester-chest military-science-pack=12 chemical-science-pack=100
  carry copper-plate 64 in @39,16
  carry steel-plate 32 in @39,16
  carry iron-plate 100 in @35,16
  carry iron-plate 100 in @47,16
  carry coal 40 in @47,16
  carry stone-brick 100 in @43,20
  at +120s
  carry stone-brick 100 in @43,20
  at +120s
  carry stone-brick 100 in @43,20
  carry iron-plate 100 in @35,16
  carry iron-plate 100 in @47,16
  at +120s
  carry stone-brick 100 in @43,20
  at +120s
  carry stone-brick 100 in @43,20
  carry iron-plate 60 in @35,16
  carry iron-plate 80 in @47,16
  at +120s
  carry stone-brick 100 in @43,20
  at +120s
  carry iron-plate 40 in @47,16
  carry stone-brick 100 in @43,20
]"""


# The queue has seven slots. Add only as many names as completions.
REFILLS = [
    ('gun-turret','explosives'),
    ('advanced-material-processing','radar'),
    ('fast-inserter','logistic-robotics'),
    ('military','land-mine'),
    ('military-2','circuit-network'),
    ('stone-wall','worker-robots-storage-1 worker-robots-speed-2'),
    ('military-science-pack','concrete'),
    ('explosives','uranium-mining'),
    ('land-mine','processing-unit advanced-material-processing-2'),
    ('processing-unit','modules speed-module productivity-module low-density-structure logistics-2'),
    ('advanced-material-processing-2','railway bulk-inserter'),
]


def refills():
    return '\n'.join('[\n  when research '+trigger+'\n  research '+names+'\n]' for trigger,names in REFILLS)


def integrate(plan):
    if FEED+'.fkp' in plan:
        return plan
    def swap(a,b):
        nonlocal plan
        if plan.count(a)!=1:
            raise ValueError('Expected one '+a)
        plan = plan.replace(a,b)
    def between(a,b,t):
        nonlocal plan
        start = plan.index(a)
        end = plan.index(b,start+len(a))
        plan = plan[:start]+t+'\n'+plan[end:]
    swap('  research explosives\n','')
    between('[\n  when research gun-turret\n  research military-2','# Separate starter projects','')
    between('[\n  when research circuit-network\n','# Cover the north approach',refills()+'\n')
    swap('[\n  when research processing-unit\n  research modules speed-module productivity-module low-density-structure logistics-2 railway bulk-inserter\n]\n','')
    between('# One land-mine unlock.','# Reuse a coal requester',grey())
    between('[\n  when research explosives and done pitFuel','[\n  at 120m\n  carry iron-plate 80 in @-14,6',hardware())
    return plan


def check_queue(plan):
    ready = set(json.loads(next(l for l in Path('../.game/ember/plays/kw_foundry155.jsonl').open()
                                if '"row": "interval"' in l))['research'][2])
    # Use the selected order, including the mines-first option.
    refills = {}
    for trigger, names in re.findall(r'^  when research ([\w-]+)\n  research (.+)$',plan,re.M):
        if trigger in dict(REFILLS):
            assert trigger not in refills,trigger
            refills[trigger]=names
    assert refills.keys() == dict(REFILLS).keys(),refills
    t = technologies()
    queue = []
    def add(n):
        if n in ready or n in queue:
            return
        for a in t[n].prerequisites:
            add(a)
        queue.append(n)
        assert len(queue)<=7,queue
    first = next(l for l in plan.splitlines() if l.startswith('  research '))
    for n in first.split()[1:]:
        add(n)
    order = []
    while queue:
        n = queue.pop(0)
        ready.add(n)
        order.append(n)
        if n in refills:
            for k in refills[n].split():
                add(k)
    assert {'bulk-inserter','uranium-mining','land-mine','processing-unit'} <= ready
    print('Opening queue fits seven slots',order)
    return order


def check_plan(plan,cat):
    parse_plan(plan)
    # District timing and the two pickup policies differ between plans. Both
    # still need each plant, its feeds, commissioning recipes and power.
    for line in hardware().splitlines():
        if 'paste ' in line or line.startswith(('  wire ','  request ','  recipe ','  when research ')):
            assert line in plan,line
    modern = 'kw_mineunlock_start.fkp' in plan
    if modern:
        import kw_mineunlock as unlock
        assert not any(stem+'.fkp' in plan for stem in (GREY,HANDLING,'kw_studyboost'))
        for line in (unlock.ORDERS+unlock.FEEDS).splitlines():
            if 'recipe @' in line or 'paste ' in line or 'request @' in line:
                assert line in plan,line
        selected=(BAY,*PLANTS,FEED,STORE,WEST,EAST,*unlock.STEMS)
    else:
        assert grey() in plan
        selected=ALL
    for stem in selected:
        assert plan.count('paste '+stem+'.fkp @0,0 ghosts strict')==1,stem
    for slot,ing in enumerate(cat.recipe(CP)['ingredients']):
        assert f"carry {ing['name']} {4*ing['amount']} in @-4,-42 --slot {slot}" in plan
    assert START in plan
    for stem,y in zip(PLANTS,ROWS,strict=True):
        l=read_layout(stem+'.fkp')
        assert [(l.xy(e),e.name,dict(e.attrs).get('recipe')) for e in l.entities.values()]==[((4,y),CP,None)]
    check_queue(plan)
    world, ports, graph, placed, fluid, links = {},set(),{}, {}, {}, {}
    counts = Counter()
    l = read_reading('history90_layout.json').layout
    for e in l.entities.values():
        for q in l.cells(cat,e):
            world[q] = e.name
        if e.name=='roboport':
            ports.add(l.xy(e))
    for stem,i,j,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if 'on platform-' in suffix or stem in selected:
            continue
        other = read_layout(stem+'.fkp')
        for e in other.entities.values():
            for x,y in other.cells(cat,e):
                world[x+int(i),y+int(j)] = e.name
    assert world[-9,-36] == world[8,-36] == 'pipe'
    assert world[-50,30] == REQ and world[50,16]==B
    for stem in selected:
        l = read_layout(stem+'.fkp')
        for e in l.entities.values():
            pos = l.xy(e)
            n,d,a = e.name,l.dir(e) or 0,dict(e.attrs)
            counts[n] += 1
            for q in l.cells(cat,e):
                assert q not in placed and q not in world,(pos,q,world.get(q))
                placed[q] = n,d,a,pos
            radius = 25 if n in (REQ,BIN) or 'logistic_condition' in a else 55
            assert any(-radius<=pos[0]-x<radius and -radius<=pos[1]-y<radius for x,y in ports) or (stem==HANDLING and pos==(43,13) and world[54,0]=='roboport'),('reach',pos)
            if n==P:
                graph[pos]=set()
            if cat.has_fluid_boxes(n):
                fluid[pos]=cat.fluid_boxes(n,pos,d)
            if n.endswith('inserter'):
                x,y=pos
                dx,dy=STEP[d]
                reach=2 if n=='long-handed-inserter' else 1
                links[pos]=((x+reach*dx,y+reach*dy),(x-reach*dx,y-reach*dy))
        for w in l.wires:
            if w.colour!='copper':
                continue
            a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
            graph[a].add(b)
            graph[b].add(a)
    powered=set()
    for x,y,i,j in re.findall(r'wire @(-?\d+),(-?\d+) small-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',plan):
        a,b=(int(x),int(y)),(int(i),int(j))
        if b not in graph:
            continue
        assert dist(a,b)<=7.5
        if a in graph:
            graph[a].add(b)
            graph[b].add(a)
        else:
            assert world[a]==P
            powered.add(b)
    for _ in graph:
        powered.update(q for q in graph if powered&graph[q])
    assert set(graph)==powered,(set(graph)-powered)
    supply = [(x,y,2) for x,y in powered]
    if modern:
        # The distant plate pickup sits on the standing medium pole.
        assert world[42,44]=='medium-electric-pole'
        supply.append((42,44,3))
    for n,d,a,pos in placed.values():
        if n in (CP,AM1,AM2) or n.endswith('inserter'):
            assert any(max(abs(x-i),abs(y-j))<=r for i,j in cat.cells(n,pos,d)
                       for x,y,r in supply),pos
    def endpoints(pos):
        return tuple(placed[q][-1] for q in links[pos])
    def arm(a,src,dst):
        assert endpoints(a)==(src,dst),(a,endpoints(a))
    arm((-2,-42),(-4,-42),(-1,-42))
    for j in (-1,1):
        y=-42+3*j
        arm((4,-42+j),HUB,(4,y))
        target=fluid[4,y][0].conns[0].target
        assert placed[target][0]=='pipe',target
        for s in (-1,1):
            x=4+4*s
            arm((4+2*s,y),(4,y),(x,y))
            arm((x-s,-42+j),(x-s,-42),(x,y))
            arm((x+s,-42+j),(x,y),(x+s,-42))
            assert json.loads(placed[x+s,-42+j][2]['logistic_condition'])['constant']==LIMIT
            arm((4+s,-42),HUB,(4+2*s,-42))
            assert json.loads(placed[4+s,-42][2]['filters'])[0]['name']==STEEL
            assert all(placed[k,-42][:2]==(B,4 if s>0 else 12) for k in (4+2*s,4+3*s))
    wet={(-8,-36)}
    pipes={p for p,(n,_,_,_) in placed.items() if n=='pipe'}
    for _ in pipes:
        wet.update((x,y) for x,y in pipes if any((x+i,y+j) in wet for i,j in STEP.values()))
    assert pipes==wet
    assert links[49,16][0]==(50,16)
    arm((37,16),(35,16),(39,16))
    arm((41,16),(39,16),(43,16))
    arm((45,16),(47,16),(43,16))
    if modern:
        arm((43,14),(43,12),(43,16))
        arm((43,18),(43,16),unlock.OUTPUT)
        assert placed[unlock.OUTPUT][0]==BIN
        assert links[37,29]==((37,31),(37,27)) and world[37,28]==B
        assert links[39,45][0]==(39,46) and world[39,46]==B
        assert links[38,27][0]==(38,28) and world[38,28]==B
        assert all(placed[q][0]=='inserter' for q in ((37,16),(41,16),(45,16),(43,14)))
    else:
        arm((43,18),(43,20),(43,16))
        arm((43,14),(43,16),(43,13))
    print(counts)
    return set(placed)


def check():
    cat=Catalog.load()
    occupied=set()
    for name in ('kilnway.plan','kilnway-open.plan'):
        print(name)
        plan=integrate(Path(name).read_text())
        occupied.update(check_plan(plan,cat))
    old=set()
    for stem in OLD:
        l=read_layout(stem+'.fkp')
        old.update((*l.xy(e),e.name) for e in l.entities.values())
    for run in ('kw_watch132','kw_foundry155','kw_wave187'):
        scans=0
        with Path('../.game/ember/plays/'+run+'.jsonl').open() as f:
            for line in f:
                if 'seen' not in line or 'read ' not in line:
                    continue
                r=json.loads(line)
                if r['row']!='view':
                    continue
                wide=False
                for k,b in r['result']['seen'].items():
                    x,y,n=k.split('/')[-1].split('#')[0].split(',')
                    x,y=int(x),int(y)
                    if not (-11<=x<=13 and -52<=y<=-28 or 30<=x<=53 and 9<=y<=23):
                        continue
                    if (x,y)==(-9,-36):
                        wide=True
                    if (x,y,n) not in old:
                        assert not set(cat.cells(n,(x,y),0)) & occupied,(x,y,n)
                scans+=wide
        assert scans
        print(run,scans,'wide surveys fit')
    cap=lambda n,r,q:q*60*cat._entities[n]['crafting_speed']/cat.recipe(r)['energy']*cat.recipe(r)['products'][0]['amount']
    mines=cap(AM2,MINE,4)
    charged=cap(CP,'explosives',2)*2
    assert mines==144 and charged==120
    print('Craft ceilings',mines,'mines/min assembling,',charged,'mines/min from explosives')


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
    if '--plan' in sys.argv:
        print(hardware())
    else:
        check()
