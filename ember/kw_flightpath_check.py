"""Check the launch district and isotope plant against standing and planned construction.

Run from ember with PYTHONPATH=C:/fk. No simulation or writes. These checks
cover footprint, local grid, arms, belt direction and planning, not item rates
under contention or the travel time of logistic robots.
"""
from collections import defaultdict
from math import dist
from fk.facts.research import cost
from fk.api import force
from kw_masonry import terrain
from kw_flightpath import integrate
from pathlib import Path
import json
import re

from fk.api import Catalog, read_layout
from fk.planner import plan as parser

force(research='none')
cat = Catalog.load()
foot, props, overlays, wires = {}, {}, {}, set()
moves = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
problems = []


def put(where, center, info, cells):
    props[center] = info
    for q in cells:
        if where != 'standing':
            if q in overlays and (where.startswith('kw_flightpath') or overlays[q].startswith('kw_flightpath')):
                problems.append(('overlap', q, overlays[q], where))
            if where.startswith('kw_flightpath') and q in foot:
                problems.append(('standing overlap', q, where, props[foot[q]]))
            overlays[q] = where
        foot[q] = center


def point(e):
    return tuple(map(int,re.findall(r'-?\d+',e['piece'])[:3]))


with Path('../.game/ember/plays/kw_watch132.jsonl').open() as f:
    for line in f:
        if 'view' in line and 'result' in line:
            row = json.loads(line)
            if row.get('tick') == 359100 and row.get('row') == 'view':
                break
    else:
        raise ValueError('missing standing layout at 99m45s')

before = row['result']['layout']
for e in before['entities'].values():
    x,y,d = point(e)
    name = e['name']
    if name in ('item-request-proxy','item-entity','logistic-robot','construction-robot','tile-ghost','tree','character'):
        continue
    try:
        cells = cat.cells(name,(x,y),d)
    except KeyError:
        cells = [(x,y)]
    put('standing',(x,y),(name,d,dict(e['attrs'])),cells)
for w in before['wires']:
    if w['colour']=='copper':
        wires.add(tuple(point(before['entities'][w[k]])[:2] for k in ('a','b')))

