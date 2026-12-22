"""Check the supplemental science line against standing and planned construction.

Run from ember with PYTHONPATH=C:/fk. No simulation or writes. These checks
cover footprint, local grid, arms, belt direction and planning, not item rates
under contention or the travel time of logistic robots.
"""
from collections import defaultdict
from math import dist, isclose
from fk.facts import rates
from fk.facts.research import technology, cost
from fk.api import force, judge, elaborate, asks, standing_layout, rate_plan
from kw_masonry import terrain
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
            if q in overlays and (where.startswith('kw_supplement') or overlays[q].startswith('kw_supplement')):
                problems.append(('overlap', q, overlays[q], where))
            if where.startswith('kw_supplement') and q in foot:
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

plan = Path('kilnway.plan').read_text()
if 'kw_supplement_feed.fkp' not in plan:
    i = plan.rindex('\n)\nend ')
    plan = plan[:i] + '\n' + Path('kw_supplement.plan').read_text() + plan[i:]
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
    if any(overlays.get(q,'').startswith('kw_supplement') for q in (a,b)):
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
    wanted = overlays.get(here,'').startswith('kw_supplement')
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


desk = (128,155)
relay = (128,134)
labs = [q for q,(name,d,a) in props.items() if name=='lab' and overlays.get(q)=='kw_supplement_faculty']
old = [q for q,(name,d,a) in props.items() if name=='lab' and q not in labs]
assert len(labs)==26 and len(old)==18
assert props[-36,21][0]=='requester-chest'
assert props[desk][0]=='requester-chest'
assert props[relay][0]=='roboport' and relay in powered
assert all(p in grid for p,v in props.items() if v[0]=='small-electric-pole' and overlays.get(p,'').startswith('kw_supplement'))

_,blocked,_,chunks = terrain()
radius = rates.logistic_radius('roboport')
reach = rates.construction_radius('roboport')
ports = {p for p,(name,d,a) in props.items() if name=='roboport' and p in powered}
links = {p:[q for q in ports if max(abs(p[0]-q[0]),abs(p[1]-q[1]))<=2*radius] for p in ports}
linked = connected(links,(8,8))
assert (127,88) in linked and relay in linked
def covers(p,q,d):
    return all(-d<=i-j<d for i,j in zip(p,q))

for p,stamp in overlays.items():
    if stamp.startswith('kw_supplement'):
        assert p not in blocked and tuple(t//32 for t in p) in chunks, p
        anchor = relay if stamp in ('kw_supplement_pair','kw_supplement_desk','kw_supplement_faculty') else (127,88)
        assert covers(p,anchor,reach), (stamp,p)

# Check both drops from the actual bus, every bench and every individual lab.
route((142,60),[(144,92),(136,127),(142,127),(151,139),(147,139),(141,139)])
route((152,63),[(154,92),(151,135)]+[(106+3*i,134) for i in range(7)])
for source in [(106+3*i,134) for i in range(7)]+[(106+3*i,140) for i in range(8)]:
    route(source,labs)
route(desk,labs,True)
branches = []
for arm in flows[desk]:
    served = set(labs) & connected(flows,arm,lambda q: q in labs)
    branches.append(len(served))
assert sorted(branches)==[6,6,7,7],branches
assert 7*1.9*5 <= 60*rates.inserter_rate('fast-inserter',hand=1,bulk_hand=1)

# Verify upstream recipes actually deliver to provider inventories.
sources = {'production-science-pack':((254,138),12),
           'utility-science-pack':((242,134),12),
           'chemical-science-pack':((230,70),8),
           'military-science-pack':((43,19),1)}
for recipe,(dest,total) in sources.items():
    assert props[dest][0] in ('storage-chest','passive-provider-chest')
    if recipe=='military-science-pack':
        # The five bodies are placed before their recipes unlock.
        assert overlays[dest]=='kw_mineunlock_arms'
        benches=[q for q,(name,d,a) in props.items() if overlays.get(q)=='kw_mineunlock_start'
                 and f'  recipe @{q[0]},{q[1]} {name} {recipe}' in plan.splitlines()]
    else:
        benches = [q for q,(name,d,a) in props.items()
                   if a.get('recipe')==recipe and overlays.get(q)==overlays[dest]]
    assert len(benches)==total, (recipe,benches)
    for q in benches:
        route(q,[dest])
    assert all(q in powered for q in benches), recipe
assert props[311,91][0]=='cargo-landing-pad'
for point in [desk,(311,91)]+[q for q,n in sources.values()]:
    assert any(covers(point,p,radius) for p in linked),point
assert not problems,problems
print('Plan, collision, ground, power, coverage, input and output checks pass.')

design = elaborate('kw_supplement_pair.fk',module='PairedScience')
table = asks(design)
layout = standing_layout(design)
judged = judge(design,layout,table)
assert judged.verdict.complete,judged.findings
result = rate_plan(design,table,layout=layout)
assert not result.short, result.short
summary = {r.items[0]:round(r.planned*60,4) for r in result.rows if r.kind=='end'}
assert summary=={'iron-plate':456,'copper-plate':153,'automation-science-pack':63,'logistic-science-pack':60},summary
print('Supplied FK rates/min',summary)
upgrades = [f'research-speed-{i}' for i in (1,2,3)]
speed = 1+sum(technology(q).effects['laboratory-speed'] for q in upgrades)
assert isclose(speed,1.9)
for name in ('nuclear-power','rocket-silo','planet-discovery-vulcanus'):
    period = cost(name).time
    peak = (len(old)+len(labs))*60*speed/period
    paired = min(30,len(old)*60*speed/period)+min(60,len(labs)*60*speed/period)
    print(name,period,'s, after research-speed-3',round(peak,2),'lab units/min,',round(paired,2),'red/green pairs/min')
    assert paired>=540/7
print('Blue remains separately limited by its two 30/min sources. Other packs depend on logistics.')
