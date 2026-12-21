"""Check starter and bus science against the standing start and the current plan.

Run from ember with PYTHONPATH=C:/fk. No simulation or writes. These checks
cover footprint, local grid, arms, belt direction and planning, not item rates
under contention or the travel time of logistic robots.
"""
from collections import defaultdict
from math import dist
from pathlib import Path
import json
import re

from fk.api import Catalog, read_layout, read_reading
from fk.planner import plan as parser

cat = Catalog.load()
foot, props, overlays, wires, posts = {}, {}, {}, set(), set()
moves = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
problems = []


def put(where, center, info, cells):
    props[center] = info
    for q in cells:
        if where != 'standing':
            if q in overlays and (where.startswith('kw_scholar') or overlays[q].startswith('kw_scholar')):
                problems.append(('overlap', q, overlays[q], where))
            if where.startswith('kw_scholar') and q in foot:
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

plan = Path('kilnway.plan').read_text().replace('westforgec.fkp','kw_scholar_steel.fkp')
lift = 'kw_researchdrive.fkp' if 'kw_researchdrive.fkp' in plan else 'kw_scholar_lift.fkp'
for check,file in [(lift,'kw_scholar.plan'), ('kw_scholar_east.fkp','kw_scholar_east.plan')]:
    if check not in plan:
        i = plan.rindex('\n)\nend ')
        plan = plan[:i] + '\n' + Path(file).read_text() + plan[i:]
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
    if any(overlays.get(q,'').startswith('kw_scholar') for q in (a,b)):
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
    wanted = overlays.get(here,'').startswith('kw_scholar') or overlays.get(here,'') in ('sb_engines','sb_science')
    if wanted and (name.endswith('inserter') or 'assembling-machine' in name) and here not in powered:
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

west = [(x,15) for x in range(-43,-15,3)]
starter = [(x,-10) for x in range(25,59,3)]
green = [(22,y) for y in range(41,51,3)]
east = [(169,y) for y in range(76,122,3) if props.get((169,y),('',0,{}))[2].get('recipe')=='engine-unit']
east = [q for q,(_,_,a) in props.items() if q[0]==169 and a.get('recipe')=='engine-unit']
reds = [(218,y) for y in range(78,94,3)]
blue = [(226,y) for y in range(78,100,3)]
for start in [(-10,16),(-10,20),(-30,45)]:
    route(start,west)
for start in [*west,(23,-14),(39,-19),(47,-19)]:
    route(start,starter)
for start in starter:
    route(start,[(16,-4)] if start[0]<46 else [(16,2)])
# Compare the unbroken starter gear lane to the authoritative 90m footprint.
opening=read_reading('history90_layout.json').layout
initial={opening.xy(e):e for e in opening.entities.values()}
for x in range(4,18):
    q=(x,35)
    assert q not in overlays and initial[q].name=='transport-belt'
    assert opening.dir(initial[q])==(4 if x<17 else 0)
for x in (11,13):
    assert props[x,29][:2]==('inserter',0)
    route((x,28),[(12,31)])
assert 'cogsClear:' not in plan
route((12,31),[(20,32)])
route((20,32),green)
for start in green:
    route(start,[(12,-4)],True)
route((11,-1),[(12,-4),(12,2)])
route((160,68),[(162,80),(163,71),(169,71)])
for start in [(163,71),(169,71),(165,74)]:
    route(start,east)
route((162,80),[(169,y) for y in range(109,122,3)])
for start in east:
    route(start,[(172,71)])
route((172,71),blue)
route((218,67),[(218,71)])
for start in [(218,71),(214,67),(222,67)]:
    route(start,reds)
for start in [*reds,(222,67)]:
    route(start,blue)
for start in blue:
    route(start,[(230,70)])
print('Powered grid nodes',len(grid),'engines',len(west),len(east),'chemical pack machines',len(starter),len(blue))
for item in problems:
    print(item)
assert not problems