plan = integrate(Path('kilnway.plan').read_text())
assert plan==integrate(plan)
parsed = parser.parse(plan)
parser.check(parsed)
parser.check_names(parsed)
for line in plan.splitlines():
    if 'platform-' in line or line.lstrip().startswith('#'):
        continue
    m = re.search(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',line)
    if m:
        stamp = m.group(1)
        dx,dy = map(int,m.groups()[1:])
        layout = read_layout(stamp+'.fkp')
        def off(p):
            return (p[0]+dx,p[1]+dy)
        for e in layout.entities.values():
            put(stamp,off(layout.xy(e)),(e.name,layout.dir(e) or 0,dict(e.attrs)),map(off,layout.cells(cat,e)))
        for w in layout.wires:
            if w.colour=='copper':
                wires.add(tuple(off(layout.xy(layout.entities[k])) for k in (w.a,w.b)))
    m = re.search(r'wire @(-?\d+),(-?\d+) [^ ]+ @(-?\d+),(-?\d+) [^ ]+ copper',line)
    if m:
        x,y,a,b = map(int,m.groups())
        wires.add(((x,y),(a,b)))

adj = defaultdict(set)
supply = set()
for a,b in wires:
    adj[a].add(b)
    adj[b].add(a)
    if any(overlays.get(q,'').startswith('kw_flightpath') for q in (a,b)):
        if dist(a,b)>7.5 or not all('pole' in props.get(q,('',))[0] for q in (a,b)):
            problems.append(('bad wire',a,b))


def connected(net,start,through=lambda q: True):
    seen, stack = {start}, [start]
    while stack:
        for nxt in net[stack.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                if through(nxt):
                    stack.append(nxt)
    return seen


grid = connected(adj,(12,38))
for pos in grid:
    radius = {'small-electric-pole':2, 'medium-electric-pole':3, 'substation':9}.get(props.get(pos,('',))[0],0)
    for a in range(-radius,radius+1):
        for b in range(-radius,radius+1):
            supply.add((pos[0]+a,pos[1]+b))
powered = {foot[p] for p in supply if p in foot}
belts = ('transport-belt','underground-belt','splitter')
flows = defaultdict(set)
missing = []
for (x,y),here in foot.items():
    name,d,attrs = props[here]
    wanted = overlays.get(here,'').startswith('kw_flightpath')
    if wanted and (name.endswith('inserter') or 'assembling-machine' in name or name in ('roboport','lab')) and here not in powered:
        missing.append(here)
    if d not in moves:
        continue
    dx,dy = moves[d]
    def near(r):
        return foot.get((x+dx*r,y+dy*r))
    if name.endswith('inserter'):
        r = 2 if name=='long-handed-inserter' else 1
        if near(r) and near(-r):
            flows[near(r)].add(near(-r))
        elif wanted:
            problems.append(('gap at inserter',here,near(r),near(-r)))
    if name.endswith(belts):
        if name.endswith('underground-belt') and attrs.get('ug')=='in':
            limit = {'underground-belt':5,'fast-underground-belt':7,'express-underground-belt':9}.get(name,5)
            for step in range(1,limit+1):
                other = near(step)
                if other and props[other][0:2]==(name,d) and props[other][2].get('ug')=='out':
                    flows[here].add(other)
                    break
            else:
                if wanted:
                    problems.append(('underground gap',here))
        elif near(1) and props[near(1)][0].endswith(belts):
            flows[here].add(near(1))
if missing:
    problems.append(('unpowered',sorted(set(missing))))

def route(start,targets,allow_labs=False):
    reached = connected(flows,foot[start],lambda q: props[q][0].endswith(belts) or allow_labs and props[q][0]=='lab')
    gaps = [q for q in targets if foot.get(q) not in reached]
    if gaps:
        problems.append(('no flow',start,gaps))



for x in (278,282,286):
    route((239,-2),[(x,110)])
    route((225,107),[(x,110)])
    route((x,110),[(299,183),(352,108),(316,108),(334,166)])
route((225,107),[(297,183),(310,166)])
route((305,103),[(304,108),(310,108),(316,108),(352,108)])
route((292,198),[(298,195),(304,195)])
for x in (298,304):route((x,195),[(304,108)])
for p,q in [(103,[310,316,328,340,352]),(105,[328,334,340,352]),(111,[328,334]),(108,[352])]:
    route((359,p),[(x,108) for x in q])
for p in [(304,108),(310,108),(316,108),(322,108),(328,108),(334,108),(340,108),(352,108),(364,176),(334,166),(443,56),(274,69)]:
    if p not in powered:problems.append(('unpowered machine',p))
_,blocked,_,chunks=terrain()
from kw_metalway import read_survey
east,south=read_survey()
eastwet={tuple(point) for s in east for point in s['water']}
southwet=set(map(tuple,south['wet']))
eastcliffs=[rect for s in east for rect in s['cliffs']]
def ground_ok(q):
    x,y=q
    if q in blocked or q in eastwet or q in southwet:return False
    if any(a<x+1 and b<y+1 and c>x and d>y for a,b,c,d in eastcliffs):return False
    if 198<=x<480 and 30<=y<255:
        return not any(abs(x+.5-a)<2 and abs(y+.5-b)<2 for a,b in south['cliffs'])
    return (x//32,y//32) in chunks or 220<=x<=500 and -110<=y<=30

ports = {p for p,(name,d,a) in props.items() if name=='roboport' and p in powered}
links = {p:[q for q in ports if max(abs(p[0]-q[0]),abs(p[1]-q[1]))<=50] for p in ports}
linked=connected(links,(8,8))
for p,z in overlays.items():
    if z.startswith('kw_flightpath'):
        if not ground_ok(p):problems.append(('terrain',p))
        if not any(-55<=p[0]-q[0]<55 and -55<=p[1]-q[1]<55 for q in linked):problems.append(('coverage',p))
for p in ((359,103),(359,105),(359,108),(359,111),(364,176),(443,56),(349,108),(337,166),(313,108),(319,108),(355,176),(310,152),(297,76),(311,76),(311,91)):
    if not any(-25<=p[0]-q[0]<25 and -25<=p[1]-q[1]<25 for q in linked):
        problems.append(('outside logistics',p))
pipes={p:(n,d) for p,(n,d,a) in props.items() if n in ('pipe','pipe-to-ground') and p==foot.get(p)}
flow=defaultdict(set)
for p,(n,d) in pipes.items():
    for f,(di,dj) in moves.items():
        if n=='pipe-to-ground' and d!=f:
            continue
        q=p[0]+di,p[1]+dj
        if q in pipes and (pipes[q][0]=='pipe' or pipes[q][1]==(f+8)%16):
            flow[p].add(q);flow[q].add(p)
    if n=='pipe-to-ground':
        dx,dy=moves[d]
        for k in range(1,11):
            q=p[0]-k*dx,p[1]-k*dy
            if pipes.get(q)==('pipe-to-ground',(d+8)%16):
                flow[p].add(q); flow[q].add(p)
                break
        else:
            if overlays.get(p,'').startswith('kw_flightpath'):problems.append(('unpaired pipe',p))
found=set()
paths=[
    ((-27,-36),[(212,48),(166,143)]+[(x-1,157)for x in (175,182,189)]+[(x,108) for x in (278,282,286)]),
    ((159,231),[(x+1,157) for x in (175,182,189)]),
    ((213,101),[(x+2,151) for x in (175,182,189)]+[(214,48),(143,101)]),
    ((168,143),[(x-2,151) for x in (175,182,189)]),
    ((285,69),[(x,151)for x in (175,182,189)]+[(168,147),(285,93)]),
]
if 'kw_ignition_core.fkp' in plan:
    # Check both ends of each additional refinery and both cracking rows.
    for x in (178,185):
        for (_,targets),q in zip(paths,[(x-1,176),(x+1,176),(x+2,170),(x-2,170),(x,170)]):
            targets.append(q)
    for x in range(177,194,4):
        paths[0][1].append((x-1,133))
        paths[2][1].append((x-1,137))
        paths[4][1].append((x+1,133))
    paths[0][1].append((165,133))
    paths[3][1].extend([(167,133),(196,143)])
    paths[4][1].append((167,137))
    paths.append(((198,139),[(201,126)]+[(205,y) for y in range(130,146,3)]))
    for p,stem in overlays.items():
        if stem.startswith('kw_ignition') and props[foot[p]][0] in ('chemical-plant','oil-refinery') and foot[p] not in powered:
            problems.append(('no oil power',foot[p]))
for src,targets in paths:
    network=connected(flow,src)
    if found&network:problems.append(('mixing',src))
    found.update(network)
    miss=set(targets)-network
    if miss:problems.append(('pipe missing',src,miss))
    print(src,len(network),min(x for x,y in network),max(x for x,y in network),min(y for x,y in network),max(y for x,y in network))
for p,z in overlays.items():
    if z.startswith(('kw_flightpath','kw_ignition')) and p in pipes and p not in found:
        problems.append(('unconnected pipe',p))
# The acid pump separates two networks. The upstream side is the
# acid manifold from the starter. The downstream side connects the drills.
assert (273,69) in connected(flow,(206,42))
assert props[274,69][:2]==('pump',4)
assert foot[275,69]==(274,69)
acid=connected(flow,(276,69))
assert {(420,y) for y in (102,106,110,114)}<=acid
assert not acid.intersection(found)
isotopes=[(x,62) for x in range(421,442,4)]
assert props[443,59][0]=='steel-chest'
route((443,59),[(443,56)])
for q in isotopes:
    route(q,[(443,59)])
    assert q in powered
for x in range(422,435,3):
    for y in range(102,115,4):
        assert (x,y) in powered
        assert props[x,y][0]=='electric-mining-drill'
route((443,56),[(443,53)])
route((292,195),[(346,176),(352,176)])
route((278,183),[(346,176),(352,176)])
for x in (346,352):route((x,176),[(x+3,176)])
for x in (304,310,316,328,334,340,352):route((x,108),[(x+(-3 if x==352 else 3),108)])
for x in (278,292):route((x,95),[(297,76),(311,76)])
for p in ((274,95),(299,-36)):route(p,[(297,76),(311,76)])
assert not problems,problems[:15]
print('Geometry, electrical network, coverage, ground and fluid paths pass.')
from itertools import product
from fk.facts.research import technologies
from fk.planner.conditions import Look, parse_cond, holds
from kw_ordnance import check_queue

def queue_tests(text):
    ast=parser.parse(text)
    parser.check(ast)
    parser.check_names(ast)
    assert ast.end[1]==240*3600
    opening=check_queue(text)
    assert opening.index('land-mine')<opening.index('logistic-robotics')
    survey=Path('../.game/ember/plays/kw_foundry155.jsonl')
    with survey.open() as f:
        start=set(json.loads(next(line for line in f if '"row": "interval"' in line))['research'][2])
    tech=technologies()
    def add(names):
        for n in names:
            if n in ready or n in queue:continue
            t=tech[n]
            assert not cost(n).by_trigger,n
            add(t.prerequisites)
            queue.append(n)
            assert len(queue)<=7,queue
    # Replay the plan's actual opening order with its selected triggers.
    ready=set(start)
    for n in opening:
        assert not cost(n).by_trigger,n
        assert set(tech[n].prerequisites)<=ready,(n,ready)
        ready.add(n)
    assert opening[-1]=='bulk-inserter',opening
    assert {'processing-unit','advanced-material-processing-2','uranium-mining','railway','logistic-robotics'}<=ready
    base=ready.copy()
    # Replay all meaningful combinations of early, delayed, and absent
    # mine triggers and coloured pack stocks. New technology is released
    # only when its actual prerequisite trigger has fired.
    from kw_flightpath import PROGRAM
    assert PROGRAM in text
    gates=[]
    for condition,items in re.findall(r'  when ([^\n]*)\n  research ([^\n]*)',PROGRAM):
        cond,_=parse_cond(condition.split())
        gates.append((cond,items.split()))
    assert len(gates)==8,len(gates)
    peak=0
    scenarios=0
    for uranium,purple,yellow,orbital in product((0,7,10,13,18,None),(0,10,15,None),(0,10,15,None),(0,3,9)):
        ready=set(base)
        queue=[]
        invoked=set()
        made={}
        launched=None
        order=[]
        for i in range(42):
            if uranium is not None and i>=uranium:ready.add('uranium-processing')
            if 'rocket-silo' in ready:
                if launched is None:launched=i
                if i-launched>=orbital:
                    ready.update(['space-platform','space-science-pack'])
            for delay,pack in ((purple,'production-science-pack'),(yellow,'utility-science-pack')):
                if delay is not None and i>=delay and pack in ready:made[pack]=900
            look=Look(researched=frozenset(ready),made=made)
            for g,(cond,items) in enumerate(gates):
                if g in invoked:continue
                if holds(cond,look)[0]:
                    add(items)
                    invoked.add(g)
            peak=max(peak,len(queue))
            if queue:
                n=queue.pop(0)
                assert set(tech[n].prerequisites)<=ready,(n,ready)
                assert all(pack in ready for pack in cost(n).packs),(n,ready)
                order.append(n)
                ready.add(n)
        assert {'rocket-silo','repair-pack','space-platform-thruster','logistic-system','planet-discovery-vulcanus'}<=ready
        assert (uranium is None or 'nuclear-power' in ready)
        assert order.index('logistic-system')<order.index('planet-discovery-vulcanus')
        assert order.index('rocket-silo')<order.index('space-platform-thruster')
        scenarios+=1
    print('Opening chain intact,',scenarios,'post-bulk scenarios, maximum',peak,'of seven queue slots.')
queue_tests(plan)
queue_tests(Path('kilnway-open.plan').read_text())
