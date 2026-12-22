"""Compile the greenfield districts of Kilnway with FK's native hierarchy.

kilnway.plan is the reference list of tested component files and cross-links.
Only the component placements and power links come from it. The new campaign's
orders live in kilnway-open.plan and the robots can work on all districts.
"""
from kw_shopreach import REACH
from pathlib import Path
from collections import Counter,defaultdict
from dataclasses import replace
from functools import lru_cache
import sys,re
from fk.api import Catalog, read_layout, place_into, write_layout
from fk.geom.transform import Node
from fk.layout.record import Layout, InstRec, WireRec

ZONES={
    'works': 'bridge coal lead reach feed mill shopGrid steelrow cuMill south shop shopPort busPort coalPit',
    'eastIron': 'entry spur east1 east2 east3 oreReach eastOre oreline balanced',
    'service': 'minePort steelPort shore halfway wellPorts bluePort',
    'copper': 'n1 n2 n3 northpit',
    'industry': 'circuitBay circuits engineBay oilBay extension refineryshop motorsLine greenReturn motorReturn moreBoards eastBus blueBay chemLane gasBridge plastic',
    'oil': 'header wells distill dockRefining',
    'bulk': 'backhaul localSteel extraCu extraCopperMill moreOre secondMill secondOre westBoards eastBoards resinEast launchSpine redWorks plateFeeds yard',
    'mall': 'midHall midAdvancedMaterialProcessing2 midAdvancedMaterialProcessing midAutomation2 midBase midConstructionRobotics midEffectTransmission midElectricEnergyAccumulators midElectricEnergyDistribution1 midElectricEnergyDistribution2 midFluidHandling midGunTurret midLamp midLogisticRobotics midLogisticSystem midNuclearPower midRadar midRepairPack midRocketSilo midStarter midLandingPad midFoundations midSolarEnergy midSpacePlatformThruster midSpacePlatform midSteamPower midSteelProcessing midUraniumProcessing',
    'campus': 'school packSteel batteryLine airframes packRelay facultyFeed facultyPort pairedPacks faculty',
    'brick': 'fireBrick firePress stoneLine',
    'advanced': 'structures violetSupply violet goldSupply gold chipAcid chips processors propellant extraRed extraBlue alloyCopper alloyRoutes alloy productivityBank',
    'nuclear': 'eastClaim uranium uraniumAcid',
    'heavy': 'frontGate frontMill frontFuel frontGap frontPit frontTip eastMillOne eastMillTwo basinFuel basinNorth basinSouth highIronReach highIronTrunks cokePit ferrousPort ferrousGrid ferrousNorth ferrousCentre ferrousSouth castHead castWest metalway',
    'flight': 'dockBins dockWire dockOre dockPaving dockRamp dockHoses launchPads rocketFeed portBoards',
    'stone': 'masonPost1 masonPost2 masonPost3 masonPost4 masonPost5 masonPit masonWest masonEast masonSouth masonKiln',
    'utilities': 'bus steamWater boilerFuel steamOne steamTwo ironToChips labLine',
    'ridge': 'northClaim northTip',
}
# Operations such as replacing two occupied belts have to address exactly
# their own footprint. Leave those stamps separately addressable in FK.
INDIVIDUAL=set('shopPort busPort steelrow coal labLine uranium refineryshop shop bluePort blueBay secondMill cuMill midFluidHandling northClaim northTip east2 oreline minePort frontTip processors goldSupply highIronReach frontGap dockBins midRocketSilo midStarter midLandingPad midFoundations midSpacePlatform midSpacePlatformThruster masonPost5 motorsLine motorReturn wellPorts mill'.split())

@lru_cache(None)
def layout(name):
    return read_layout(name+'.fkp')

