"""One requester, two chemistry plants, four mine assemblers. Use integrate(plan)."""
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
HANDLING='kw_ordnance_arms'
ALL = (BAY, FEED, STORE, GREY, HANDLING, WEST, EAST)
OLD = ('kw_blast','kw_blastfinish','kw_gray','kw_redtap')


def cap(d):
    c = dict(comparator='<',constant=LIMIT,first_signal=dict(name=MINE,type='item'))
    return d+" connect_to_logistic_network=true logistic_condition='"+json.dumps(c,separators=(',',':'))+"'"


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
    p.put(CP,4,-45,'N recipe=explosives')
    p.put(CP,4,-39,'S recipe=explosives')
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
  carry steel-plate 10 in @-4,-42 --slot 0
  carry iron-gear-wheel 10 in @-4,-42 --slot 1
  carry electronic-circuit 10 in @-4,-42 --slot 2
  carry pipe 10 in @-4,-42 --slot 3
  # Draw the spare stock before underground pipe and storage orders.
  at 100m
  carry pipe 13 out @7,-1
  carry electronic-circuit 10 out @7,-1
  carry iron-gear-wheel 10 out @5,25 --inventory crafter_input
]
[
  # The coal line keeps its arms. Its recovered requester feeds this cell.
  when research explosives and done pitFuel and done chargeTools
  blast: paste {FEED}.fkp @0,0 ghosts strict
  wire @0,-42 {P} @2,-44 {P} copper
  wire @0,-42 {P} @2,-40 {P} copper
  blastStore: paste kw_ordnance_store.fkp @0,0 ghosts strict
  when built blastStore
  request @4,-42 requester-chest coal=64 sulfur=36 steel-plate=48
]
[
  when done blast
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
  # Build the equipment on the early arm supply. The wall and magazine
  # chains can start as soon as the five machine bodies and research exist.
  at 98m20s
  gray: paste {GREY}.fkp @0,0 ghosts strict
  grayHandling: paste {HANDLING}.fkp @0,0 ghosts strict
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
    ('fast-inserter','land-mine'),
    ('military','worker-robots-storage-1 worker-robots-speed-2'),
    ('military-2','circuit-network'),
    ('stone-wall','logistic-robotics'),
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
        if n in dict(REFILLS):
            for k in dict(REFILLS)[n].split():
                add(k)
    assert {'bulk-inserter','uranium-mining','land-mine','processing-unit'} <= ready
    print('Opening queue fits seven slots:',order)


def check():
    plan = integrate(Path('kilnway.plan').read_text())
    parse_plan(plan)
    assert hardware() in plan and grey() in plan
    for slot,ing in enumerate(Catalog.load().recipe(CP)['ingredients']):
        assert f"carry {ing['name']} {2*ing['amount']} in @-4,-42 --slot {slot}" in plan
    check_queue(plan)
    cat = Catalog.load()
    world, ports, graph, placed, fluid, links = {},set(),{}, {}, {}, {}
    counts = Counter()
    l = read_reading('history90_layout.json').layout
    for e in l.entities.values():
        for q in l.cells(cat,e):
            world[q] = e.name
        if e.name=='roboport':
            ports.add(l.xy(e))
    for stem,i,j,suffix in re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)([^\n]*)',plan):
        if 'on platform-' in suffix or stem in ALL:
            continue
        other = read_layout(stem+'.fkp')
        for e in other.entities.values():
            for x,y in other.cells(cat,e):
                world[x+int(i),y+int(j)] = e.name
    assert world[-9,-36] == world[8,-36] == 'pipe'
    assert world[-50,30] == REQ and world[50,16]==B
    for stem in ALL:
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
            if n==I:
                x,y=pos
                dx,dy=STEP[d]
                links[pos]=((x+dx,y+dy),(x-dx,y-dy))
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
    for q,(n,d,a,pos) in placed.items():
        if n in (CP,AM1,AM2,I):
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in cat.cells(n,pos,d) for x,y in powered),pos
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
                        assert not set(cat.cells(n,(x,y),0)) & placed.keys(),(x,y,n)
                scans+=wide
        assert scans
        print(run,scans,'wide surveys fit')
    print(counts)
    cap=lambda n,r,q:q*60*cat._entities[n]['crafting_speed']/cat.recipe(r)['energy']*cat.recipe(r)['products'][0]['amount']
    mines=cap(AM2,MINE,4)
    charged=cap(CP,'explosives',2)*2
    assert mines==144 and charged==120
    print('Craft ceilings:',mines,'mines/min assembling,',charged,'mines/min from explosives')


if __name__=='__main__':
    if '--build' in sys.argv:
        build()
    if '--plan' in sys.argv:
        print(hardware())
    else:
        check()
