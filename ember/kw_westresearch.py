"""Belted west research, using the upper mine belt and two existing coal feeds."""
from pathlib import Path
from collections import Counter
from math import dist
import re
import sys
from fk.api import Catalog, Oracle, force, read_layout, read_reading
from kw_masonry import terrain
from kw_westbelts import compile_site

NAME='kw_westresearch'
RED='automation-science-pack'
GREEN='logistic-science-pack'
OUT=[(-93,24),(-104,32)]
CONNECTIONS=[((-126,49),(-127,47)),((-120,49),(-121,44)),((-114,49),(-111,49)),((-71,11),(-72,15)),((-127,54),(-124,55))]


def check(module,cat):
    """Use full plan coordinates, catalog footprints and the actual power graph."""
    from fk.planner import plan as parser
    from collections import defaultdict
    _,wet,_,known=terrain()
    poles={module.xy(e) for e in module.entities.values() if e.name=='small-electric-pole'}
    graph=defaultdict(set)
    for w in module.wires:
        a,b=[module.xy(module.entities[k]) for k in (w.a,w.b)]
        assert a in poles and b in poles and dist(a,b)<=7.5
        graph[a].add(b)
        graph[b].add(a)
    reached={q for _,q in CONNECTIONS}
    assert reached<=poles
    for _ in poles:
        reached.update({q for p in reached for q in graph[p]})
    assert reached==poles,poles-reached
    counts=Counter(e.name for e in module.entities.values())
    recipes=Counter()
    footprint=set()
    for e in module.entities.values():
        cells=set(module.cells(cat,e))
        assert cells.isdisjoint(footprint|wet)
        footprint.update(cells)
        assert all((x//32,y//32) in known for x,y in cells)
        assert all(any(max(abs(x-i),abs(y-j))<=54 for i,j in [(-106,47),(-56,41)]) for x,y in cells)
        if e.name in ('inserter','assembling-machine-1'):
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles for x,y in cells),module.xy(e)
        if e.name=='storage-chest':
            x,y=module.xy(e)
            assert (x,y) in OUT and -25<=x+106<25 and -25<=y-47<25
        if e.name=='assembling-machine-1':recipes[dict(e.attrs)['recipe']]+=1
    assert recipes==Counter({RED:6,GREEN:7,'iron-gear-wheel':2,'copper-cable':1,
                             'electronic-circuit':1,'inserter':1,'transport-belt':1})
    assert counts['stone-furnace']==20 and counts['inserter']==98 and counts['transport-belt']==319
    assert not any(counts[n] for n in ('splitter','underground-belt','long-handed-inserter'))
    for file in ('kilnway-open.plan','kilnway.plan'):
        text=Path(file).read_text()
        program=parser.parse(text)
        parser.check(program)
        parser.check_names(program)
        assert text.count('westResearch: paste '+NAME+'.fkp @0,0 ghosts strict')==1
        other={}
        def add(l,a=0,b=0):
            for e in l.entities.values():
                x,y=l.xy(e)
                if not (-132<=x+a<=-65 and -4<=y+b<=66):continue
                for i,j in l.cells(cat,e):
                    other[i+a,j+b]=e.name,l.dir(e) or 0
        add(read_reading('history90_layout.json').layout)
        for stem,x,y,tail in re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)',text):
            if stem!=NAME and 'on platform' not in tail:
                add(read_layout(stem+'.fkp'),int(x),int(y))
        assert not footprint.intersection(other),footprint.intersection(other)
        for a,b in CONNECTIONS:
            assert other[a][0]=='small-electric-pole' and dist(a,b)<=7.5
            assert 'wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper'%(*a,*b) in text
        for x in range(-126,-121):assert other[x,58]==('transport-belt',4)
        for x in range(-74,-70):assert other[x,12]==('transport-belt',0 if x==-74 else 12)
        assert other[-111,52]==('transport-belt',12)
        req=[l for l in text.splitlines() if l.startswith('  request @11,-1 ')]
        assert len(req)>=5
        for l in req:
            assert all(pack+'=' in l for pack in (RED,GREEN,'chemical-science-pack','military-science-pack'))
    print('Both plans checked, including all input tiles, power and science requests.',counts,recipes)