@lru_cache(None)
def furnace_readings():
    """Match a directionless game furnace to the FK stamp on the same four tiles.

    FK rotates the origin with a cell. Surveys always read a furnace facing
    north, so a quarter turn changes the key even though all tiles coincide.
    """
    cat=Catalog.load()
    result={}
    used=set()
    plan=Path('kilnway.plan').read_text()
    for stem,i,j,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' in tail:continue
        l=layout(stem)
        for e in l.entities.values():
            if e.name not in ('steel-furnace','stone-furnace'):continue
            q=(*l.xy(e),e.name)
            target=(q[0]+int(i),q[1]+int(j),e.name)
            used.add(target)
            if not l.dir(e):continue
            tiles=set(l.cells(cat,e))
            anchor=next(p for p in tiles if set(cat.cells(e.name,p,0))==tiles)
            source=(anchor[0]+int(i),anchor[1]+int(j),e.name)
            if source!=target:
                assert result.setdefault(source,target)==target
    assert not used.intersection(result)
    return result

def directives(src):
    tags={name for group in ZONES.values() for name in group.split()}
    stamps={}
    ties=[]
    keep=[]
    for m in re.finditer(r'^\[\n([\s\S]*?)^\]',src,re.M):
        ls=[s.strip() for s in m[1].splitlines() if s.strip() and not s.strip().startswith('#')]
        ps=[re.fullmatch(r'(\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+) ghosts strict',s) for s in ls]
        if not any(p and p[1] in tags for p in ps):continue
        for line,p in zip(ls,ps):
            if p:
                tag,name,x,y=p.groups()
                assert tag in tags and tag not in stamps,line
                stamps[tag]=(name,int(x),int(y))
            elif line.startswith('wire '):ties.append(line)
            else:assert line.startswith(('when ','at ')),line
        keep.append(m[0])
    assert tags==stamps.keys(),tags-stamps.keys()
    return stamps,ties,keep

def compile_zones(save=False):
    src=Path('kilnway.plan').read_text()
    stamps,ties,blocks=directives(src)
    cat=Catalog.load()
    which={}
    packs={}
    at={}
    positions={}
    count=Counter()
    for zone,part in ZONES.items():
        group='plant'+zone[0].upper()+zone[1:]
        name='kw_district_'+zone.lower()
        insts={t:InstRec(t,'module',stamps[t][1],stamps[t][2],0) for t in part.split() if t not in INDIVIDUAL}
        out=Layout(name,Node(name),insts=insts)
        for t in part.split():
            stem,x,y=stamps[t]
            l=layout(stem)
            which[t]=t if t in INDIVIDUAL else group
            count[zone]+=len(l.entities)
            for k,e in l.entities.items():
                a,b=l.xy(e)
                for i,j in l.cells(cat,e):
                    q=(i+x,j+y)
                    assert q not in positions,(q,positions.get(q),t)
                    positions[q]=t
                if e.name.endswith('electric-pole') or e.name=='substation':
                    at[a+x,b+y]=(which[t],t+'/'+k)
            if t not in INDIVIDUAL:
                out=place_into(out,l,x,y,prefix=t)
        if out.entities:packs[group]=out
    # Keep the coal field's trunk, poles and all electrical ties early. Its
    # five plastic-feed drills go with the boiler field, after western ore.
    from kw_infill import split_coal
    early=packs['plantWorks']
    _,drills=split_coal(layout(stamps['coalPit'][0]))
    assert stamps['coalPit'][1:]==(0,0)
    late=packs['plantUtilities']
    ids={'coalPit/'+k for k in drills.entities}
    assert ids<=early.entities.keys()
    moved={k:e for k,e in early.entities.items() if k in ids}
    assert not any(w.a in moved or w.b in moved for w in early.wires)
    assert not set(moved)&late.entities.keys()
    packs['plantWorks']=replace(early,entities={k:e for k,e in early.entities.items() if k not in ids})
    packs['plantUtilities']=place_into(replace(late,insts={**late.insts,'coalPit':early.insts['coalPit']}),
                                        drills,0,0,prefix='coalPit')
    def signature(l,k):
        e=l.entities[k]
        return l.xy(e),l.dir(e),e.name,dict(e.attrs)
    assert all(signature(packs['plantUtilities'],k)==signature(early,k) for k in moved)
    count['works']-=len(moved)
    count['utilities']+=len(moved)
    from kw_swarmdrive import advance
    advance(packs,count)
    links=defaultdict(list)
    external=[]
    for line in ties:
        a,b=[at.get((int(x),int(y))) for x,y in re.findall(r'@(-?\d+),(-?\d+)',line)]
        if a and b and a[0]==b[0] and a[0] in packs:
            assert line.endswith(' copper')
            links[a[0]].append(WireRec('0','copper',a[1],b[1]))
        else:external.append(line)
    for group,out in packs.items():
        out=replace(out,wires=out.wires+tuple(links[group]))
        path=out.name+'.fkp'
        if save or (group=='plantEastIron' and '--outpost' in sys.argv):write_layout(out,path)
        from fk.layout.text import dumps
        # FK also connects adjacent power networks across module boundaries.
        placed=read_layout(path)
        wanted,actual=map(lambda s:Counter(s.splitlines()),(dumps(out),dumps(placed)))
        assert not wanted-actual and all(l.startswith('w 0 copper ')for l in actual-wanted),path
        packs[group]=placed
    print(sum(count.values()),'placements in',len(stamps),'modules,',len(packs),'districts,',len(external),'external links')
    print(dict(count))
    return stamps,packs,which,external,blocks

