"""Priority refining from the southeast field, using the nine existing refinery orders.

From ember, with PYTHONPATH=C:/fk, run python -B kw_ignition.py --build after
changing the refinery sources. Without --build it verifies both FK layouts and both
campaign substitutions in memory. integrated(text) returns a plan for the caller.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from math import dist
from pathlib import Path
import json
import re
import sys

from fk.api import Catalog, read_layout, write_layout
from fk.layout.record import InstRec, WireRec
from fk.layout import text
from fk.layout.blueprint import to_blueprint
from fk.planner import plan as parser

CAT = Catalog.load()
PIPE, UG, POLE = 'pipe','pipe-to-ground','small-electric-pole'
REF, CHEM, TANK = 'oil-refinery','chemical-plant','storage-tank'
CRUDE, HEAVY, LIGHT, GAS = 'crude-oil','heavy-oil','light-oil','petroleum-gas'
LIMIT = {CRUDE:1800, HEAVY:500, LIGHT:4500}
SOURCES = {'kw_refine':'kw_ignition_basic', 'kw_flightpath_refine':'kw_ignition_core',
           'kw_sour_six':'kw_ignition_reserve'}
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
N,E,S,W = STEP


def integrated(plan):
    for old,new in SOURCES.items():
        if 'kw_district_oil.fkp' in plan and old!='kw_sour_six':continue
        if new+'.fkp' not in plan:
            assert plan.count(old+'.fkp') == 1, old
            plan=plan.replace(old+'.fkp',new+'.fkp')
    return plan


def control(fluid):
    return dict(circuit_enabled=True, set_recipe=False,
                circuit_condition={'first_signal':{'type':'fluid','name':fluid},
                                   'comparator':'>','constant':LIMIT[fluid]})


class Works:
    def __init__(self,source,tag):
        layout=read_layout(source+'.fkp')
        self.start=replace(layout,name=SOURCES[source],insts={**layout.insts,tag:InstRec(tag,'literal',0,0)})
        self.tag=tag
        self.parts={self.start.xy(e):e for e in self.start.entities.values()}
        self.wires=list(layout.wires)
        self.nets=list(layout.nets)

    def put(self,name,x,y,d=N,**attrs):
        key=self.tag+'/cell_'+str(x)+'_'+str(y)
        packed={k:v if isinstance(v,str) else json.dumps(v,separators=(',',':')) for k,v in attrs.items()}
        e=self.start.entity(key,name,x,y,d,packed)
        assert (x,y) not in self.parts, (name,x,y,self.parts.get((x,y)))
        self.parts[x,y]=e

    def pipe(self,x,y):
        self.put(PIPE,x,y)

    def row(self,left,right,y):
        for x in range(left,right+1):
            self.pipe(x,y)

    def col(self,x,top,bottom):
        for y in range(top,bottom+1):
            self.pipe(x,y)

    def vertical(self,x,top,bottom):
        assert 1<=bottom-top<=10
        self.put(UG,x,top,N)
        self.put(UG,x,bottom,S)

    def horizontal(self,left,right,y):
        assert 1<=right-left<=10
        self.put(UG,left,y,W)
        self.put(UG,right,y,E)

    def link(self,*points,signal=None):
        color='red' if signal else 'copper'
        net=signal or '0'
        if signal and net not in self.nets:self.nets.append(net)
        for a,b in zip(points,points[1:]):
            assert dist(a,b)<=(9 if signal else 7.5),(a,b)
            keys=sorted((self.parts[q].key for q in (a,b)),key=text.natural_key)
            self.wires.append(WireRec(net,color,*keys))

    def assemble(self):
        return replace(self.start, entities={e.key:e for e in self.parts.values()},
                       wires=tuple(self.wires),nets=tuple(self.nets))


def reserve():
    # The four basic refineries back up the advanced plants when their
    # construction or a blocked output leaves crude in the supply tank.
    p=Works('kw_sour_six','backup')
    assert p.parts.pop((146,104)).name==REF
    p.put(TANK,156,104)
    p.put(POLE,150,104)
    for x in (128,134,140,146):
        p.put(REF,x,104,recipe='basic-oil-processing',**control(CRUDE))
    p.link((156,104),(150,104),(146,104),(140,104),(134,104),(128,104),signal='crude')
    return p.assemble()


def basic():
    p=Works('kw_refine','supply')
    for x in range(116,141,6):
        assert p.parts.pop((x,104)).name==REF

    return p.assemble()


def advanced(p):
    # Two refineries face north across three straight headers. The two
    # inputs below them share the existing southern crude and water lines.
    for x in (178,185):
        p.put(REF,x,173,recipe='advanced-oil-processing')
        p.vertical(x-2,166,170)
        p.vertical(x+2,168,170)
        p.pipe(x,170)
        p.vertical(x-1,176,178)
        p.pipe(x+1,176)
        p.put(POLE,x-1,170)
    p.row(163,183,165)  # heavy
    p.row(180,194,167)  # gas
    p.row(178,192,169)  # light
    p.row(160,186,177)  # crude
    p.row(177,196,179)  # water
    p.vertical(160,166,176)
    p.row(163,168,141)
    p.pipe(168,142)
    p.vertical(163,142,152)
    p.vertical(163,153,163)
    p.pipe(163,164)
    p.vertical(194,147,156)
    p.vertical(194,157,166)
    p.pipe(192,149)
    p.vertical(192,150,159)
    p.vertical(192,160,168)
    p.row(189,196,161)
    p.vertical(196,162,170)
    p.vertical(196,171,178)
    p.link((175,157),(177,162),(174,167),(177,170),(184,170))


def upgrade_heavy(p):
    # Feed the electric-engine line independently of the starter's light
    # oil tank and use the excess heavy oil in two cracking plants.
    assert p.parts.pop((167,145)).name==CHEM
    p.put(TANK,161,140)
    for x,y in ((167,145),(166,135)):
        p.put(CHEM,x,y,recipe='heavy-oil-cracking',**control(HEAVY))
    p.link((166,135),(161,140),(167,145),signal='heavy')
    p.col(163,132,140)
    p.horizontal(163,167,131)
    p.col(162,131,132)
    p.col(168,131,132)
    p.col(167,132,133)
    p.row(167,170,137)
    p.pipe(164,143)
    p.vertical(164,132,142)
    p.col(164,127,131)
    p.col(165,131,133)
    p.row(165,171,127)
    p.row(171,176,126)
    p.pipe(176,127)
    p.vertical(176,128,131)
    p.put(CHEM,197,141,S,recipe='lubricant')
    p.horizontal(188,195,143)
    p.pipe(196,143)
    p.pipe(198,139)
    p.vertical(198,129,138)
    p.row(198,201,128)
    p.pipe(201,127)
    p.put(POLE,169,138)
    p.put(POLE,166,132)
    p.put(POLE,172,129)
    p.put(POLE,176,129)
    p.link((169,145),(169,138),(166,132),(172,129),(176,129))


def overflow(p):
    # The tank is on the rocket-fuel header itself. At low stock every
    # cracker closes. A full line has 4,500/min of overflow capacity.
    p.put(TANK,180,127,E)
    p.pipe(179,129)
    p.vertical(170,138,148)
    p.col(170,131,136)
    p.pipe(170,130)
    p.pipe(170,129)
    p.horizontal(171,173,129)
    p.pipe(174,129)
    p.row(174,194,130)
    p.row(176,192,132)
    p.row(176,193,137)
    p.vertical(193,138,145)
    row=[(x,135) for x in range(177,194,4)]
    for x,y in row:
        p.put(CHEM,x,y,recipe='light-oil-cracking',**control(LIGHT))
        p.pipe(x-1,133)
        p.vertical(x+1,131,133)
    p.link((180,127),*row,signal='light')
    poles=[(x,133) for x in range(179,192,4)]
    for q in poles:p.put(POLE,*q)
    p.put(POLE,195,138)
    p.put(POLE,195,141)
    p.link((176,129),*poles,(195,138),(195,141))


def core():
    p=Works('kw_flightpath_refine','ignition')
    p.put(POLE,177,162)
    p.put(POLE,174,167)
    advanced(p)
    upgrade_heavy(p)
    overflow(p)
    return p.assemble()

def reach(graph,root):
    seen,stack={root},[root]
    while stack:
        for nxt in graph[stack.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def assembled(plan,layouts):
    # Reconstruct every footprint, literal wire and module wire. The bus at
    # 12,38 is the home end of all the southern feeders.
    copper=defaultdict(set)
    grid={}
    props={}
    own=set()
    for line in plan.splitlines():
        if 'platform-' in line or line.lstrip().startswith('#'):continue
        m=re.search(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',line)
        if m:
            stem,x,y=m.groups()
            l=layouts.get(stem) or read_layout(stem+'.fkp')
            def offset(q):
                return q[0]+int(x),q[1]+int(y)
            for e in l.entities.values():
                pt=offset(l.xy(e))
                props[pt]=e.name,l.dir(e) or 0,dict(e.attrs).get('recipe')
                for local in l.cells(CAT,e):
                    q=offset(local)
                    if stem in layouts or q in own:
                        assert q not in grid, (q,stem,grid.get(q))
                    if stem in layouts:own.add(q)
                    grid[q]=pt
            for w in l.wires:
                if w.colour!='copper':continue
                a,b=[offset(l.xy(l.entities[k])) for k in (w.a,w.b)]
                copper[a].add(b)
                copper[b].add(a)
        m=re.search(r'wire @(-?\d+),(-?\d+) [^ ]+ @(-?\d+),(-?\d+) [^ ]+ copper',line)
        if m:
            x,y,s,t=map(int,m.groups())
            copper[x,y].add((s,t))
            copper[s,t].add((x,y))
    return grid,props,own,copper


def fluid_test(props,own):
    boxes={}
    nodes={}
    graph=defaultdict(set)
    for pt,(name,d,recipe) in props.items():
        if CAT.has_fluid_boxes(name):
            for box in CAT.fluid_boxes(name,pt,d,recipe=recipe):
                node=(pt,box.box)
                boxes[node]=box.fluid
                for c in box.conns:
                    nodes[c.tile,c.type,c.dir]=(node,c)
    for ((x,y),kind,d),(src,c) in nodes.items():
        dx,dy=STEP[d]
        for k in range(1,(c.reach or 1)+1):
            target=nodes.get(((x+k*dx,y+k*dy),kind,(d+8)%16))
            if target:
                graph[src].add(target[0])
                break
        else:
            assert kind!='underground' or src[0] not in own,src
    water='water'
    for fluid,start in [(CRUDE,(175,154)),(water,(175,154)),(GAS,(175,154)),
                        (HEAVY,(175,154)),(LIGHT,(175,154)),('lubricant',(197,141))]:
        root=next(k for k,v in boxes.items() if v==fluid and k[0]==start)
        net=reach(graph,root)
        assert {boxes[n] for n in net if boxes[n]}=={fluid},(fluid,{boxes[n] for n in net if boxes[n]})
        for n in net:
            assert all(n in graph[t] for t in graph[n]),(fluid,n)
        used={n[0] for n in net}
        expected={n[0] for n,v in boxes.items() if v==fluid and n[0] in own}
        if fluid==CRUDE:expected.add((156,104))
        if fluid==GAS:expected.update({(98,96),(102,96),(106,96),(213,50),(116,100)})
        if fluid==HEAVY:expected.add((161,140))
        if fluid==LIGHT:
            expected.add((180,127))
            expected.update((x,y) for x in (282,288) for y in (72,76,80,84,89,93))
        if fluid==water:expected.update({(212,48),(166,143),(213,50)})
        if fluid=='lubricant':expected.update((207,y) for y in range(130,146,3))
        print(fluid,len(used),'connected positions')
        assert expected<=used,(fluid,expected-used)
        yield used

def electrical(plan,layouts):
    from kw_masonry import terrain
    from kw_metalway import read_survey
    grid,props,own,copper=assembled(plan,layouts)
    with Path('../.game/ember/plays/kw_expansion132.jsonl').open() as f:
        for line in f:
            if 'view' not in line or 'result' not in line:continue
            row=json.loads(line)
            if row.get('row')=='view' and row['tick']==359100:break
        else:raise ValueError('Missing home survey')
    standing=row['result']['layout']
    root=(12,38)
    def home(k):
        xy=standing['entities'][k]['piece']
        return tuple(map(int,re.findall(r'-?\d+',xy)[:2]))
    for w in standing['wires']:
        if w['colour']=='copper':
            a,b=home(w['a']),home(w['b'])
            copper[a].add(b)
            copper[b].add(a)
    for key,e in standing['entities'].items():
        if 'pole' in e['name'] or e['name']=='roboport':
            props.setdefault(home(key),(e['name'],0,None))
            for q in CAT.cells(e['name'],home(key),0):grid.setdefault(q,home(key))
    poles=reach(copper,root)
    powered=set()
    for x,y in poles:
        r={POLE:2,'medium-electric-pole':3,'substation':9}.get(props.get((x,y),('',))[0],0)
        for i in range(x-r,x+r+1):
            for j in range(y-r,y+r+1):
                if (i,j) in grid:powered.add(grid[i,j])
    ports={pt for pt,(n,d,rec) in props.items() if n=='roboport' and pt in powered}
    links={pt:{q for q in ports if max(abs(pt[0]-q[0]),abs(pt[1]-q[1]))<=50} for pt in ports}
    active=reach(links,(8,8))
    _,blocked,_,chunks=terrain()
    east,south=read_survey()
    blocked.update(tuple(pt) for region in east for pt in region['water'])
    blocked.update(tuple(pt) for pt in south['wet'])
    for x,y in own:
        assert (x,y) not in blocked
        assert (x//32,y//32) in chunks
        assert not any(a<x+1 and b<y+1 and c>x and d>y for s in east for a,b,c,d in s['cliffs'])
        if x>=198:assert not any(abs(x+.5-a)<2 and abs(y+.5-b)<2 for a,b in south['cliffs'])
        assert any(-55<=x-i<55 and -55<=y-j<55 for i,j in active),(x,y,'coverage')
    machines={pt for pt,(n,d,r) in props.items() if pt in own and n in (REF,CHEM,'pumpjack')}
    machines.update((x,y) for x in (282,288) for y in (72,76,80,84,89,93))
    machines.update((207,y) for y in range(130,146,3))
    machines.update({(189,88),(189,83),(189,72),(98,96),(102,96),(106,96),(213,50)})
    assert machines<=powered,('power',machines-powered)
    print(len(machines),'powered machines. Every oil placement covered by the connected swarm and on surveyed ground.')
    linked=set().union(*fluid_test(props,own))
    assert all(p in linked for p in own if p in props and props[p][0] in (PIPE,UG,TANK))

def controls(layouts):
    from fk.layout.invariants import invariants
    board={CRUDE:(156,104), LIGHT:(180,127), HEAVY:(161,140)}
    expected=Counter({CRUDE:4, HEAVY:2, LIGHT:5})
    counts=Counter()
    for l in layouts.values():
        assert not invariants(l,CAT),invariants(l,CAT)
        bp=to_blueprint(l,CAT)['blueprint']
        parts={e['entity_number']:e for e in bp['entities']}
        graph=defaultdict(set)
        for i,a,j,b in bp['wires']:
            if a==b==5:continue
            assert a==b==1
            def position(k):
                xy=parts[k]['position']
                return int(xy['x']),int(xy['y'])
            cap=min(CAT.entity(parts[v]['name'])['circuit']['wire_reach'] for v in (i,j))
            assert dist(position(i),position(j))<=cap
            graph[i].add(j)
            graph[j].add(i)
        for k,e in parts.items():
            fields=e.get('control_behavior',{})
            if not fields.get('circuit_enabled'):continue
            cond=fields['circuit_condition']
            sig=cond['first_signal']['name']
            target=control(sig)
            assert all(fields.get(a)==v for a,v in target.items()),e
            assert {position(t) for t in reach(graph,k) if parts[t]['name']==TANK}=={board[sig]}
            counts[sig]+=1
    assert counts==expected
    print('Verified all 11 conditions and red wires in exported Factorio blueprints.')


def balance(layouts):
    counts=Counter(dict(e.attrs).get('recipe') for l in layouts.values() for e in l.entities.values())
    a,h,b='advanced-oil-processing','heavy-oil-cracking','light-oil-cracking'
    assert (counts[a],counts[h],counts[b],counts['lubricant'])==(5,2,5,1)
    def ingredient(r,n):
        return next(v['amount'] for v in CAT.recipe(r)['ingredients'] if v['name']==n)
    def result(r,n):
        return next(v['amount'] for v in CAT.recipe(r)['products'] if v['name']==n)
    def speed(r,m):
        return 60*CAT.entity(m)['crafting_speed']/CAT.recipe(r)['energy']
    am='assembling-machine-2'
    volume=counts[a]*speed(a,REF)*ingredient(a,CRUDE)
    assert ingredient(h,HEAVY)*counts[h]*speed(h,CHEM)>=counts[a]*speed(a,REF)*result(a,HEAVY)
    engine='electric-engine-unit'
    lube=6*speed(engine,am)*ingredient(engine,'lubricant')
    assert lube==405 and lube<=speed('lubricant',CHEM)*result('lubricant','lubricant')
    fuel='rocket-fuel'
    solid='solid-fuel-from-light-oil'
    goal=8*speed(fuel,am)
    solids=goal*ingredient(fuel,'solid-fuel')
    assert 4*speed(solid,CHEM)*result(solid,'solid-fuel')>=solids
    draw=solids*ingredient(solid,LIGHT)/result(solid,'solid-fuel')+goal*ingredient(fuel,LIGHT)
    def light(crude,reserve):
        cycles=crude/ingredient(a,CRUDE)
        cracked=(cycles*result(a,HEAVY)-reserve)/ingredient(h,HEAVY)
        return cycles*result(a,LIGHT)+cracked*result(h,LIGHT)
    field=sum([349874,249108,666349,425974,584194,430500,241375])/500
    assert field<volume and light(field,lube)>draw and light(volume*3/5,0)<draw
    assert speed(b,CHEM)*counts[b]*ingredient(b,LIGHT)>=light(volume,0)
    gas=field/ingredient(a,CRUDE)*result(a,GAS)+(light(field,lube)-draw)*result(b,GAS)/ingredient(b,LIGHT)
    sinks=sum(n*speed(r,CHEM)*ingredient(r,GAS) for n,r in [(3,'plastic-bar'),(1,'sulfur')])
    assert gas<=sinks
    print(f'At initial surveyed {field:.0f} crude/min and {lube:.0f} lubricant/min: '
          f'{light(field,lube):.0f} light available, {draw:.0f} used by {goal:.0f} rocket fuel, '
          f'{gas:.0f} gas/min if all surplus is cracked. Requires gas demand, coal and water.')


def district(saved):
    """Same four labels as kw_districts. No other surface district is changed."""
    from fk.layout.record import Layout
    from fk.geom.transform import Node
    from fk.api import place_into
    labels={'header':'kw_flightpath_crude', 'wells':'kw_wells',
            'distill':'kw_ignition_basic', 'dockRefining':'kw_ignition_core'}
    name='kw_district_oil'
    zone=Layout(name,Node(name),insts={t:InstRec(t,'module',0,0) for t in labels})
    for label,stem in labels.items():
        leaf=saved.get(stem) or read_layout(stem+'.fkp')
        zone=place_into(zone,leaf,0,0,prefix=label)
    return zone


def check(build=False):
    saved={}
    for l in (core(),reserve(),basic()):
        path=Path(l.name+'.fkp')
        if build:write_layout(l,str(path))
        assert path.read_text()==text.dumps(l),path
        saved[l.name]=read_layout(str(path))
    controls(saved)
    balance(saved)
    for f in ('kilnway.plan','kilnway-open.plan'):
        proposed=integrated(Path(f).read_text())
        assert integrated(proposed)==proposed
        parsed=parser.parse(proposed)
        parser.check(parsed)
        parser.check_names(parsed)
        for stem in SOURCES.values():
            if f=='kilnway.plan' or stem=='kw_ignition_reserve':assert proposed.count(stem+'.fkp')==1
    print('Both plans parsed and all names resolved.')
    zone=district(saved)
    controls({zone.name:zone,'kw_ignition_reserve':saved['kw_ignition_reserve']})
    electrical(proposed,{zone.name:zone,'kw_ignition_reserve':saved['kw_ignition_reserve']})


if __name__=='__main__':
    check('--build' in sys.argv)