def breaks():
    from kw_nets_test import compiled, interrupt
    from kw_firstshift import signatures
    d,t,l=compiled('westresearch')
    assert len(d.nets)==14
    assert signatures(l)==signatures(read_layout(NAME+'.fkp'))
    # Single cuts on ore, cable, board, gear, inserter and both science lines.
    local=[(-5,31),(6,2),(10,3),(14,3),(12,5),(27,4),(17,13)]
    interrupt(d,t,l,[(x-120,y+19) for x,y in local])
    print(len(l.entities),'sites, 14 nets, seven cuts detected')


def trial(module):
    # Match the plan's input tiles. The extra arms, poles and chests replace
    # the upstream pits and power network. No injection inside the workshop.
    more=[]
    def put(n,x,y,d=None):
        more.append(module.entity('feed/'+str(len(more)),n,x,y,d,()))
    def belt(x,y,d):
        put('transport-belt',x,y,d)
    def arm(x,y,d):
        put('fast-inserter',x,y,d)
    sources=[]
    def supply(x,y,item,count):
        put('steel-chest',x,y)
        sources.append('{%s,%s,"%s",%s}'%(x,y,item,count))
    for x in range(-133,-121):
        belt(x,58,4)
    for i,x in enumerate((-133,-132,-131,-130)):
        s=1 if i%2 else -1
        arm(x,58+s,8 if s>0 else 0)
        supply(x,58+2*s,'iron-ore',1700)
    for x in range(-111,-106):
        belt(x,52,12)
    arm(-106,52,4)
    supply(-105,52,'coal',500)
    for x in range(-73,-64):
        belt(x,12,12)
    belt(-74,12,0)
    # The western lane turns north at the final ore pickup.
    for y,d,item,amount in [(11,8,'copper-ore',1800),(13,0,'coal',500)]:
        s=y-12
        belt(-65,y,d)
        arm(-65,y+s,0 if s<0 else 8)
        supply(-65,y+2*s,item,amount)
    for x,y in [(-132,56),(-131,60),(-107,53),(-67,10),(-67,14),(-71,11)]:
        put('small-electric-pole',x,y)
    return module.with_entities(add=more),sources


def lab(module):
    rig,sources=trial(module)
    with Oracle(research='none') as o:
        o.paste(rig)
        o._send("""local s=game.get_surface('oracle')
          for _,q in ipairs{"""+','.join(sources)+"""} do
            local box=s.find_entity('steel-chest',{q[1]+.5,q[2]+.5})
            assert(box.insert{name=q[3],count=q[4]}==q[4],q[3])
          end""")
        last=0
        for minute in (2,5,10,14):
            o.advance((minute-last)*3600)
            last=minute
            view=o.reading(None)
            seen={view.layout.xy(e):view.seen[k]for k,e in view.layout.entities.items()}
            def count(p,n):
                return sum(c for _,item,c in seen[p].holds if item==n)
            now=[count(p,n)for p,n in zip(OUT,(RED,GREEN))]
            print(minute,'minutes, red and green',now,flush=True)
            if minute==5:start=now
            if minute==10:
                rates=[(a-b)/5 for a,b in zip(now,start)]
                print('Rates per minute',rates)
            if minute>=10 and min(rates)<22:
                print('Furnaces',Counter(view.seen[k].doing for k,e in view.layout.entities.items() if e.name=='stone-furnace'))
                for p in ((-125,48),(-120,28),(-76,15),(-85,10),(-118,6),(-106,19),(-116,16),
                          (-116,22),(-112,22),(-108,22),(-104,22),(-100,22),(-110,9),(-99,29)):
                    print(p,seen[p].doing,seen[p].holds)
        assert min(rates)>=22 and min(now)>=250,(rates,now)


if __name__=='__main__':
    force(research='none')
    cat=Catalog.load()
    site=compile_site(cat,'--build' in sys.argv,NAME)
    check(site,cat)
    if '--cuts' in sys.argv:breaks()
    if '--lab' in sys.argv:lab(site)