# Compile one list per supply group. A cross-district copper wire belongs with
# the later of its two endpoints, including when a module moves between groups.
# "made" covers the force's entire history. The starting factory has made
# 3,574 belts, so the two new runs of 1,650 and 3,000 end at 5,224 and 6,574.
SCOUT = ('Spider construction on the eastern ore line', 'at 95m50s\n  when arrived kit-spider or time >= 96m30s', 'plantEastIron east2')
FACTORY = [
    ('Construction supplies', 'at 96m\n  when done scoutHome and (built westQuarry or made roboport >= 2 or time >= 112m)', 'plantWorks'),
    ('Eastern iron and bus relay', 'at 99m\n  when done plantWorks and ((built westQuarry and made roboport >= 3 and made stone-furnace >= 125) or built westBooster or time >= 114m)',
     'busPort coal steelrow mill cuMill oreline'),
    ('Power, lab feed and main workshop', 'when done mill and ((built westMix and built armSpan and made transport-belt >= 5224) or time >= 121m)',
     'shop plantUtilities labLine'),
    ('Circuits, engines and the second mill', 'when done plantUtilities and ((made roboport >= 5 and made transport-belt >= 6074) or time >= 126m)',
     'plantIndustry refineryshop motorsLine motorReturn blueBay secondMill'),
    # Six original ports and seven new ones. Reserve the only reachable links
    # to the shop and eastern iron before asking for outlying port construction.
    ('Northern copper and service ports', 'when done secondMill and (stands roboport >= 13 or time >= 132m)',
     'plantCopper northClaim plantService bluePort'),
    ('Full bus and outlying districts', 'when done secondMill and done bluePort and ((made roboport >= 10 and made transport-belt >= 6574) or time >= 135m)', '*'),
]
WAVES = [SCOUT, *FACTORY]
BEGIN='# Begin district orders'
END='# End district orders'

@lru_cache(None)
def ordered_sites():
    """Actual order by site, including partial transfers between districts."""
    section=Path('kilnway-open.plan').read_text().split(BEGIN)[1].split(END)[0]
    orders={}
    for label,stem,i,j in re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',section,re.M):
        stamp=layout(stem)
        for entity in stamp.entities.values():
            x,y=stamp.xy(entity)
            key=(x+int(i),y+int(j),entity.name)
            assert key not in orders,key
            orders[key]=label
    return orders

def release(compiled):
    stamps,packs,which,external,_=compiled
    remaining=list(dict.fromkeys(which.values()))
    remaining.remove('uranium')
    parts=[]
    poles={}
    for ix,(caption,gate,labels) in enumerate(WAVES):
        lines=['# '+caption, '[', '  '+gate]
        for t in (remaining[:] if labels=='*' else labels.split()):
            remaining.remove(t)
            if t in packs:
                l=packs[t]
                name,x,y=l.name,0,0
            else:
                name,x,y=stamps[t]
                l=layout(name)
            lines.append(f'  {t}: paste {name}.fkp @{x},{y} ghosts strict')
            for e in l.entities.values():
                if e.name.endswith('electric-pole') or e.name=='substation':
                    a,b=l.xy(e)
                    poles[a+x,b+y]=ix
        parts.append(lines)
    assert not remaining
    for line in external:
        ends=re.findall(r'@(-?\d+),(-?\d+)',line)
        # The arm shop and module shop have independent research requirements.
        # Their three ties stay next to the named completion checks in the plan.
        if any((int(x),int(y)) in {(103,64),(255,80),(258,75)} for x,y in ends):
            continue
        ix=max(poles.get((int(x),int(y)),0) for x,y in ends)
        parts[ix].append('  '+line)
    # Readiness events are independent, so a jump in output can release both.
    return '\n'.join([BEGIN]+[line for lines in parts for line in lines+[']']]+[END])

