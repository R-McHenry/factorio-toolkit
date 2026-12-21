"""Compile the greenfield districts of Kilnway with FK's native hierarchy.

kilnway.plan is the reference list of tested component files and cross-links.
Only the component placements and power links come from it. The new campaign's
orders live in kilnway-open.plan and the robots can work on all districts.
"""
from pathlib import Path
from collections import Counter,defaultdict
from dataclasses import replace
from functools import lru_cache
import sys,re
from fk.api import Catalog, read_layout, place_into, write_layout
from fk.geom.transform import Node
from fk.layout.record import Layout, InstRec, WireRec

ZONES={
    'eastIron': 'bridge coal lead reach entry spur east1 east2 east3 oreReach feed mill eastOre shopGrid steelrow oreline cuMill bus south shop backhaul localSteel',
    'service': 'shopPort busPort minePort steelPort shore halfway wellPorts bluePort',
    'copper': 'n1 n2 n3 northpit extraCu extraCopperMill',
    'industry': 'circuitBay circuits engineBay oilBay extension refineryshop motorsLine greenReturn motorReturn moreBoards eastBus blueBay chemLane gasBridge coalPit plastic',
    'oil': 'header wells distill dockRefining',
    'bulk': 'balanced moreOre secondMill secondOre westBoards eastBoards resinEast launchSpine redWorks plateFeeds yard',
    'mall': 'midHall midAdvancedMaterialProcessing2 midAdvancedMaterialProcessing midAutomation2 midBase midConstructionRobotics midEffectTransmission midElectricEnergyAccumulators midElectricEnergyDistribution1 midElectricEnergyDistribution2 midFluidHandling midGunTurret midLamp midLogisticRobotics midLogisticSystem midNuclearPower midRadar midRepairPack midRocketSilo midSolarEnergy midSpacePlatformThruster midSpacePlatform midSteamPower midSteelProcessing midUraniumProcessing',
    'campus': 'school packSteel batteryLine airframes packRelay facultyFeed facultyPort pairedPacks faculty',
    'brick': 'fireBrick firePress stoneLine',
    'advanced': 'structures violetSupply violet goldSupply gold chipAcid chips processors propellant extraRed extraBlue alloyCopper alloyRoutes alloy productivityBank',
    'nuclear': 'eastClaim uranium uraniumAcid',
    'heavy': 'frontGate frontMill frontFuel frontGap frontPit frontTip eastMillOne eastMillTwo basinFuel basinNorth basinSouth highIronReach highIronTrunks cokePit ferrousPort ferrousGrid ferrousNorth ferrousCentre ferrousSouth castHead castWest metalway',
    'flight': 'dockBins dockWire dockOre dockPaving dockRamp dockHoses launchPads rocketFeed portBoards',
    'stone': 'masonPost1 masonPost2 masonPost3 masonPost4 masonPost5 masonPit masonWest masonEast masonSouth masonKiln',
    'ridge': 'northClaim northTip',
}
# Operations such as replacing two occupied belts have to address exactly
# their own footprint. Leave those stamps separately addressable in FK.
INDIVIDUAL=set('uranium refineryshop shop bluePort blueBay secondMill cuMill midFluidHandling northClaim northTip east2 minePort frontTip processors goldSupply highIronReach frontGap dockBins midRocketSilo midSpacePlatform midSpacePlatformThruster masonPost5 motorsLine motorReturn wellPorts mill'.split())

@lru_cache(None)
def layout(name):
    return read_layout(name+'.fkp')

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
        if save:write_layout(out,path)
        from fk.layout.text import dumps
        # FK also connects adjacent power networks across module boundaries.
        placed=read_layout(path)
        wanted,actual=map(lambda s:Counter(s.splitlines()),(dumps(out),dumps(placed)))
        assert not wanted-actual and all(l.startswith('w 0 copper ')for l in actual-wanted),path
        packs[group]=placed
    print(sum(count.values()),'placements in',len(stamps),'modules,',len(packs),'districts,',len(external),'external links')
    print(dict(count))
    return stamps,packs,which,external,blocks

def verify():
    """Expand campaign orders against the reference and verify field ties."""
    stamps,packs,which,external,blocks=compile_zones('--build' in sys.argv)
    source=Path('kilnway.plan').read_text()
    current=Path('kilnway-open.plan').read_text()
    for block in blocks:
        source=source.replace(block,'',1)
    def lines(s,kind):
        return Counter(line.strip() for line in s.splitlines() if re.match(kind,line.strip()))
    expect=lines(source,r'\w+: paste ')
    expect.update(f'{label}: paste {out.name}.fkp @0,0 ghosts strict' for label,out in packs.items())
    for t in INDIVIDUAL:
        name,x,y=stamps[t]
        expect[f'{t}: paste {name}.fkp @{x},{y} ghosts strict']+=1
    actual=lines(current,r'\w+: paste ')
    assert actual==expect,(expect-actual,actual-expect)
    links=lines(source,'wire ')+Counter(external)
    active=lines(current,'wire ')
    assert links==active,(links-active,active-links)
    assert not set(packs) & set(re.findall(r'\bbuilt (\w+)',current))
    for kind in (r'(?:\w+: )?research ',r'(?:\w+: )?(?:decon|upgrade|turn|recipe) '):
        assert lines(source,kind)==lines(current,kind),kind
    n=0
    for stem,end in re.findall(r'^  \w+: paste ([\w-]+)\.fkp (.*)$',current,re.M):
        if 'on platform' not in end:n+=len(layout(stem).entities)
    print(f'Campaign verified. {n} surface placements. {actual.total()} paste commands including orbit.')
    print('All original stamps, power links, research orders and physical changes accounted for.')

if __name__=='__main__':verify()
