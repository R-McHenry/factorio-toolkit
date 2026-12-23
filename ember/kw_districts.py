"""Compile the greenfield districts of Kilnway with FK's native hierarchy.

kilnway.plan is the reference list of tested component files and cross-links.
Only the component placements and power links come from it. The new campaign's
orders live in kilnway-open.plan. Product availability and construction
backlogs open the next branches independently.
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
    'industry': 'circuitBay circuits engineBay oilBay extension refineryshop tubePlates motorsLine greenReturn motorReturn moreBoards eastBus bayPower blueBay chemLane gasBridge plastic',
    'oil': 'header wells distill dockRefining',
    'bulk': 'backhaul localSteel extraCu extraCopperMill moreOre secondMill secondOre westBoards eastBoards resinEast launchSpine redWorks plateFeeds yard',
    'mall': 'midHall midAdvancedMaterialProcessing2 midAdvancedMaterialProcessing midAutomation2 midBase midConstructionRobotics midEffectTransmission midElectricEnergyAccumulators midElectricEnergyDistribution1 midElectricEnergyDistribution2 midFluidHandling midGunTurret midLamp midLogisticRobotics midLogisticSystem midNuclearPower midRadar midRepairPack midRocketSilo midStarter midLandingPad midFoundations midSolarEnergy midSpacePlatformThruster midSpacePlatform midSteamPower midSteelProcessing midUraniumProcessing',
    'campus': 'school packSteel batteryLine airframes packRelay facultyFeed facultyPort pairedPacks faculty',
    'brick': 'fireBrick firePress stoneLine',
    'advanced': 'structures aggregate violetSupply violet goldSupply gold oreService chipAcid chips processors propellant extraRed extraBlue alloyCopper alloyRoutes alloy productivityBank',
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
    plan=Path('kilnway.plan').read_text(encoding='utf8')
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
    src=Path('kilnway.plan').read_text(encoding='utf8')
    stamps,ties,blocks=directives(src)
    cat=Catalog.load()
    which={}
    packs={}
    at={}
    positions={}
    count=Counter()
    for zone,part in ZONES.items():
        group='plant'+zone[0].upper()+zone[1:]
        # Keep the older compiled districts usable while an earlier field runs.
        changed=EXTRACT.intersection(part.split())
        name=('kw_supply_' if changed else 'kw_district_')+zone.lower()
        if zone=='advanced':name='kw_supply_processing'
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
        if (save and (out.name.startswith('kw_supply_') or not Path(path).exists())) or (group=='plantEastIron' and '--outpost' in sys.argv):
            write_layout(out,path)
        from fk.layout.text import dumps
        # FK also connects adjacent power networks across module boundaries.
        placed=read_layout(path)
        wanted,actual=map(lambda s:Counter(s.splitlines()),(dumps(out),dumps(placed)))
        # A new net in a wrapper also belongs in the assembled district.
        # Only refresh existing archives here when the hardware is unchanged.
        if '--nets' in sys.argv and wanted != actual:
            diff=(wanted-actual)+(actual-wanted)
            if any(row.startswith('net ') for row in diff):
                assert all(row.startswith('net ') or
                           (row.startswith('w 0 copper ') and actual[row]>wanted[row]) for row in diff),path
                write_layout(out,path)
                placed=read_layout(path)
                actual=Counter(dumps(placed).splitlines())
        assert not wanted-actual and all(l.startswith('w 0 copper ')for l in actual-wanted),path
        packs[group]=placed
    # Split the lab press from the general construction workshop. Its three
    # arms and machine follow the laboratory line. The bus and poles stay.
    from fk.layout.text import dumps
    early=layout(stamps['shop'][0])
    late=layout(stamps['labLine'][0])
    ids={k for k,e in early.entities.items() if early.xy(e) in {(118,83),(116,83),(116,84),(120,82)}}
    assert len(ids)==4 and not any(w.a in ids or w.b in ids for w in early.wires)
    assert all(stamps[tag][1:]==(0,0) for tag in ('shop','labLine'))
    assert early.insts.keys().isdisjoint(late.insts)
    late=replace(late,insts={**late.insts,**early.insts})
    lab=[late.entity(k,e.name,*early.xy(e),early.dir(e),e.attrs)
         for k,e in early.entities.items() if k in ids]
    for tag,body in [('shop',early.with_entities(remove=ids)),('labLine',late.with_entities(add=lab))]:
        name='kw_supply_'+tag.lower()
        out=replace(body,name=name)
        path=name+'.fkp'
        if save:write_layout(out,path)
        wanted,actual=map(lambda s:Counter(s.splitlines()),(dumps(out),dumps(read_layout(path))))
        if '--nets' in sys.argv and tag=='labLine' and wanted!=actual:
            # Refresh the standalone laboratory district under the same
            # geometry constraint as the packed districts above.
            delta=(wanted-actual)+(actual-wanted)
            assert all(row.startswith('net ') for row in delta),path
            write_layout(out,path)
            actual=Counter(dumps(read_layout(path)).splitlines())
        assert not wanted-actual and all(row.startswith('w 0 copper ') for row in actual-wanted),path
        stamps[tag]=(name,0,0)
    count['works']-=4
    count['utilities']+=4
    print(sum(count.values()),'placements in',len(stamps),'modules,',len(packs),'districts,',len(external),'external links')
    print(dict(count))
    return stamps,packs,which,external,blocks

# Each order contains only machines that can work together at this point.
# The full bill stays in the plan. There is no catch-all or time override for
# the campus, heavy works, research, late mall, isotope works or flight.
SCOUT = ('Spider crew and eastern iron', 'when done eastSurvey', 'plantEastIron east2')
FACTORY = [
    ('Construction supplies', 'at 96m\n  when done scoutHome and (built westQuarry or made roboport >= 2 or time >= 112m)', 'plantWorks'),
    ('Eastern iron and bus relay', 'at 99m\n  when done plantWorks and ((built westQuarry and made roboport >= 3 and made stone-furnace >= 125) or built westBooster or time >= 114m) and ghosts transport-belt <= 1000',
     'busPort coal steelrow mill cuMill oreline'),
    ('Belts, inserters, drills and assemblers', 'when done mill and stands roboport >= 9 and made transport-belt >= 5224 and ghosts transport-belt <= 1050',
     'shop plantUtilities'),
    ('Second iron line and construction yard', 'when done shop and stands roboport >= 11 and made transport-belt >= 6074 and ghosts transport-belt <= 1050',
     'secondMill plantBulk steelPort minePort'),
    ('Northern copper and smelting', 'when done secondMill and stands roboport >= 13 and research advanced-material-processing and ghosts transport-belt <= 950',
     'plantCopper northClaim extraCu extraCopperMill'),
    ('Green circuits, engines and oil equipment', 'when done plantCopper and made assembling-machine-2 >= 50 and ghosts assembling-machine-2 <= 10 and ghosts transport-belt <= 850',
     'plantIndustry refineryshop tubePlates motorsLine motorReturn shopPort'),
]
# A short independent wave for each usable product, with its own trigger.
# Waiting for a particular technology never stalls another branch.
LATER = [
    # Reuse the eastern mill in the starter research rows as soon as the
    # new construction shop has a separate belt and inserter line.
    ('Starter science belts and lab press', 'done shop and done westResearch', 'labLine'),
    ('Power across the blue bay', 'done plantIndustry', 'bayPower'),
    ('Oil, plastic and sulfur', 'done plantIndustry and stands roboport >= 13 and ghosts transport-belt <= 980',
     'plantService wellPorts plantOil dockHoses chemLane gasBridge plastic bluePort'),
    # The larger lines use opening recipes. Send their support and outputs
    # together. Only the second robot finisher consumes a later technology.
    ('Robots and batteries', 'done bluePort and stands roboport >= 14 and ghosts assembling-machine-2 <= 38',
     'plantCampus goldSupply'),
    ('Circuit banks', 'done plantOil and stands roboport >= 15 and ghosts transport-belt <= 1100',
     'westBoards eastBoards resinEast redWorks launchSpine'),
    ('Red circuit expansion', 'done redWorks and stands roboport >= 18 and ghosts transport-belt <= 1100',
     'extraRed oreService chipAcid'),
    ('Boiler field', 'done plantIndustry and stands roboport >= 18 and ghosts pipe <= 160', 'steamWater boilerFuel steamOne steamTwo'),
    # Six local red circuit assemblers use the construction circuit line.
    ('Chemical science', 'done plantOil and done motorsLine and done bayPower and stands roboport >= 14',
     'blueBay'),
    ('Brick and stone works', 'done plantIndustry and research advanced-material-processing and stands roboport >= 18 and ghosts transport-belt <= 700',
     'plantBrick plantStone masonPost5 aggregate'),
    ('Eastern construction relays', 'done plantIndustry and research land-mine and made land-mine >= 76 and stands roboport >= 20 and ghosts transport-belt <= 850',
     'northTip plantHeavy frontFuel frontGap frontPit frontTip highIronReach ferrousPort ferrousGrid'),
    ('Eastern copper mills and coal', 'done plantHeavy and built frontFuel and ghosts transport-belt <= 650',
     'eastMillOne eastMillTwo basinFuel cokePit metalway'),
    ('Eastern ore and copper supply', 'done plantHeavy and built frontPit and built frontGap and built ferrousPort and ghosts transport-belt <= 650',
     'basinNorth basinSouth ferrousNorth ferrousCentre ferrousSouth'),
    ('Outer iron and casting', 'done plantHeavy and built highIronReach and built ferrousPort and built frontGap and ghosts transport-belt <= 650',
     'highIronTrunks castHead castWest'),
    ('Extended laboratory', 'done blueBay and done plantCampus and flow chemical-science-pack >= 12/min and ghosts transport-belt <= 600',
     'facultyFeed facultyPort pairedPacks faculty'),
    ('Uranium supply', 'done plantOil and done plantCampus and done oreService and research uranium-mining', 'plantNuclear'),
    ('Processing units', 'done launchSpine and done oreService and research processing-unit', 'plantAdvanced processors'),
    ('Mall feeders', 'done launchSpine and research railway and research advanced-material-processing and ghosts transport-belt <= 600 and ghosts underground-belt <= 120',
     'plateFeeds plantMall midFluidHandling'),
    ('Concrete for the centrifuge and launch shops', 'done plantMall and done aggregate and done dockHoses and research concrete',
     'dockOre dockPaving dockRamp'),
    ('Modules', 'done plantAdvanced and research productivity-module', 'productivityBank violetSupply'),
    ('Light structures', 'done plantAdvanced and research low-density-structure', 'structures alloyCopper alloyRoutes alloy'),
    ('Rocket fuel', 'done plantOil and research rocket-fuel', 'propellant'),
    ('Production science', 'done violetSupply and done aggregate and research production-science-pack and research advanced-material-processing-2 and research railway', 'violet'),
    ('Utility science', 'done structures and done plantCampus and research utility-science-pack', 'gold'),
    ('Silo and launch supplies', 'done plantMall and done plantAdvanced and research rocket-silo and research concrete',
     'midRocketSilo midStarter midLandingPad midFoundations dockBins plantFlight'),
    ('Orbital construction', 'done plantFlight and research space-platform', 'midSpacePlatform'),
    ('Interplanetary engines', 'done midSpacePlatform and research space-platform-thruster', 'midSpacePlatformThruster'),
]
# These small recipe cells share the mall's feeders but need different unlocks.
MALL_TECH = {
    'midAdvancedMaterialProcessing2':'advanced-material-processing-2',
    'midEffectTransmission':'effect-transmission',
    'midElectricEnergyAccumulators':'electric-energy-accumulators',
    'midElectricEnergyDistribution1':'electric-energy-distribution-1',
    'midElectricEnergyDistribution2':'electric-energy-distribution-2',
    'midGunTurret':'gun-turret','midLamp':'lamp','midLogisticRobotics':'logistic-robotics',
    'midLogisticSystem':'logistic-system','midNuclearPower':'nuclear-power',
    'midRadar':'radar','midRepairPack':'repair-pack','midSolarEnergy':'solar-energy',
    'midUraniumProcessing':'uranium-processing',
}
WAVES = [SCOUT, *FACTORY] + [(name,'when '+gate,tags) for name,gate,tags in LATER]
WAVES += [('Mall · '+tech,'when done plantMall and research '+tech,tag) for tag,tech in MALL_TECH.items()]
# Reuse original modules where a district spans multiple releases.
EXTRACT={tag for _,_,tags in WAVES for tag in tags.split() if not tag.startswith('plant')}-INDIVIDUAL
INDIVIDUAL.update(EXTRACT)
BEGIN='# Begin district orders'
END='# End district orders'

@lru_cache(None)
def ordered_sites():
    """Actual order by site, including partial transfers between districts."""
    section=Path('kilnway-open.plan').read_text(encoding='utf8').split(BEGIN)[1].split(END)[0]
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
        for t in labels.split():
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
                    poles[a+x,b+y]=(ix,t)
        parts.append(lines)
    assert not remaining
    joins=defaultdict(list)
    for line in external:
        ends=re.findall(r'@(-?\d+),(-?\d+)',line)
        # The arm shop and module shop have independent research requirements.
        # Their three ties stay next to the named completion checks in the plan.
        if any((int(x),int(y)) in {(103,64),(255,80),(258,75)} for x,y in ends):
            continue
        endpoints=sorted({poles[int(x),int(y)] for x,y in ends if (int(x),int(y)) in poles})
        if len({ix for ix,t in endpoints})>1:
            # Independent gates need the actual endpoints, even when a side
            # branch unlocks before an earlier group in the source file.
            joins[tuple(t for ix,t in endpoints)].append('  '+line)
        else:
            ix=endpoints[0][0] if endpoints else 0
            parts[ix].append('  '+line)
    for tags,links in joins.items():
        parts.append(['[','  when '+' and '.join('done '+t for t in tags),*links])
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
    # Reaching the west stop can satisfy 'arrived' even if the iron
    # patch is still ungenerated. The marker follows the actual east leg.
    for m,arrived,survey in [(95,True,False),(98,True,False),(120,False,False),(97,True,True)]:
        look=Look(tick=m*3600,arrived={'kit-spider':arrived},
                  done=frozenset(['eastSurvey'] if survey else []))
        assert holds(gate,look)[0]==survey
    for _,spec,_ in FACTORY:
        tokens=spec.split('when ')[1].replace('(', ' ( ').replace(')', ' ) ').split()
        gate,n=parse_cond(tokens)
        assert n==len(tokens)
        gates.append(gate)
    def ready(group,minute=300,belts=0,ports=0,built=(),previous=True,furnaces=0,standing=6,ghosts=0,am2=22,amGhosts=0,am2Ghosts=0,tech=()):
        required=('scoutHome','plantWorks','mill','shop','secondMill','plantCopper')
        look=Look(tick=minute*3600,
                  made={'transport-belt':3574+belts,'roboport':ports,'stone-furnace':47+furnaces,'assembling-machine-2':am2},
                  ghosts={'transport-belt':ghosts,'assembling-machine-1':amGhosts,'assembling-machine-2':am2Ghosts},
                  stands={'roboport':standing},built=frozenset(built),researched=frozenset(tech),
                  done=frozenset([required[group]] if previous else []))
        return holds(gates[group],look)[0]
    assert ready(0,96,ports=2) and ready(0,96,built=['westQuarry']) and not ready(0,110,ports=1) and ready(0,112)
    assert ready(1,108,ports=3,furnaces=78,built=['westQuarry']) and not ready(1,108,ports=3,furnaces=77,built=['westQuarry'])
    assert ready(1,114) and not ready(1,114,previous=False)
    assert ready(1,114,ghosts=1000) and not ready(1,114,ghosts=1001)
    assert not ready(2,belts=1650,standing=9,ghosts=1051)
    assert ready(2,belts=1650,standing=9,ghosts=1050) and not ready(2,belts=1649,standing=9)
    assert ready(3,belts=2500,standing=11,ghosts=1050) and not ready(3,belts=2500,standing=11,ghosts=1051)
    assert ready(4,standing=13,tech=['advanced-material-processing']) and not ready(4,standing=13)
    # At 145m the old condition rejected a free AM2 line because 44 AM1s
    # were missing elsewhere. The next shop wave takes 28 AM2s, the campus
    # can start with up to 38 pending. Leave room for all 28 at release.
    assert ready(5,standing=18,am2=76,amGhosts=44,ghosts=74)
    assert ready(5,standing=13,am2=50,amGhosts=60,am2Ghosts=10,ghosts=850)
    assert not ready(5,standing=13,am2=50,am2Ghosts=11)
    assert not ready(5,standing=13,am2=49)
    assert not ready(5,standing=13,am2=50,ghosts=851)
    assert all(not ready(i) for i in range(2,len(gates)))
    assert all('*' not in tags and 'time ' not in gate for _,gate,tags in WAVES[3:])
    assert all('plantAdvanced' not in tags and 'plantMall' not in tags and 'blueBay' not in tags for _,_,tags in WAVES[:7])
    print('Construction backlog gates checked. Late branches have no clock fallback.')


def check_releases(compiled):
    """Check every assigned district recipe against the actual opening and FK gates."""
    from kw_window import read
    from fk.planner.conditions import parse_cond
    import json
    stamps,packs,_,_,_=compiled
    starting=set(read('kw_foundry155')[90*3600]['research'][2])
    tech=json.loads(Path('../fk/facts/data/research.json').read_bytes())['technologies']
    unlocks=defaultdict(set)
    for name,data in tech.items():
        for item in data.get('unlocks',[]):unlocks[item].add(name)
    # The spider emits this marker before the first district order. It
    # establishes chart coverage and adds no research unlocks.
    from kw_outrider import west_stops
    west_stops(Path('kilnway-open.plan').read_text(encoding='utf8'))
    ready={'eastSurvey':starting}
    first=0
    for i,(name,spec,labels) in enumerate(WAVES):
        tests=spec.split('when ')[1].replace('(',' ( ').replace(')',' ) ').split()
        _,n=parse_cond(tests)
        assert n==len(tests),(name,tests[n:])
        # Each later district has a conjunction of positive tests. The only
        # alternatives belong to the initial placement of ore infrastructure.
        if i>=3:assert 'or' not in tests and 'time' not in tests
        known=starting.copy()
        if 'or' not in tests:
            for tag in re.findall(r'done (\w+)',spec):
                if tag=='westResearch':continue
                assert tag in ready,(name,tag)
                known.update(ready[tag])
            known.update(re.findall(r'research ([\w-]+)',spec))
        for label in labels.split():
            assert label not in ready
            ready[label]=known
            site=packs[label] if label in packs else layout(stamps[label][0])
            if i<7:first+=len(site.entities)
            for e in site.entities.values():
                recipe=dict(e.attrs).get('recipe')
                if not recipe:continue
                assert not unlocks[recipe] or known & unlocks[recipe],(name,label,recipe,unlocks[recipe])
                if i<7:
                    assert recipe!='lab' and not recipe.endswith('-science-pack'),(label,recipe)
                    assert not unlocks[recipe] or starting & unlocks[recipe],(label,recipe)
    # Keep distant belt demand off the active queue until the relay chain
    # reaches that section. Building a remote relay still needs a local crew.
    late={k:g for _,g,labels in WAVES for k in labels.split()}
    for tag in ('plantCampus','goldSupply','redWorks','extraRed'):
        assert not re.search(r'\bresearch |\b(?:blueBay|plantAdvanced|gold|structures|plantMall)\b',late[tag]),tag
        assert ready[tag] <= starting | {'advanced-material-processing'},tag
    assert late['bayPower']=='when done plantIndustry'
    assert late['labLine']=='when done shop and done westResearch'
    assert late['goldSupply']==late['plantCampus']
    assert late['oreService']==late['chipAcid']==late['extraRed']
    for group,count in [('plantIndustry',28),('extraRed',24)]:
        tags=next(labels.split() for _,_,labels in WAVES if group in labels.split())
        machines=Counter(e.name for t in tags for e in
                         (packs[t] if t in packs else layout(stamps[t][0])).entities.values())
        assert machines['assembling-machine-2']==count and not machines['assembling-machine-1']
        assert 'ghosts assembling-machine-1' not in late[group]
    assert 'done oreService' in late['plantNuclear'] and 'processing-unit' not in late['plantNuclear']
    assert all('done '+tag in late['blueBay'] for tag in ('plantOil','motorsLine','bayPower'))
    assert all(tag not in late['blueBay'] for tag in ('plantCampus','redWorks'))
    assert late['dockHoses']==late['plantOil'] and late['aggregate']==late['plantBrick']
    assert late['dockOre']==late['dockPaving']==late['dockRamp']
    assert 'rocket-silo' not in late['dockPaving'] and 'research concrete' in late['dockPaving']
    assert 'research processing-unit' in late['processors'] and 'research utility-science-pack' in late['gold']
    assert len(packs['plantHeavy'].entities)==22
    for job,relay in (('eastMillOne','frontFuel'),('metalway','frontFuel'),
                      ('basinNorth','frontPit'),('ferrousCentre','ferrousPort'),
                      ('highIronTrunks','highIronReach'),('castWest','frontGap')):
        assert 'built '+relay in late[job] and late[job]!=late['plantHeavy']
    print(first,'construction placements across the first seven orders. All district recipe unlocks checked.')


def check_backbone(compiled):
    """Check what the robots can actually reach before the northern branch."""
    stamps,packs,_,_,_=compiled
    sites=defaultdict(set)
    for _,_,wave in WAVES[:4]:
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
    assert len(sites['shop'])==294
    for target in sites['shop']:
        assert min(gap(target,q) for q in chain[1:3]) <= (25 if 'chest' in target[2] else 55),target
    extension=layout(stamps['bus'][0])
    assert len(extension.entities)==94
    for e in extension.entities.values():
        x,y=extension.xy(e)
        target=(x+stamps['bus'][1],y+stamps['bus'][2],e.name)
        assert target in sites['plantUtilities'] and min(gap(target,q) for q in chain[1:3])<=55,target
    print('The arm and bus relays cover all 294 shop positions and 94 bus connections.')

    # Neither the late mall nor a completed northern perimeter supplies
    # construction coverage for the acid line or the uranium drills.
    bridge=layout('kw_orebridge')
    def positions(l,kind):return {l.xy(e) for e in l.entities.values() if e.name==kind}
    posts=[(251,42),(298,56),(340,56),(381,87),(423,78)]
    assert positions(bridge,'roboport')==set(posts[1:3])
    assert positions(packs['plantNuclear'],'roboport')==set(posts[3:])
    assert all(gap(a,b)<=50 for a,b in zip(posts,posts[1:]))
    for l in [bridge,packs['plantNuclear'],layout(stamps['uranium'][0])]:
        for e in l.entities.values():
            assert min(gap(l.xy(e),p) for p in posts+[(251,89)])<55,l.xy(e)
    assert gap((148,40),(127,18))<=50
    for x in range(109,143):
        assert gap((127,18),(x,-35))<55
    poles=positions(bridge,'small-electric-pole')
    assert poles=={(x,59) for x in range(279,378,7)}
    assert len(bridge.wires)==14 and (272,59) in positions(layout(stamps['oreService'][0]),'small-electric-pole')
    assert (378,65) in positions(packs['plantNuclear'],'small-electric-pole')
    print('The acid feeds and all 130 mine sites have construction coverage before the late mall.')


def check_supply(plan):
    """Test startup with all the nearby consumer workshops still incomplete."""
    from math import dist
    from fk.planner.conditions import Look, parse_cond, holds

    def track(line):
        block, = [s for s in re.findall(r'^\[\n([\s\S]*?)^\]',plan,re.M) if line in s]
        return [q.strip() for q in block.splitlines() if q.strip() and not q.strip().startswith('#')]

    # A manufacturing unlock must never block equipment already in storage.
    from kw_window import read
    supply=read('kw_foundry155')[90*3600]['stock']
    turbines=track('turbines: paste kw_turbinepair.fkp')
    assert turbines[:2]==['at 98m','turbines: paste kw_turbinepair.fkp @0,0 ghosts strict']
    bank=Counter(e.name for e in layout('kw_turbinepair').entities.values())
    for name in ['steam-turbine','heat-exchanger','heat-pipe']:
        assert 0<bank[name]<=supply[name],(name,bank[name],supply[name])
    print('The first reactor extension can use the opening stock of nuclear equipment.')
    restore = plan.index('restore: paste sproutarms.fkp')
    wave = plan.index('firstShift: paste ')
    assert plan.index('turn @19,34 inserter S') < plan.index('carry inserter 7 out @7,-1') < restore
    # The exchange and its feeder need only long arms. They can reserve
    # their belts immediately, leaving the ordinary arms for restore.
    assert plan.index('armExchange: paste') < wave < restore
    assert not any(e.name=='inserter' for e in layout('kw_firstshift_iron').entities.values())
    assert restore < plan.index('carry electronic-circuit 12 in @20,32')
    assert 'when built restore or time >= 90m38s' in plan[restore:plan.index(BEGIN)]
    assert track('pressArms: paste')[0]=='when have assembling-machine-2 >= 12 and have inserter >= 4'
    assert track('upgrade @-10,14 inserter')[1]=='when built pipeShop and have fast-inserter >= 1'
    assert 'recipe @8,2 assembling-machine-1 storage-tank' in plan
    assert 'recipe @4,2 assembling-machine-1 storage-tank' not in plan
    pickup = track('starterReach: paste')
    assert pickup[:2] == ['at 90m05s', 'starterReach: paste rangeeast.fkp @0,0 ghosts']
    assert len([s for s in pickup if s.startswith('wire ')]) == 2
    assert 'at 93m10s' in track('topCopperBin: decon')
    bank = track('bank: paste kw_scholar_steel.')
    opening=track('secondFeed: paste')
    assert opening==['when done millCrew','secondFeed: paste kw_steelcut.fkp @0,0 ghosts strict',
                     'when built secondFeed','turn @-42,55 transport-belt N',
                     'turn @-41,62 transport-belt N','turn @-39,62 transport-belt S']
    assert track('steelLift: paste')[:2]==['when done bank','steelLift: paste kw_researchdrive.fkp @0,0 ghosts strict']
    assert bank[0]=='at 91m40s' and bank[1].startswith('bank: paste ') and bank[2]=='at 94m25s'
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
    assert track('relaySteel: paste')[0]=='when done westRow and done westBins'
    assert track('westPort: paste')[0]=='when done relaySteel and done westLink'
    assert track('portChips: paste')[:2]==['at 94m','when done starterReach and done redOre']
    for label in ('frameIron', 'frameSteel'):
        order = track(label+': paste')
        assert release in order[:next(i for i,s in enumerate(order) if s.startswith(label+':'))]
    assert shop[shop.index('machineFeed: paste kw_machinefeed.fkp @0,0 ghosts strict')-1]=='at 94m'
    assert [s for s in shop[:shop.index(tie)] if s.startswith('when ')]==['when done copper']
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
    kiln=[line for line in plan.splitlines() if line.startswith('on bricks')]
    assert len(kiln)==4
    for line,x in zip(kiln,(70,72,74,76)):
        test=line.split(' when ')[1].split(' do ')[0].replace('(',' ( ').replace(')',' ) ').split()
        cond,n=parse_cond(test)
        assert n==len(test) and line.endswith(f'carry stone-brick 18 out @{x},6')
        # The 2h39 survey had four full kilns and only 43 walls.
        for walls,stock,orders,ok in [(43,0,0,True),(43,100,0,False),(110,0,0,False),(110,0,1,True)]:
            actual=Look(tick=159*3600,finished={(x,6):100},stock={'stone-brick':stock},
                        made={'stone-wall':walls},ghosts={'steel-furnace':orders})
            assert holds(cond,actual)[0]==ok
    print('Both steel rows, AM2 supply and western shop power are independent of missing arms.')


def verify():
    """Expand campaign orders against the reference and verify field ties."""
    compiled=compile_zones('--build' in sys.argv)
    stamps,packs,which,external,blocks=compiled
    source=Path('kilnway.plan').read_text(encoding='utf8')
    current=Path('kilnway-open.plan').read_text(encoding='utf8')
    block=release(compiled)
    if '--orders' in sys.argv:
        print(block)
        return
    check_priority()
    check_releases(compiled)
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
    assert '  when built westDig and built westNorth and free inserter >= 1\n  clearDrillArm: decon ' in current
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