def check_early_power(plan):
    """Power both workshop ports and the bus port from the initial stamps."""
    from math import dist
    import json
    graph=defaultdict(set)
    poles={(42,44)}
    relays={}
    cat=Catalog.load()
    def tie(a,b):
        graph[a].add(b)
        graph[b].add(a)
    for tag in ('plantWorks','armWing','armSpan','eastPower'):
        stem=re.search(r'^  '+tag+r': paste ([\w-]+)\.fkp @0,0 ',plan,re.M)[1]
        l=layout(stem)
        for e in l.entities.values():
            if e.name.endswith('electric-pole'):poles.add(l.xy(e))
            if e.name=='roboport':relays[l.xy(e)]=l.cells(cat,e)
        for w in l.wires:
            if w.colour=='copper':tie(l.xy(l.entities[w.a]),l.xy(l.entities[w.b]))
    for line in plan.splitlines():
        if not line.startswith('  wire ') or not line.endswith(' copper'):continue
        a,b=[(int(x),int(y)) for x,y in re.findall(r'@(-?\d+),(-?\d+)',line)]
        if a in poles and b in poles:
            assert dist(a,b)<=7.5,line
            tie(a,b)
    live={(42,44)}
    while (more:=live.union(*(graph[p] for p in live)))!=live:live=more
    for tag in ('busPort','shopPort'):
        m=re.search(r'^  '+tag+r': paste kw_port\.fkp @(-?\d+),(-?\d+) ',plan,re.M)
        pos=tuple(map(int,m.groups()))
        relays[pos]=cat.cells('roboport',pos,0)
    assert relays.keys()=={REACH,(88,97),(127,88)}
    # Each port is in logistics range of its predecessor when it comes up.
    for a,b in [(REACH,(127,88)),(REACH,(88,97)),((33,41),REACH)]:
        assert max(abs(a[0]-b[0]),abs(a[1]-b[1]))<=50
    for q,tiles in relays.items():
        assert any(max(abs(x-i),abs(y-j))<=2 for x,y in tiles for i,j in live),q
    span=layout('kw_armspan')
    coords={span.xy(e) for e in span.entities.values()}
    assert coords<=live
    terrain=json.loads(Path('kw_rim_survey.json').read_text())
    for x,y in coords:
        assert [x//32,y//32] in terrain['chunks']
        assert not any(i<=x<=k and j==y for i,j,k in terrain['water'])
        assert not any(max(abs(x+.5-i),abs(y+.5-j))<2 for i,j,*_ in terrain['cliffs'])
    # Verify against all planned construction, including the later express wing.
    from fk.api import read_reading
    def clear(l,i,j):
        for e in l.entities.values():
            x,y=l.xy(e)
            if not (94<=i+x<=133 and 72<=j+y<=92):continue
            assert not coords.intersection((a+i,b+j) for a,b in l.cells(cat,e)),(l.name,e.name,x,y)
    clear(read_reading('history90_layout.json').layout,0,0)
    for stem,i,j,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if stem!='kw_armspan' and 'on platform' not in tail:clear(layout(stem),int(i),int(j))
    print('Early power reaches both shops and the bus relay before bulk construction.')

def check_priority():
    """Exercise the actual FK predicates on either side of each release."""
    from fk.planner.conditions import Look, parse_cond, holds
    gates=[]
    tokens=SCOUT[1].split('when ')[1].split()
    gate,n=parse_cond(tokens)
    assert n==len(tokens)
    for m,home,ok in [(96,False,False),(96,True,True),(97,False,True)]:
        assert holds(gate,Look(tick=m*3600,arrived={'kit-spider':home}))[0]==ok
    for _,spec,_ in FACTORY:
        tokens=spec.split('when ')[1].replace('(', ' ( ').replace(')', ' ) ').split()
        gate,n=parse_cond(tokens)
        assert n==len(tokens)
        gates.append(gate)
    start=3574
    def ready(group,minute,belts=0,ports=0,built=(),previous=True,furnaces=0,standing=6):
        required=('scoutHome', 'plantWorks', 'mill', 'plantUtilities', 'secondMill', 'secondMill bluePort')
        look=Look(tick=minute*3600,
                  made={'transport-belt':start+belts,'roboport':ports,'stone-furnace':47+furnaces},
                  stands={'roboport':standing},built=frozenset(built),
                  done=frozenset(required[group].split() if previous else []))
        return holds(gates[group],look)[0]
    assert FACTORY[0][1].startswith('at 96m') and FACTORY[0][2]=='plantWorks'
    # (88,97) is useful to the belt upgrade lines. The first east port and bus
    # relay already cover all of the early workshop and lab feed between them.
    assert not any("shopPort" in row[2].split() for row in WAVES[:-1])
    # Keep the first new port on the western pit even when steel arrives after 102m.
    assert not ready(0,107,ports=1)
    assert not ready(0,99,ports=2,previous=False) and not ready(0,112,previous=False)
    assert ready(0,96,ports=2) and ready(0,96,built=['westQuarry']) and not ready(0,110,ports=1) and ready(0,112)
    # The 90-minute factory has made 47 furnaces. Deliver enough for the
    # western rows and a third relay before competing for ore infrastructure.
    assert not ready(1,108,ports=3,furnaces=78)
    assert not ready(1,108,ports=2,furnaces=78,built=['westQuarry'])
    assert not ready(1,108,ports=3,furnaces=77,built=['westQuarry'])
    assert ready(1,108,ports=3,furnaces=78,built=['westQuarry'])
    assert not ready(1,109,ports=2) and ready(1,109,built=['westBooster'])
    assert ready(1,114) and not ready(1,114,previous=False)
    shops=['westMix','armSpan']
    assert not ready(2,120,1649,built=shops) and ready(2,120,1650,built=shops)
    assert not any(ready(2,120,3000,built=[s]) for s in shops)
    assert ready(2,121) and not ready(2,121,previous=False)
    assert not ready(4,131,ports=7,standing=12)
    assert ready(4,132,ports=6,standing=12) and not ready(4,132,previous=False)
    assert ready(4,120,ports=7,standing=13)
    assert not ready(4,150,standing=13,previous=False)
    for wave,limit,belt,ports in ((3,126,2500,5),(5,135,3000,10)):
        assert not ready(wave,limit-1,belt-1,ports)
        assert not ready(wave,limit-1,belt,ports-1)
        assert ready(wave,limit-1,belt,ports)
        assert not ready(wave,limit,belt,ports,previous=False)
        assert ready(wave,limit)
    print('District releases checked at the 90-minute baseline, production thresholds and time limits.')


def check_backbone(compiled):
    """Check what the robots can actually reach before the northern branch."""
    stamps,packs,_,_,_=compiled
    sites=defaultdict(set)
    for _,_,wave in WAVES[:5]:
        for tag in wave.split():
            l,x,y=(packs[tag],0,0) if tag in packs else (layout(stamps[tag][0]),*stamps[tag][1:])
            for k,e in l.entities.items():
                a,b=l.xy(e)
                sites[tag].add((a+x,b+y,e.name))
    ports={(x,y) for row in sites.values() for x,y,n in row if n=='roboport'}
    chain=[(33,41),REACH,(127,88),(148,40),(198,3),(248,-23)]
    assert ports==set(chain[1:]),ports
    def gap(a,b):return max(abs(a[0]-b[0]),abs(a[1]-b[1]))
    assert all(gap(a,b)<=50 for a,b in zip(chain,chain[1:]))
    assert len(sites['shop'])==298
    for target in sites['shop']:
        assert min(gap(target,q) for q in chain[1:3]) <= (25 if 'chest' in target[2] else 55),target
    extension=layout(stamps['bus'][0])
    assert len(extension.entities)==94
    for e in extension.entities.values():
        x,y=extension.xy(e)
        target=(x+stamps['bus'][1],y+stamps['bus'][2],e.name)
        assert target in sites['plantUtilities'] and min(gap(target,q) for q in chain[1:3])<=55,target
    print('The arm and bus relays cover all 298 shop positions and 94 bus connections.')


def check_supply(plan):
    """Test startup with all the nearby consumer workshops still incomplete."""
    from math import dist
    from fk.planner.conditions import Look, parse_cond, holds

    def track(line):
        block, = [s for s in re.findall(r'^\[\n([\s\S]*?)^\]',plan,re.M) if line in s]
        return [q.strip() for q in block.splitlines() if q.strip() and not q.strip().startswith('#')]

    restore = plan.index('restore: paste sproutarms.fkp')
    wave = plan.index('firstShift: paste ')
    assert plan.index('turn @19,34 inserter S') < plan.index('carry inserter 7 out @7,-1') < restore
    assert restore < plan.index('carry electronic-circuit 12 in @20,32') < wave
    assert 'when built restore or time >= 90m38s' in plan[restore:wave]
    assert track('pressArms: paste')[0]=='when have assembling-machine-2 >= 12 and have inserter >= 4'
    assert track('upgrade @-10,14 inserter')[1]=='when built pipeShop and have fast-inserter >= 1'
    assert 'recipe @8,2 assembling-machine-1 storage-tank' in plan
    assert 'recipe @4,2 assembling-machine-1 storage-tank' not in plan
    pickup = track('starterReach: paste')
    assert pickup[:2] == ['at 90m05s', 'starterReach: paste rangeeast.fkp @0,0 ghosts']
    assert len([s for s in pickup if s.startswith('wire ')]) == 2
    assert 'at 93m10s' in track('topCopperBin: decon')
    bank = track('bank: paste kw_scholar_steel.')
    assert bank[0]=='at 94m15s' and bank[1].startswith('bank: paste ')
    assert track('moveWest: decon')[:2]==['at 94m15s','when done starterReach and done copper']
    # At 101m30s the second fresh port is made but its delivery is still open.
    tokens=track('westBooster: paste')[0].split()[1:]
    gate,n=parse_cond(tokens)
    assert n==len(tokens)
    for standing,ordered,ok in [(7,True,False),(8,True,True),(8,False,False)]:
        state=Look(tick=101*3600+1800,made={'roboport':2},stands={'roboport':standing},
                   done=frozenset(['westQuarry'] if ordered else []))
        assert holds(gate,state)[0]==ok
    works=read_layout('kw_district_works.fkp')
    assert [works.xy(e) for e in works.entities.values() if e.name=='roboport']==[REACH]
    # A partially built red pickup, steel mill or shop has no bearing on the
    # electric feed from the standing starter grid.
    shop = track('machineFeed: paste')
    tie = 'wire @-50,41 small-electric-pole @-52,44 small-electric-pole copper'
    release = 'when (built westMix and made stone-furnace >= 85) or (made transport-belt >= 4774 and made inserter >= 2003) or time >= 105m'
    for label in ('machineFeed', 'frameIron', 'frameSteel', 'relaySteel'):
        order = track(label+': paste')
        assert release in order[:next(i for i,s in enumerate(order) if s.startswith(label+':'))]
    assert [s for s in shop[:shop.index(tie)] if s.startswith('when ')]==[release,'when done copper']
    machines = layout('kw_machinefeed')
    poles={machines.xy(e) for e in machines.entities.values() if e.name.endswith('electric-pole')}
    # The remote copper tap is a separate pair of poles with its own tie.
    feeders={(-52,44):(-50,41),(-61,8):(-63,8)}
    live=set(feeders)
    from fk.api import read_reading
    leading={l.xy(e) for l in (layout('forge2cu'),read_reading('history90_layout.json').layout)
             for e in l.entities.values() if e.name=='small-electric-pole'}
    for (x,y),(u,v) in feeders.items():
        assert (u,v) in leading and (x,y) in poles
        assert f'wire @{u},{v} small-electric-pole @{x},{y} small-electric-pole copper' in shop
        assert dist((x,y),(u,v))<=7.5
    graph=defaultdict(set)
    for w in machines.wires:
        if w.colour=='copper':
            a,b=(machines.xy(machines.entities[k]) for k in (w.a,w.b))
            graph[a].add(b)
            graph[b].add(a)
    while (more:=live.union(*(graph[p] for p in live)))!=live:live=more
    assert poles<=live,poles-live

    orders=track('at 98m30s\n  when have assembling-machine-1')
    assert orders[0]=='at 98m30s' and 'assembling-machine-1=3' in orders[2]
    tokens=orders[1].split()[1:]
    cond,n=parse_cond(tokens)
    assert n==len(tokens)
    def open_press(minute,stock,made):
        return holds(cond,Look(tick=minute*3600,stock={'assembling-machine-1':stock},
                              made={'assembling-machine-1':made}))[0]
    assert not open_press(99,4,102)
    assert open_press(99,5,102) and open_press(99,0,103) and open_press(101,0,73)
    print('Both steel rows, AM2 supply and western shop power are independent of missing arms.')


def verify():
    """Expand campaign orders against the reference and verify field ties."""
    compiled=compile_zones('--build' in sys.argv)
    stamps,packs,which,external,blocks=compiled
    source=Path('kilnway.plan').read_text()
    current=Path('kilnway-open.plan').read_text()
    block=release(compiled)
    if '--orders' in sys.argv:
        print(block)
        return
    check_priority()
    check_backbone(compiled)
    from kw_outrider import west_stops
    west_stops(current)
    assert 'when built motors\n  request @-20,-18 requester-chest engine-unit=10 electronic-circuit=18' in current
    check_supply(current)
    check_early_power(current)
    # Do not let a missing long arm hold the iron or port workshops.
    for gate,tag in [('at 95m\n  when done westRelay','westRow'),
                     ('when done westRow and done westBins','relaySteel'),
                     ('at 90m05s','portWorks')]:
        assert f'  {gate}\n  {tag}: paste ' in current,tag
    assert 'when done westBins\n  westPlug: decon -60,60,-60,60\n  when built westPlug\n  westLink: paste ' in current
    assert 'when research fast-inserter\n  armWing: paste kw_stores_arms.fkp ' in current
    assert 'when done westQuarry and stands roboport >= 8\n  westBooster: paste ' in current
    assert 'when built westBooster and done westDraw\n  releaseWestSteel: decon ' in current
    assert '  when built steel\n  upgrade @-24,59 ' in current
    assert '  when done bank\n  wire @-50,51 ' in current
    assert '  when built westDig and free inserter >= 1\n  clearDrillArm: decon ' in current
    assert block in current, 'Regenerate the district orders with --orders'
    for block in blocks:
        source=source.replace(block,'',1)
    def lines(s,kind):
        return Counter(line.strip() for line in s.splitlines() if re.match(kind,line.strip()))
    expect=lines(source,r'\w+: paste ')
    expect.update(f'{label}: paste {out.name}.fkp @0,0 ghosts strict' for label,out in packs.items())
    for t in INDIVIDUAL:
        name,x,y=stamps[t]
        expect[f'{t}: paste {name}.fkp @{x},{y} ghosts strict']+=1
    from kw_firstshift import orders
    orders(expect,current)
    actual=lines(current,r'\w+: paste ')
    assert actual==expect,(expect-actual,actual-expect)
    links=lines(source,'wire ')+Counter(external)
    active=lines(current,'wire ')
    assert links==active,(links-active,active-links)
    # FK's live built test compares raw origins. A rotated west furnace
    # reports a different origin even when the same four cells are occupied.
    assert not (set(packs)|{'westRow'}) & set(re.findall(r'\bbuilt (\w+)',current))
    for kind in (r'(?:\w+: )?research ',r'(?:\w+: )?(?:decon|upgrade|turn|recipe) '):
        assert lines(source,kind)==lines(current,kind),kind
    n=0
    for stem,end in re.findall(r'^  \w+: paste ([\w-]+)\.fkp (.*)$',current,re.M):
        if 'on platform' not in end:n+=len(layout(stem).entities)
    print(f'Campaign verified. {n} surface placements. {actual.total()} paste commands including orbit.')
    print('All original stamps, power links, research orders and physical changes accounted for.')

if __name__=='__main__':verify()
