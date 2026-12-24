"""A self-contained view of the FK plan with named modules and actual footprints."""
import json,re
from pathlib import Path
from functools import lru_cache
from fk.api import Catalog,read_layout
from kw_window import structures


def data():
    from kw_districts import ordered_sites,ZONES,INDIVIDUAL,WAVES
    orders=ordered_sites()
    components={tag for group in ZONES.values() for tag in group.split()}
    plan=Path("kilnway.plan").read_text()
    cat=Catalog.load()
    rows=[]
    names=[]
    sites=[]
    later={(int(x),int(y),kind):item for x,y,kind,item in re.findall(r'^  recipe @(-?\d+),(-?\d+) ([\w-]+) ([\w-]+)$',plan,re.M)}
    for label,stem,i,j,suffix in re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' in suffix:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            tiles=l.cells(cat,e)
            x=min(a for a,b in tiles)
            y=min(b for a,b in tiles)
            w=1+max(a for a,b in tiles)-x
            h=1+max(b for a,b in tiles)-y
            recipe=dict(e.attrs).get('recipe','')
            if stem.startswith('kw_ordnance_') and not recipe:
                u,v=l.xy(e)
                recipe=later.get((u+int(i),v+int(j),e.name),'')
            u,v=l.xy(e)
            # The reserve stamp revisits four inserters after district construction.
            order=orders.get((u+int(i),v+int(j),e.name)) if label in components else None
            key=(label,stem,e.name,recipe,l.dir(e) or 0,order)
            if key not in names:names.append(key)
            rows.append((x+int(i),y+int(j),w,h,names.index(key)))
            sites.append((u+int(i),v+int(j),e.name))
    assert sum(names[k][3]=='production-science-pack' for *_,k in rows)==12
    assert sum(names[k][3]=='utility-science-pack' for *_,k in rows)==12
    from kw_rim import contains,loops
    terrain=json.loads(Path('kw_rim_survey.json').read_text())
    terrain['nests']=[v for v in terrain['nests'] if contains(*v[:2])]
    terrain['ring']=sum(map(len,loops()))
    terrain['posts']=sum(names[k][2]=='roboport' and names[k][1].startswith('kw_rim_') for *_,k in rows)
    from kw_inland import gaps
    from fk.api import read_reading
    base=read_reading('history90_layout.json').layout
    terrain['inherited']=[base.xy(e) for e in base.entities.values()
                          if e.name=='roboport' and base.xy(e) not in ((-7,38),(-33,34))]
    original=set(terrain['inherited'])
    extra=set()
    for x,y,w,h,k in rows:
        if names[k][2]=='roboport':
            group=extra if names[k][1].startswith('kw_rim_spur') else original
            group.add((x+2,y+2))
    terrain['inland']=len(extra)
    ground,n,missing=gaps(original)
    assert gaps(original|extra)[1]==0
    terrain.update(ground=ground,blind=n,spans=[])
    for x,y in missing:
        if terrain['spans'] and terrain['spans'][-1][1:]==[y,x]:
            terrain['spans'][-1][2]+=1
        else:
            terrain['spans'].append([x,y,x+1])
    terrain['planned']=len(rows)
    # Use the same labels as the compiler. Keep independently ordered stamps
    # (especially the western chain and uranium) separate from the district orders.
    owners={label:label if label in INDIVIDUAL else 'plant'+zone[0].upper()+zone[1:]
            for zone,labels in ZONES.items() for label in labels.split()}
    unopened=set(owners.values())-{'uranium'}
    from kw_outrider import stops,west_stops
    campaign=Path('kilnway-open.plan').read_text()
    terrain['shuttle']=stops(campaign)
    terrain['pitRoute']=west_stops(campaign)
    terrain['waves']=[]
    for caption,gate,order in WAVES:
        tags=set(order.split())
        assert tags and tags<=unopened
        unopened-=tags
        keys={k for k,key in enumerate(names) if key[5] in tags}
        count=sum(k in keys for *_,k in rows)
        assert count
        terrain['waves'].append(dict(label=caption,keys=sorted(keys),count=count,gate=" ".join(gate.split())))
    assert not unopened and len(orders)==sum(group["count"] for group in terrain["waves"])
    assert sum(group['count'] for group in terrain['waves'])==sum(
        names[k][0] in owners and names[k][0]!='uranium' for *_,k in rows)
    releases=set().union(*(set(order.split()) for _,_,order in WAVES[:7]))
    assert sum(group['count'] for group in terrain['waves'][:7])==3913
    priority={'turbines','southTie','study'}
    priority.update(('speedway pressOre pressCross steelLift driveRelay driveCell driveMotor driveFrames plateBuffer hatchery hatchJoin hatchTip oilKit copperPass boardBridge pipeShop westRelay westQuarry westRoad westPort westBooster portBend westBlanks wingBridge drillMetal motorQueue motorSteelLine quarrySeven hiveFuel upperCopper pitCrew grid wireAssist westDig westNorth wellPipe westMix westRow westBins westLink westFuel coalHopper bankFuel rowFuel northCopperRow eastPower motorIron blueTail linePress drillCircuits westCoal westTunnels coalReserve primeCore techGears cratePress machineFeed machineStore pitFuel spentBin portChips '
                     'relaySteel bank portWorks westBuffer primeMetals armWing armSpan robotBoards '
                     'frameLift poleWire lineStore westGearHands wirePlate amFeed westDraw copperInfill prime pressArms foundryArms foundryFast pressFeed starterReach beltMill westBelts redOre redOverflow redSpur steamIron caseShop poleFeed caseFeed pitLift enginePipe copperExport').split())
    terrain['priority']=[i for i,key in enumerate(names) if key[5] in releases or (key[5] is None and key[0] in priority)]
    # Keep the field layers useful around the inherited mall. Recipes in
    # the 90-minute save may have been reassigned, so use live inventory.
    known=set(sites)
    for e in base.entities.values():
        u,v=base.xy(e)
        if not (e.name.startswith('assembling-machine-') or e.name.endswith('-furnace')
                or e.name.endswith('-chest') or e.name=='chemical-plant'):continue
        kinds=[e.name]
        if e.name=='assembling-machine-1':kinds.append('assembling-machine-2')
        if e.name=='stone-furnace':kinds.append('steel-furnace')
        for n in kinds:
            if (u,v,n) in known:continue
            known.add((u,v,n))
            direction=base.dir(e) or 0
            foot=list(cat.cells(n,(u,v),direction))
            x=min(a for a,b in foot)
            y=min(b for a,b in foot)
            tag=('Existing site','history90_layout',n,'',direction)
            if tag not in names:names.append(tag)
            rows.append((x,y,1+max(a for a,b in foot)-x,1+max(b for a,b in foot)-y,names.index(tag)))
            sites.append((u,v,n))
    terrain['surveys']=survey_layers(sites)
    # Measure the same seven orders in every complete field survey, including
    # runs that released them alongside the later districts. Partial views
    # cannot establish which buildings are missing across the whole base.
    early=[i for i,(*_,k) in enumerate(rows[:terrain['planned']]) if names[k][5] in releases]
    assert len(early)==len({sites[i] for i in early})==3913
    terrain['earlyTotal']=len(early)
    for layer in terrain['surveys']:
        if layer.get('wholeMap'):
            layer['earlyStanding']=sum(layer['state'].get(i)==1 for i in early)
    terrain['supply']=supply_rows()
    terrain['progress']=district_progress(names,rows,sites,terrain)
    terrain['origins']={idx:(u,v) for idx,((x,y,*_),(u,v,n)) in enumerate(zip(rows,sites)) if (x,y)!=(u,v)}
    return names,rows,terrain

@lru_cache(None)
def scope():
    # All histories in one atlas use the identical set of present-day sites.
    from kw_acceptance import sites
    return sites()


# New openings share the same views, production table and map labels.
TIMELINE='kw_mainworks150'
REVISED='kw_shift120'
CAMPAIGN='kw_forward240'
WEST='kw_westscience240'
EXTENDED='kw_westscience300'
ARRIVE='kw_arrival100'
CREW='kw_coppercrew120'
HANDS='kw_ironhands120'
SOUTH='kw_southlead98'
SWARM='kw_swarmworks240'
BRIDGE='kw_orebridge300'
COPPER='kw_copperlink300'
SUPPLY='kw_reach300'
GRID='kw_gridworks300'
LIMITED='kw_supply300'
SHIELD='kw_ironshield300'
CAMPAIGNS=(SOUTH,SWARM,ARRIVE,CREW,HANDS,BRIDGE,COPPER,SUPPLY,SHIELD,GRID,LIMITED,EXTENDED,WEST,CAMPAIGN)
TRACKED=(*CAMPAIGNS,TIMELINE,REVISED,'kw_firelane128','kw_drillshop122','kw_westcrew136','kw_pitworks124','kw_portpair118','kw_fastarms132','kw_presscrew124')
OPENINGS={
    SOUTH:'South iron row before copper',
    SWARM:'Robot workshops first',
    ARRIVE:'Eastern mine after arrival',
    CREW:'Copper service by spider',
    HANDS:'Western iron pickups',
    BRIDGE:'Construction first with three extra relays',
    COPPER:'Eastern relays and copper deliveries',
    SUPPLY:'Construction first with eastern relays',
    SHIELD:'Full release with early mine supply',
    GRID:'Construction first with turbine bank',
    LIMITED:'Construction first without turbine bank',
    EXTENDED:'Western research to 5h00',
    WEST:'Western research workshop',
    CAMPAIGN:'Full district deployment',
    TIMELINE:'Quarry, west bank and bus',
    REVISED:'Original AM2 feeder and early arms',
    'kw_presscrew124':'Direct machine collection',
    'kw_fastarms132':'Fast inserters before steel furnaces',
    'kw_portpair118':'Early starter port orders',
    'kw_pitworks124':'Western mine first',
    'kw_westcrew136':'Western mine after scouting',
    'kw_drillshop122':'Early circuit shop for drills',
    'kw_firelane128':'Direct coal for the belt mill',
    'kw_westworks119':'Direct furnace feed trial',
    'kw_shuttle113':'Mobile mine and reload',
    'kw_prospector100':'Mobile mine crew and AM2 feed',
    'kw_trestle111':'Belt shuttle with late boarding',
    'kw_trailhead101':'First mobile mine',
    'kw_workshop140':'Plate feeds and workshop',
    'kw_mainline128':'Bus workshop and eastern iron first',
    'kw_ironflight141':'Engine lift and science circuits',
    'kw_twostream124':'Independent ore lines and steel exports',
    'kw_mixedworks124':'Mixed inserter workshop',
    'kw_prioritybridge112':'Early red pickup and iron lifts',
    'kw_milldrive150':'Coal reserve and military supply',
    'kw_directarms118':'Direct inserter supply',
    'kw_forge124':'Three coal bins',
    'kw_priority132':'Construction priority',
    'kw_beyond140':'Shared steel and fuel',
    'kw_bank124':'Shared steel at 2h04',
    'kw_millwing124':'Mine and wing',
    'kw_wing110':'Early inserter wing',
    'kw_lift118':'Direct circuit feed',
    'kw_millrise132':'Western machine lines',
    'kw_district136':'District release',
    'kw_hotwest112':'Western coal feed',
    'kw_pitbatch112':'Western drill batch',
    'kw_westflow112':'Western ore junctions',
    'kw_gearstart115':'Starter gears first',
    'kw_lifeline126':'Retained pickups',
    'kw_eastlift118':'Early robot circuits',
    'kw_armdrive118':'Starter arm collection',
}


def district_progress(names,rows,sites,world):
    """Count the latest evidence for each district, once per distinct site."""
    from collections import defaultdict
    index={q:i for i,q in enumerate(sites[:world['planned']])}
    target=scope()
    groups=defaultdict(set)
    first=set(world['priority'])
    for q,zone in target.items():
        i=index[q]
        k=rows[i][-1]
        label=names[k][0]
        if label in ('westDig','westNorth','wellPipe','westMix','westRow','westRoad','westFuel','coalHopper'):
            title='West iron'
        elif label=='westResearch':
            title='Western research'
        elif label in ('bank','relaySteel','rowFuel','bankFuel','westDraw','steelExport'):
            title='Steel for construction'
        elif label in ('westPort','portBend','portWorks','portChips','northCopperRow','redSpur','portGears','westGearHands','redOre','redOverflow','blueTail'):
            title='Roboports and red circuits'
        elif label in ('armWing','armSpan','eastPower'):
            title='Inserter wing and power'
        elif label in ('bus','shop','busPort'):
            title='Bus and main workshop'
        elif label in ('pitLift','scienceBoards','westBlanks','caseShop','caseFeed','cratePress','machineFeed','machineStore','lineStore','westBins'):
            title='Machine and chest production'
        elif label in ('frameSteel','frameIron','enginePipe','motorQueue','motorSteelLine','steelLift','westMotors','wingBridge','hatchery','hatchJoin','hatchTip','frameLift','driveMotor','driveCell','driveFrames'):
            title='Engines and robot supply'
        elif label in ('copperExport','siegeFeed','kilnNorth','kilnSouth','blast','blastStore','chargeTools','charges','chargeEast','gray','grayHandling','grayTransfers','grayWall','brickOvens','wallFeed','pitGuard'):
            title='Mine supply and pit defence'
        elif zone=='defence' or q[2]=='land-mine':
            title='Defence and perimeter'
        elif k in first:
            title='Other early supplies'
        else:
            title={'industry':'Circuit and engine lines','eastIron':'Eastern iron','works':'Bus head',
                   'campus':'Science campus','bulk':'Bus and materials','advanced':'Purple and yellow',
                   'utilities':'Power and labs','service':'Service network','flight':'Rockets and flight',
                   'ridge':'Northern extension','mall':'Midgame mall','other':'Other construction'}.get(zone,zone.capitalize())
        groups[title].add(i)
    totals=set().union(*groups.values())
    assert len(totals)==len(target)==sum(map(len,groups.values()))
    order=['West iron','Steel for construction','Roboports and red circuits',
           'Inserter wing and power','Machine and chest production','Engines and robot supply',
           'Mine supply and pit defence','Western research','Bus and main workshop','Other early supplies']
    assert all(g in groups for g in order)
    order+=sorted(set(groups)-set(order))
    display={'All Nauvis sites':totals,**{title:groups[title] for title in order}}
    table=[]
    for layer in world['surveys']:
        if not layer.get('history'):continue
        state=layer['state']
        summary=[[title,len(group),sum(i in state for i in group),sum(state.get(i)==1 for i in group)]
                 for title,group in display.items()]
        assert summary[0][2:]==[layer['count'],layer['built']]
        table.append(dict(label=layer['label'].replace(' · Orders and builds',''),run=layer['run'],rows=summary))
    return table


def supply_rows():
    """Compare identical elapsed minutes. Blank cells are never forecast."""
    from kw_window import read,record
    table=[]
    compare={**OPENINGS,'kw_supplyfirst105b':'Fast inserter allocation','kw_fullpower140':'Western quarry'}
    for run,label in compare.items():
        if not record(run,'.jsonl').exists():continue
        series=read(run)
        first=series.get(90*3600)
        if first is None:continue
        data={}; flow={}; construction={}; workshop={}; campaign={}
        # Continue to show the actual game totals after the last full map survey.
        if run in CAMPAIGNS:
            for t,b in sorted(series.items()):
                if t%3600:continue
                def made(item):
                    return b['made'].get(item,0)-first['made'].get(item,0)
                name,fraction=b['research'][:2]
                campaign[t//3600]=dict(
                    builds=[structures(b)-structures(first),
                            sum(b['ghosts'].values()),sum(b['alerts'].get('out-of-reach',{}).values()),
                            b['stands'].get('roboport',0),sum(b['robots']),sum(b['logistic']),
                            round(100*b['power']['0']['met'],1),
                            sum(b['alerts'].get('lost',{}).values())-sum(first['alerts'].get('lost',{}).values())],
                    materials=[made(k) for k in ('iron-plate','copper-plate','steel-plate','electronic-circuit',
                               'advanced-circuit','plastic-bar','engine-unit','battery','flying-robot-frame')],
                    shops=[made(k) for k in ('assembling-machine-1','assembling-machine-2','electric-mining-drill',
                           'steel-furnace','roboport','inserter','transport-belt','underground-belt','splitter')],
                    science=[name.replace('-',' ').capitalize() or 'Idle',round(100*fraction,1)]+
                            [made(k+'-science-pack') for k in ('automation','logistic','chemical','military','production','utility','space')],
                    flight=[made(k) for k in ('land-mine','uranium-ore','uranium-fuel-cell','processing-unit',
                             'low-density-structure','rocket-fuel','rocket-silo','rocket-part','space-platform-starter-pack')])
        for t,b in series.items():
            if t%3600 or t<=90*3600 or t>160*3600:continue
            data[t//3600]=[sum(b['robots'])]+[b['made'].get(k,0)-first['made'].get(k,0)
              for k in ('inserter','electric-mining-drill','assembling-machine-2','transport-belt',
                        'underground-belt','steel-plate','advanced-circuit','roboport','logistic-science-pack','military-science-pack')]
            m=t//3600
            workshop[m]=[b['made'].get(k,0)-first['made'].get(k,0) for k in
                ('assembling-machine-1','assembling-machine-2','stone-furnace','steel-furnace',
                 'storage-chest','long-handed-inserter','fast-inserter','stone-brick',
                 'stone-wall','grenade','military-science-pack')]
            # Count actual crafts in a common trailing window. If a minute was
            # skipped, omit the rate instead of assuming a zero or a future value.
            prev=series.get(max(90,m-5)*3600)
            if prev:
                span=min(5,m-90)
                flow[m]=[round((b['made'].get(k,0)-prev['made'].get(k,0))/span,1)
                         for k in ('iron-plate','copper-plate','steel-plate','electronic-circuit',
                                   'advanced-circuit','flying-robot-frame','inserter','assembling-machine-2',
                                   'roboport','logistic-science-pack','chemical-science-pack')]
            flag=lambda k:sum(b['alerts'].get(k,{}).values())
            construction[m]=[b['robots'][0],b['robots'][1],sum(b['logistic']),
                 structures(b)-structures(first),sum(b['ghosts'].values()),
                 flag('out-of-reach'),flag('no-material'),flag('no-fuel'),flag('no-power'),
                 b['stands'].get('roboport',0)]
        table.append(dict(label=label,run=run,data=data,flow=flow,construction=construction,workshop=workshop,campaign=campaign))
    return table


def history_layer(sites,run):
    from kw_acceptance import check
    from kw_window import record
    if not record(run,'.jsonl').exists():return []
    issued,seen,tick=check(run,None,report=False)
    approved=issued & scope().keys()
    confirmed=seen & approved
    # One footprint per physical address. Some defence stamps revisit a tile.
    index={q:i for i,q in enumerate(sites)}
    state={index[q]:1 if q in confirmed else 3 for q in approved}
    minute=tick//3600
    title={**OPENINGS,'kw_supplyfirst105b':'Fast inserter allocation','kw_direct110':'Direct workshop supply','kw_fullpower140':'Western quarry and robot supply','kw_openworks110':'Parallel foundries','kw_drillarm110':'West mine first','kw_firstmill118':'Lower mill first','kw_speedway132':'Shop supply','kw_throughput131':'West works','kw_supplyline110':'Western supply first','kw_fuelmain110':'Straight coal line','kw_crossing112':'Workshop priority','kw_forgefirst118':'Pole and port supply','kw_expansion132':'Full release','kw_headwater118':'Early shop trial','kw_drillfirst105':'Drill priority','kw_foundries124':'Western workshops','kw_span124':'Arm wing','kw_fuel112':'Coal supply','kw_encore118':'Construction supply','kw_harvest118':'Mass deployment','kw_link110':'Western supply','kw_supplyfirst110':'Red circuits first','kw_works110':'Construction first','kw_surge110':'Steel and supplies','kw_iron110':'Early iron','kw_port106':'Port workshop','kw_supply110':'Early copper','kw_drive115':'Twin inserter lines','kw_reach110':'Mass order'}[run]
    label=f'{minute//60}h{minute%60:02d}m · {title} · Orders and builds'
    from kw_window import read
    now=read(run)[tick]
    alerts=now['alerts']
    return [dict(label=label,run=run,history=True,zone='Perimeter',state=state,
                 bots=sum(now['robots']),outside=sum(alerts['out-of-reach'].values()),
                 count=len(approved),built=len(confirmed),issued=len(issued),seen=len(seen),detail={})]


def add_timeline(layers, run):
    """Attach the last measured totals at or before each wide field survey."""
    from kw_window import read
    frames = [s for s in layers if s['run'] == run and s.get('area')]
    if not frames: return
    rows = read(run)
    start = rows[min(rows)]
    from kw_fights import sweeps,nearby_worms
    contacts=sweeps(run) if any(r.get('patrol') for r in rows.values()) else []
    for frame in frames:
        tick = max(t for t in rows if t <= frame['second']*60)
        at = rows[tick]
        prior=[r for r in contacts if r['at']<=frame['second']*60]
        if prior:
            last=prior[-1]
            # Full surveys are newer than the last patrol. Keep their
            # units and empty clearings intact. Partial views show only
            # the stationary targets from the latest preceding patrol.
            if 'enemies' not in frame:
                frame['enemies']=[[x,y,kind] for key,kind in [('nests','spawner'),('worms','worm')]
                                  for x,y in last[key]]
                frame['patrolSecond']=last['at']//60
            live={(x,y) for x,y,n in frame['enemies'] if 'worm' in n}
            frame['survivors']=sorted(live & nearby_worms(prior))
        frame['totals'] = dict(second=tick//60,
            growth=structures(at)-structures(start),
            crew=sum(at['robots']), ports=at['stands'].get('roboport',0),
            queue=sum(at['ghosts'].values()),
            outside=sum(at['alerts'].get('out-of-reach',{}).values()))


def survey_layers(sites):
    """Only match the recorded centre and prototype. Unseen sites stay dim."""
    recent=[]
    for run in OPENINGS:
        recent.extend(history_layer(sites,run))
        recent.extend(read_layers(sites,run,(5755,5985,6295,6350,6595,6710,6715,7075,7430,7490,7670,7795,7905,7910,8390,8990,9590)))
    for run in TRACKED:
        add_timeline(recent,run)
    return (recent + history_layer(sites, 'kw_supplyfirst105b') +
            read_layers(sites, 'kw_supplyfirst105b', (5985,6295)) +
            history_layer(sites, 'kw_direct110') +
            read_layers(sites, 'kw_direct110', (5985,6295,6595)) +
            history_layer(sites, 'kw_fullpower140') +
            read_layers(sites, 'kw_fullpower140', (5985,6295,6595,6710,6715,7075,7430,7795,7910,8390)) +
            history_layer(sites, 'kw_openworks110') +
            read_layers(sites, 'kw_openworks110', (5985,6295,6595)) +
            history_layer(sites, 'kw_drillarm110') +
            read_layers(sites, 'kw_drillarm110', (5985,6295,6595)) +
            history_layer(sites, 'kw_firstmill118') +
            read_layers(sites, 'kw_firstmill118', (5985,6295,6595,6710,6715,7075)) +
            history_layer(sites, 'kw_speedway132') +
            read_layers(sites, 'kw_speedway132', (5985,6295,6595,6710,6715,7075,7430,7795,7910)) +
            history_layer(sites, 'kw_throughput131') +
            read_layers(sites, 'kw_throughput131', (5985,6295,6595,6710,6715,7075,7430,7795)) +
            history_layer(sites, 'kw_supplyline110') +
            read_layers(sites, 'kw_supplyline110', (5985,6295,6595)) +
            history_layer(sites, 'kw_fuelmain110') +
            read_layers(sites, 'kw_fuelmain110', (5985,6295,6595)) +
            history_layer(sites, 'kw_crossing112') +
            read_layers(sites, 'kw_crossing112', (5985,6295,6595,6710,6715)) +
            history_layer(sites, 'kw_forgefirst118') +
            read_layers(sites, 'kw_forgefirst118', (5985,6295,6595,6710,6715,7075)) +
            history_layer(sites, 'kw_expansion132') +
            read_layers(sites, 'kw_expansion132', (5985,6295,6595,6710,6715,7075,7430,7910)) +
            history_layer(sites, 'kw_headwater118') +
            read_layers(sites, 'kw_headwater118', (5985,6295,6595,7075)) +
            history_layer(sites, 'kw_drillfirst105') +
            read_layers(sites, 'kw_drillfirst105', (5985,6295)) +
            history_layer(sites, 'kw_foundries124') +
            read_layers(sites, 'kw_foundries124', (5985,6295,6595,6710,6715,7075,7430)) +
            history_layer(sites, 'kw_span124') +
            read_layers(sites, 'kw_span124', (5985,6295,6595,6710,6715,7075,7430)) +
            history_layer(sites, 'kw_fuel112') +
            read_layers(sites, 'kw_fuel112', (5985,6295,6595,6710,6715)) +
            history_layer(sites, 'kw_encore118') +
            read_layers(sites, 'kw_encore118', (5985,6295,6595,6715,7075)) +
            history_layer(sites, 'kw_harvest118') +
            read_layers(sites, 'kw_harvest118', (5985,6295,6595,6715,7075)) +
            history_layer(sites, 'kw_link110') +
            read_layers(sites, 'kw_link110', (5755,5800,5985,6295,6350,6595)) +
            history_layer(sites, 'kw_supplyfirst110') +
            read_layers(sites, 'kw_supplyfirst110', (5755,5800,5985,6295,6350,6595)) +
            history_layer(sites, 'kw_works110') +
            read_layers(sites, 'kw_works110', (5755,5800,5985,6295,6350,6595)) +
            history_layer(sites, 'kw_surge110') +
            read_layers(sites, 'kw_surge110', (5755,5985,6295,6595)) +
            read_layers(sites, 'kw_port106', (5985,6295)) +
            history_layer(sites, 'kw_iron110') +
            history_layer(sites, 'kw_supply110') +
            read_layers(sites, 'kw_iron96', (5755,)) +
            read_layers(sites, 'kw_supply110', (5755,5800,5880,5985,6295,6350,6595)) +
            history_layer(sites, 'kw_drive115') +
            read_layers(sites, 'kw_drive115', (5755,5800,5985,6295,6595,6715)) +
            history_layer(sites, 'kw_reach110') +
            read_layers(sites, 'kw_reach110', (5800,5880,5985,6350,6595)) +
            read_layers(sites, 'kw_cleanhand100', (5880,5985)) +
            read_layers(sites, 'kw_guarded105', (5880, 6295)) +
            read_layers(sites, 'kw_pilot105', (6295,)) +
            read_layers(sites, 'kw_quarry105', (6295,)) +
            read_layers(sites, 'kw_share121', (6715, 6955, 7130)) +
            read_layers(sites, 'kw_lift105', (5985, 6210, 6295)) +
            read_layers(sites, 'kw_transfer105', (6210, 6295)) +
            read_layers(sites, 'kw_fortress116', (5985, 6210, 6300, 6715, 6955)))


@lru_cache(None)
def west_sites():
    maps=[]
    for name in ('pit','bridge','bank'):
        l=read_layout('kw_westmill_'+name+'.fkp')
        maps.append([(*l.xy(e),e.name) for e in l.entities.values()])
    assert list(map(len,maps))==[157,110,228]
    return maps


def west_summary(seen):
    """Only show the three counts together where all sites were surveyed."""
    stats=[]
    for sites in west_sites():
        if any(q not in seen for q in sites):
            return None
        standing=sum(seen[q]['state']=='standing' for q in sites)
        working=sum(seen[q]['state']=='standing' and seen[q]['doing']=='working'
                    for q in sites if q[2] in ('electric-mining-drill','stone-furnace'))
        gaps=sum(seen[q]['state']=='ghost' for q in sites if q[2]=='transport-belt')
        stats.append([standing,len(sites),working,gaps])
    return stats


def read_layers(sites, run, times):
    from collections import Counter
    from kw_window import record
    from kw_districts import furnace_readings
    offsets=furnace_readings()
    source=record(run,'.jsonl')
    if not source.exists():return []
    result=[]
    from kw_census import events
    for r in events(run,(b'"view"',)):
        if r.get('row')!='view':continue
        seconds=int(r['tick']/60)
        expedition=r.get('words','').startswith(('read 220,-70,306,-1','read 84,-70,304,42'))
        on_pit=r.get('words','').startswith('read -162,46,-73,92')
        if seconds not in times and not (expedition or on_pit or r.get('endSurvey')):continue
        # A narrower read shares the timestamp with the district sweep.
        if seconds==7910 and r.get('words','').startswith('read -80,-80,'):continue
        seen={}
        for k,b in r['result']['seen'].items():
            i,j,n=k.split('/')[-1].split(',')
            q=int(i),int(j),n.split('#')[0]
            seen[offsets.get(q,q)]=b
        state={};detail={}
        ports=[(x,y,b['doing']) for (x,y,n),b in seen.items() if n=='roboport' and b['state']=='standing']
        for idx,q in enumerate(sites):
            b=seen.get(q)
            if not b or b['state'] not in ('standing','ghost'):continue
            state[idx]=1 if b['state']=='standing' else 2
            if state[idx]!=1:continue
            inv=Counter()
            for _,item,count in b['holds']:inv[item]+=count
            info=[b['doing'].replace('_',' ')] if b['doing'] else []
            info.extend(f'{count} × {item}' for item,count in inv.most_common(5))
            if info:detail[idx]=' · '.join(info)
        zone='West gate' if seconds in (6210,6300) else 'Starter'
        if run in ('kw_quarry105','kw_pilot105','kw_guarded105') and seconds != 6210:zone='Quarry'
        if run == 'kw_share121':zone='Military science'
        if run == 'kw_cleanhand100' or seconds == 5880:zone='Starter mall'
        if run in OPENINGS or run in ('kw_supplyfirst105b','kw_direct110','kw_fullpower140','kw_openworks110','kw_drillarm110','kw_firstmill118','kw_speedway132','kw_throughput131','kw_supplyline110','kw_fuelmain110','kw_crossing112','kw_forgefirst118','kw_expansion132','kw_headwater118','kw_drillfirst105','kw_foundries124','kw_span124','kw_supply110','kw_iron96','kw_works110','kw_port106','kw_surge110','kw_supplyfirst110','kw_link110','kw_encore118','kw_harvest118','kw_fuel112'):
            zone={5755:'Science feed',5800:'Districts',5985:'Copper feed',6295:'Starter',6350:'Main bus',6595:'Perimeter',6710:'West iron',6715:'Military science',7075:'First builds',7430:'First builds',7795:'First builds',7910:'Districts',8390:'Districts',8990:'Districts',9590:'Districts'}.get(seconds,'Starter mall')
        if run in ('kw_drive115','kw_reach110'):
            zone={5755:'Inserters',5800:'Districts',6295:'Starter',6350:'Main bus',
                  6595:'Perimeter',6715:'Military science'}.get(seconds,'Starter mall')
        if r.get('endSurvey'):zone='Districts'
        if expedition:zone='Ore shuttle'
        if on_pit:zone='West iron'
        label=f'{seconds//3600}h{seconds//60%60:02d}m{seconds%60:02d}s · {zone}'
        if run in OPENINGS:label += ' · '+OPENINGS[run]
        if run == 'kw_supplyfirst105b':label += ' · Fast inserter allocation'
        if run == 'kw_direct110':label += ' · Direct workshop supply'
        if run == 'kw_fullpower140':label += ' · Western quarry and robot supply'
        if run == 'kw_openworks110':label += ' · Parallel foundries'
        if run == 'kw_drillarm110':label += ' · West mine first'
        if run == 'kw_firstmill118':label += ' · Lower mill first'
        if run == 'kw_speedway132':label += ' · Shop supply'
        if run == 'kw_throughput131':label += ' · West works'
        if run == 'kw_supplyline110':label += ' · Western supply first'
        if run == 'kw_fuelmain110':label += ' · Straight coal line'
        if run == 'kw_crossing112':label += ' · Workshop priority'
        if run == 'kw_forgefirst118':label += ' · Pole and port supply'
        if run == 'kw_expansion132':label += ' · Full release'
        if run == 'kw_headwater118':label += ' · Early shop trial'
        if run == 'kw_drillfirst105':label += ' · Drill priority'
        if run == 'kw_foundries124':label += ' · Western workshops'
        if run == 'kw_span124':label += ' · Arm wing'
        if run == 'kw_fuel112':label += ' · Coal supply'
        if run == 'kw_encore118':label += ' · Construction supply'
        if run == 'kw_harvest118':label += ' · Mass deployment'
        if run == 'kw_link110':label += ' · Western supply'
        if run == 'kw_supplyfirst110':label += ' · Red circuits first'
        if run == 'kw_works110':label += ' · Construction first'
        if run == 'kw_surge110':label += ' · Steel and supplies'
        if run == 'kw_port106':label += ' · Port workshop'
        if run == 'kw_supply110':label += ' · Early copper'
        if run == 'kw_iron96':label += ' · Early iron'
        if run == 'kw_drive115':label += ' · Twin inserter lines'
        if run == 'kw_reach110':label += ' · Mass order'
        if run == 'kw_cleanhand100':label += ' · Recipe first'
        if run == 'kw_guarded105':label += ' · Retained AM2 feeder'
        if run == 'kw_pilot105':label += ' · Drills first'
        if run == 'kw_quarry105':label += ' · Early order test'
        if run == 'kw_share121':label += ' · Shared supplies'
        if run == 'kw_transfer105':label += ' · First transfer test'
        if run == 'kw_lift105':label += ' · Direct pickups'
        layer=dict(label=label,run=run,zone=zone,state=state,detail=detail,ports=ports)
        match=re.fullmatch(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',r.get('words',''))
        if r.get('endSurvey'):layer['wholeMap']=True
        if r.get('enemies') or r.get('endSurvey'):layer['enemies']=r.get('enemies',[])
        if run in TRACKED and match:
            layer['west']=west_summary(seen)
            a,b,c,d=map(int,match.groups())
            # The footprint of a complete early survey can be smaller
            # than the district rectangle used for in-plan reads.
            if r.get('endSurvey') or (a<=-167 and b<=-38 and c>=142 and d>=100):
                layer.update(second=seconds,area=[a,b,c,d])
        result.append(layer)
    return result


PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kilnway · District atlas</title>
<style>
*{box-sizing:border-box}body{margin:0;height:100vh;display:flex;flex-direction:column;background:#0b141e;color:#e1edf6;font:15px system-ui,sans-serif}header,footer{padding:16px 22px;background:#101e2b}h1{font-size:22px;margin:0 0 10px;letter-spacing:.2px}small{font-size:13px;color:#a4beda;font-weight:400}nav,.legend{display:flex;align-items:center;flex-wrap:wrap;gap:9px}button{background:#203345;color:#ccdeec;cursor:pointer;border:0;padding:8px 13px;border-radius:5px;font:inherit;font-size:14px}button[aria-pressed=true]{background:#69d9c0;color:#0b242e;font-weight:700}.legend{gap:14px;font-size:12px;margin-top:10px;color:#cdd8e5}.legend i{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:2px}main{flex:auto;position:relative;overflow:hidden}canvas{cursor:grab;touch-action:none;position:absolute;height:100%;width:100%}canvas:active{cursor:grabbing}footer{font-size:14px;padding:11px 21px;color:#b8cfe4;display:flex;gap:6px 20px;flex-wrap:wrap}strong{color:#73e4ce}#hint{margin-left:auto}#focus{font-variant-numeric:tabular-nums}
select{font:inherit;background:#142a39;color:#cce9f4;border:1px solid #315468;padding:4px 7px;border-radius:5px}section{font-size:13px;display:flex;align-items:center;gap:8px 18px;flex-wrap:wrap;margin-top:12px;color:#c3d9e8}input{accent-color:#69d9c0;vertical-align:middle}#rimStats{margin-left:auto;color:#75ddce;letter-spacing:.1px}label{cursor:pointer}header{padding:12px 19px}button{font-size:13px;padding:7px 12px}@media(max-width:790px){.legend,#hint{display:none}nav{gap:4px}button{padding:4px 7px}#rimStats{margin:0}section{font-size:11px;gap:5px}footer{font-size:11px}}
dialog{width:min(1230px,94vw);border:1px solid #345572;border-radius:12px;color:#dcf0ff;background:#101e2b;padding:24px}dialog::backdrop{background:#02070eb8}dialog h2{font-size:20px;margin:0}dialog button{float:right}dialog p{font-size:13px;color:#b9cfe2}dialog table{font-size:14px;font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse}dialog th,dialog td{text-align:right;padding:10px 9px;border-bottom:1px solid #2b4455}dialog th:first-child{text-align:left;white-space:nowrap}dialog td.best{background:#19413e;color:#97f7de;font-weight:700}dialog thead{color:#9dbacc}dialog input{width:60%;vertical-align:middle}dialog output{font-weight:bold;margin-left:12px;color:#94f4dc}.comparison{overflow:auto;max-height:60vh;margin-top:12px}dialog thead th{position:sticky;top:0;background:#16283b}dialog select{font:inherit;padding:.34em .6em}dialog .metrics{display:flex;align-items:center;gap:18px;flex-wrap:wrap}dialog .metrics label{flex:1;min-width:260px}
.kBar{display:inline-block;width:.85em;height:.85em;border-radius:2px}.seenBuild{background:#54dac0}.sentOrder{background:#dbab54}.laterOrder{background:#374d61}.barTrack{display:inline-flex;min-width:110px;width:66%;height:.85em;border-radius:3px;overflow:hidden;vertical-align:middle;margin-right:12px}.percent{display:inline-block;width:48px}#progressRows tr:first-child{font-weight:700;background:#142f45}#progressRows td:last-child{white-space:nowrap}#progressPanel .metrics{font-size:13px}#progressPanel th:last-child{min-width:200px}#progressRows tr:hover{background:#193751}
#buildLog{font-size:13px;font-variant-numeric:tabular-nums;border-top:1px solid #284251;padding-top:8px;gap:8px}
#buildLog[hidden]{display:none} #buildLog button{padding:4px 10px}
#asOf{color:#79e2c9;min-width:95px}#buildTime{min-width:148px;flex:1;margin:0 5px;cursor:pointer}
#runTotals{color:#b4cedf}#campaignRows small{display:block;margin-top:3px;font-weight:400;font-size:12px;color:#e7b780}#buildLog button:disabled{opacity:.46;cursor:default}
</style>
<header><h1>Kilnway <small> &nbsp; / &nbsp; Planned construction on Nauvis &nbsp; · &nbsp; steady50_ninety</small></h1><nav></nav><div class="legend"></div><section><label>View <select id="survey"><option value="">Construction plan</option></select></label><label><input id="reach" type="checkbox"> Construction range</label><label><input id="inland" type="checkbox" checked> Interior branches</label><label><input id="priority" type="checkbox"> Early supply only</label><label>District order <select id="wave"><option value="">All orders</option></select></label><label><input id="targets" type="checkbox" checked> Surveyed enemies</label><label><input id="builds" type="checkbox" checked> Factory</label><button id="campaignOpen">Campaign</button><button id="progress">Build progress</button><button id="compare">Compare openings</button><b id="rimStats"></b></section>
<section id="buildLog" aria-label="Construction timeline"><select id="buildRun" aria-label="Timeline campaign"></select><b id="asOf"></b><button id="backOne" aria-label="Previous field survey">‹</button><input type="range" step="1" id="buildTime" aria-label="Survey time"><button id="nextOne" aria-label="Next field survey">›</button><button id="lastSurvey">Latest survey</button><span id="runTotals" aria-live="polite"></span></section></header>
<dialog id="campaignPanel"><button id="campaignClose">Close</button><h2>Campaign</h2>
<p>Each row is one in-game reading. Use the construction timeline for the surveyed factory at 4h00 or 5h00. Compare the three extra relays with Full release at the same game time. The eastern relay, copper delivery and three extra relay runs share the first 3h50.</p>
<div class="metrics"><select aria-label="Campaign run" id="campaignRun"></select><select aria-label="Campaign measurements" id="campaignMode"><option value="builds">Construction and reach</option><option value="shops">Construction output</option><option value="materials">Materials</option><option value="growth">Growth in 10 minutes</option><option value="science">Research and science</option><option value="flight">Mines, nuclear and flight</option></select>
<label><input id="allMinutes" type="checkbox" style="width:auto"> Every minute</label><label><input id="fullReference" type="checkbox" style="width:auto"> Compare with full release</label></div>
<p id="campaignNote"></p><div class="comparison"><table><thead><tr id="campaignHead"></tr></thead><tbody id="campaignRows"></tbody></table></div></dialog>
<dialog id="progressPanel"><button id="hideProgress">Close</button><h2>Build progress</h2>
<p>Each site is one building type at one location in the current plan. A survey or a completed order confirms construction at least once. Counts exclude inherited buildings and orbit.</p>
<div class="metrics"><select aria-label="Recorded run" id="progressRun"></select>
<button id="mapRun">View on map</button>
<span><i class="kBar seenBuild"></i> Confirmed &nbsp; <i class="kBar sentOrder"></i> Accepted, unconfirmed &nbsp; <i class="kBar laterOrder"></i> Unissued</span></div>
<div class="comparison"><table><thead><tr><th>District</th><th>Planned</th><th>Accepted</th><th>Confirmed</th><th>Unissued</th><th>Confirmed share</th></tr></thead><tbody id="progressRows"></tbody></table></div></dialog>
<dialog id="comparison"><button id="dismiss">Close</button><h2>Compare openings</h2>
<p id="measure">Each run begins at 1h30.</p>
<div class="metrics"><select aria-label="Compare by" id="compareMode"><option value="data">Production since 1h30</option><option value="flow">Items per minute</option><option value="workshop">Workshop and mine supplies</option><option value="construction">Construction and reach</option></select>
<label>Game time &nbsp; <input id="compareAt" type="range" min="91" max="150" value="124"><output id="moment" for="compareAt"></output></label></div>
<div class="comparison"><table><thead><tr id="quantity"></tr></thead><tbody id="outcomes"></tbody></table></div></dialog>
<main><canvas aria-label="Interactive construction plan"></canvas></main>
<footer><div id="focus"></div><div id="hint">Drag to pan · Scroll to zoom · Choose a district to reset</div></footer>
<script>
const [names,rows,field]=__FK__;
const tabs=[['Perimeter',-340,-354,636,294],['First builds',-172,-12,148,110],['West iron',-167,35,-53,94],['Port press',-28,43,-8,65],['Arm wing',84,53,114,96],['West gate',-91,-24,-54,18],['West works',-266,-262,12,119],['Ordnance',-18,-55,20,-19],['Labs',96,88,171,168],['Science',193,68,276,191],['Steel',407,-98,505,-40],['Eastern mines',307,-233,574,-29],['Copper and structures',269,-116,397,4],['Nuclear',407,45,493,104],['Districts',67,-98,452,208],['Main bus',78,-12,322,134],['Starter',-90,-55,84,90],['Inserters',-18,34,1,55],['Copper feed',-57,0,32,55],['Science feed',-18,25,34,61],['Military science',31,9,53,24],['Quarry',57,-24,83,13],['Starter mall',-13,-10,15,12],['Robot shop',-61,-31,-11,21],['Coal line',-81,40,54,81],['Bus ore',0,-230,314,69],['Refineries',145,108,223,174],['West workshops',-95,29,-46,83],['Starter reactor',-46,-31,0,8],['Ore shuttle',64,-81,317,50],['West research',-134,-2,-65,63],['West approach',-267,-37,81,119],['Pipe shop',-132,52,-101,76],['Eastern acid',184,18,229,53],['Concrete',220,92,347,189],['Uranium route',198,21,483,111]];
const key={'Purple':'#c89bff','Yellow':'#ffe179','Intermediates':'#69d9c0','Other machines':'#4595bf','Furnaces':'#ed9967','Mining':'#b78362','Belts':'#607589','Arms':'#98b9cd','Fluids':'#4a9ca3','Grid':'#b5a58d','Defence':'#fc7478'};
const legend=document.querySelector('.legend');for(const [k,v]of Object.entries(key))legend.insertAdjacentHTML('beforeend','<span><i style="background:'+v+'"></i>'+k+'</span>');
function shade([,s,n,r]){
if(r=='production-science-pack')return key.Purple;if(r=='utility-science-pack')return key.Yellow;
if(n.includes('belt')||n=='splitter')return key.Belts;
if(n.includes('inserter'))return key.Arms;
if(n=='land-mine'&&s.startsWith('kw_rim_line'))return '#7cebd5';
if(n.includes('pole')||n=='roboport')return key.Grid;
if(n.includes('furnace'))return key.Furnaces;if(n.includes('drill'))return key.Mining;
if(n.includes('pipe'))return key.Fluids;if(n.includes('mine')||n.includes('turret'))return key.Defence;
if(/rail|stick|engine|module|circuit|battery|structure|flying|processing/.test(r))return key.Intermediates;
return key['Other machines']}
const colours=names.map(shade),can=document.querySelector('canvas'),c=can.getContext('2d'),nav=document.querySelector('nav'),focusLabel=document.querySelector('#focus');
let w,h,z=1,X=0,Y=0,ix=0,drag,active=-1;
function select(j){ix=j;let [title,a,b,d,e]=tabs[j];z=Math.min((w-32)/(d-a),(h-32)/(e-b));X=w/2-z*(a+d)/2;Y=h/2-z*(b+e)/2;[...nav.children].forEach((b,k)=>b.setAttribute('aria-pressed',j==k));active=-1;draw()}
tabs.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v[0];b.onclick=()=>select(i);nav.append(b)});
const toggle=id=>document.getElementById(id);
let layer=null;
const progressRun=toggle('progressRun');
field.progress.forEach(({label},i)=>{
 const option=document.createElement('option');option.textContent=label;option.value=String(i);progressRun.append(option);
});
function districtTable(){
 const report=field.progress[Number(progressRun.value)];
 if(!report)return;
 toggle('progressRows').innerHTML=report.rows.map(([name,n,ordered,seen])=>{
   const cells=[n,ordered,seen,n-ordered].map(v=>'<td>'+v.toLocaleString()+'</td>').join('');
   const bar='<span class="barTrack laterOrder"><i class="seenBuild" style="width:'+100*seen/n+'%"></i><i class="sentOrder" style="width:'+100*(ordered-seen)/n+'%"></i></span>';
   return '<tr><th scope="row">'+name+'</th>'+cells+'<td>'+bar+'<span class="percent">'+(100*seen/n).toFixed(1)+'%</span></td></tr>'
 }).join('')
}
progressRun.onchange=districtTable;
toggle('progress').onclick=()=>{
 const pos=field.progress.findIndex(r=>r.run===layer?.run);
 if(pos>=0)progressRun.value=String(pos);
 districtTable();toggle('progressPanel').showModal()
};
toggle('hideProgress').onclick=()=>toggle('progressPanel').close();
toggle('mapRun').onclick=()=>{
 const rec=field.progress[Number(progressRun.value)];
 toggle('progressPanel').close();waveBox.value='';waveKeys=null;toggle('priority').checked=false;
 survey.value=String(field.surveys.findIndex(s=>s.history&&s.run===rec.run));survey.onchange()
};
const campaigns=field.supply.filter(s=>Object.keys(s.campaign).length);
const campaignRun=toggle('campaignRun');
for(const entry of campaigns){
 const item=document.createElement('option');item.value=entry.run;item.textContent=entry.label;campaignRun.append(item);
}
let fullRun={},campaignTimes=[];
function chooseCampaign(id){
 const entry=campaigns.find(s=>id===s.run)||campaigns[0];
 campaignRun.value=entry?.run||'';
 fullRun=entry?.campaign||{};
 campaignTimes=Object.keys(fullRun).map(Number).sort((a,b)=>a-b);
}
chooseCampaign();
toggle('campaignOpen').hidden=!campaignTimes.length;
function campaignTable(){
 const mode=toggle('campaignMode').value||'builds';
 const [keys,note]={
  builds:[['Net buildings','Ghosts','Out of reach','Ports','Builders','Haulers','Power met %','Losses'],
     'Net buildings excludes robots, the spider and pending item requests. Changes and losses are measured from 1h30. Out of reach counts jobs outside construction range.'],
  materials:[['Iron plate','Copper plate','Steel','Green circuits','Red circuits','Plastic','Engines','Batteries','Robot frames'],
     'Intermediate products manufactured since 1h30. The counters include items already used by other machines.'],
  shops:[['AM1','AM2','Drills','Steel furnaces','Roboports','Inserters','Belts','Undergrounds','Splitters'],
     'Items produced since 1h30. Inserters and belts count the basic model only.'],
  growth:[['Net buildings','Change in queue','New builders (net)','AM1','AM2','Drills','Roboports','Inserters','Belts'],
     'Changes over the previous ten game minutes. A negative queue change means pending work fell. Lost buildings reduce net growth.'],
  science:[['Current research','Done %','Red','Green','Blue','Military','Purple','Yellow','Space'],
     'Packs produced since 1h30. Shading marks the first displayed reading with output for each pack.'],
  flight:[['Mines','Uranium ore','Fuel cells','Processors','Low density structures','Rocket fuel','Silos','Rocket parts','Starter packs'],
     'Items produced since 1h30. Shading marks the first displayed reading with output for each item.']
 }[mode];
 const baseline=campaigns.find(e=>e.run==='kw_ironshield300');
 const checkbox=toggle('fullReference');
 checkbox.disabled=!baseline||baseline.run===campaignRun.value;
 const ref=checkbox.checked&&!checkbox.disabled?baseline.campaign:null;
 toggle('campaignNote').textContent=note+(ref?' The second line in amber shows the full release at the same game time.':'');
 toggle('campaignHead').innerHTML=['Game time',...keys].map(k=>'<th scope="col">'+k+'</th>').join('');
 const selected=campaignTimes.filter(t=>(mode!=='growth'||fullRun[t-10])&&(toggle('allMinutes').checked||t%10===0||t===campaignTimes.at(-1)));
 const growth=r=>[r.builds[0],r.builds[1],r.builds[4],r.shops[0],r.shops[1],r.shops[2],r.shops[4],r.shops[5],r.shops[6]];
 const values=(t,series=fullRun)=>mode==='growth'?growth(series[t]).map((v,i)=>v-growth(series[t-10])[i]):series[t][mode];
 toggle('campaignRows').innerHTML=selected.map(t=>'<tr><th scope="row">'+Math.floor(t/60)+'h'+String(t%60).padStart(2,'0')+'m</th>'+values(t).map((v,j)=>{
  const first=((mode==='science'&&j>=2)||mode==='flight'||mode==='shops')&&v>0&&t===selected.find(u=>fullRun[u][mode][j]>0);
  const comparison=ref?.[t]&&(mode!=='growth'||ref[t-10])?'<small title="Full release">'+values(t,ref)[j].toLocaleString()+'</small>':'';
  return '<td'+(first?' class="best"':'')+'>'+v.toLocaleString()+comparison+'</td>'
 }).join('')+'</tr>').join('');
}
campaignRun.onchange=()=>{chooseCampaign(campaignRun.value);campaignTable()};
toggle('campaignMode').onchange=toggle('allMinutes').onchange=toggle('fullReference').onchange=campaignTable;
toggle('campaignOpen').onclick=()=>{chooseCampaign(runLog.value);campaignTable();toggle('campaignPanel').showModal()};
toggle('campaignClose').onclick=()=>toggle('campaignPanel').close();
const measures={
 data:[['Builders','Inserters','Drills','AM2s','Belts','Undergrounds','Steel','Red circuits','Ports','Green packs','Military packs'],
       'Each run begins at 1h30. Builders are deployed robots. The other columns count production since then. Shading marks the highest value.'],
 flow:[['Iron','Copper','Steel','Circuits','Red circuits','Frames','Inserters','AM2s','Ports','Green packs','Blue packs'],
       'Each column shows items made per game minute over the last five minutes, or since 1h30 if sooner. Shading marks the highest rate.'],
 workshop:[['AM1s','AM2s','Stone furnaces','Steel furnaces','Storage chests','Long inserters','Fast inserters','Bricks','Walls','Grenades','Military packs'],
       'Production since 1h30. A machine counted here can still be awaiting collection, in transit or used in another recipe. Use Build progress for installed equipment.'],
 construction:[['Busy builders','Idle builders','Haulers','Net buildings','Ghosts','Out of reach','Missing parts','No fuel','No power','Ports built'],
       'Net buildings counts the change since 1h30. The other values are current totals. A ghost can have several alerts. Shading marks the largest gain in buildings and the most ports standing.']
};
function compareSupply(t){
 const mode=toggle('compareMode').value||'data', [keys,help]=measures[mode];
 const vals=field.supply.map(row=>row[mode][t]), top=keys.map((_,j)=>Math.max(0,...vals.map(a=>a?.[j]||0)));
 toggle('measure').textContent=help;
 toggle('quantity').innerHTML=['Opening',...keys].map(k=>'<th scope="col">'+k+'</th>').join('');
 toggle('moment').textContent=Math.floor(t/60)+'h'+String(t%60).padStart(2,'0')+'m';
 const ranked=j=>mode!=='construction'||j===3||j===9;
 toggle('outcomes').innerHTML=field.supply.map(({label,run},i)=>'<tr><th scope="row" title="'+run+'">'+label+'</th>'+(vals[i]?vals[i].map((v,j)=>'<td'+(ranked(j)&&v&&v===top[j]?' class="best"':'')+'>'+v.toLocaleString()+'</td>').join(''):'<td colspan="'+keys.length+'">No reading at this minute</td>')+'</tr>').join('')
}
toggle('compareAt').oninput=()=>compareSupply(Number(toggle('compareAt').value));
toggle('compareMode').onchange=toggle('compareAt').oninput;
toggle('compare').onclick=()=>{toggle('compareAt').oninput();toggle('comparison').showModal()};
toggle('dismiss').onclick=()=>toggle('comparison').close();
const survey=toggle('survey');
field.surveys.forEach((r,i)=>{const o=document.createElement('option');o.textContent=r.label;o.value=String(i);survey.append(o)});
const scrub=toggle('buildTime'), runLog=toggle('buildRun');
const runs=new Map();
for(const frame of field.surveys.filter(s=>s.totals)){
 if(!runs.has(frame.run))runs.set(frame.run,[]);
 runs.get(frame.run).push(frame);
}
for(const [id,series] of runs){
 series.sort((a,b)=>a.second-b.second);
 const option=document.createElement('option');option.value=id;
 option.textContent=field.supply.find(r=>r.run===id)?.label||id;
 runLog.append(option);
}
let currentFrames=[];
function chooseLog(id){
 currentFrames=runs.get(id)||[];
 runLog.value=id;
 scrub.max=String(Math.max(0,currentFrames.length-1));
}
chooseLog(runs.keys().next().value||'');
runLog.onchange=()=>{chooseLog(runLog.value);visitFrame(currentFrames.length-1)};
const hms=s=>Math.floor(s/3600)+'h'+String(Math.floor(s/60)%60).padStart(2,'0')+'m'+String(s%60).padStart(2,'0')+'s';
function updateClock(){
 if(layer?.totals&&layer.run!==runLog.value)chooseLog(layer.run);
 const at=currentFrames.indexOf(layer);
 toggle('asOf').textContent=at<0?'Field surveys':hms(layer.second);
 toggle('backOne').disabled=at===0;
 toggle('nextOne').disabled=at===currentFrames.length-1;
 if(at<0){
   scrub.setAttribute('aria-valuetext','No survey selected');
   toggle('runTotals').textContent='Choose a district and drag the slider to see it under construction.';
   return;
 }
 scrub.value=String(at);
 scrub.setAttribute('aria-valuetext',hms(layer.second));
 const t=layer.totals;
 toggle('runTotals').textContent='Base at '+hms(t.second)+'   ·   '+t.growth.toLocaleString()+' net additions   ·   '+t.crew+' builders   ·   '+t.ports+' ports   ·   '+t.outside.toLocaleString()+' of '+t.queue.toLocaleString()+' ghosts out of reach';
 if(layer.wholeMap)toggle('runTotals').textContent+='   ·   First seven orders at '+hms(layer.second)+'   '+layer.earlyStanding.toLocaleString()+' / '+field.earlyTotal.toLocaleString()+' standing';
}
function visitFrame(i){
 const target=currentFrames[Math.min(currentFrames.length-1,Math.max(0,i))];
 if(!target)return;
 // Preserve the user's pan, zoom, highlighted district and range overlay.
 const show=toggle('reach').checked;
 survey.value=String(field.surveys.indexOf(target));
 survey.onchange();
 toggle('reach').checked=show;
 draw();
}
scrub.min='0';scrub.value=scrub.max;
scrub.oninput=()=>visitFrame(Number(scrub.value));
toggle('backOne').onclick=()=>visitFrame(layer?.totals?currentFrames.indexOf(layer)-1:currentFrames.length-1);
toggle('nextOne').onclick=()=>visitFrame(layer?.totals?currentFrames.indexOf(layer)+1:0);
toggle('lastSurvey').onclick=()=>visitFrame(currentFrames.length-1);
toggle('buildLog').hidden=!currentFrames.length;
updateClock();
survey.onchange=()=>{
 layer=survey.value===''?null:field.surveys[Number(survey.value)];
 updateClock();
 if(layer){toggle('builds').checked=true;toggle('reach').disabled=!!layer.history;toggle('reach').checked=!!layer.ports&&layer.zone==='Perimeter';toggle('inland').checked=true;active=-1;draw()}
 else{toggle('reach').disabled=false;active=-1;draw()}
};
const posts=rows.filter(q=>names[q[4]][2]=='roboport');
const interior=k=>names[k][1].startsWith('kw_rim_spur');
const early=new Set(field.priority);
const waveBox=toggle('wave');
const waveView=tabs.length;
let waveKeys=null;
field.waves.forEach((group,i)=>{
 const option=document.createElement('option');
 option.textContent=(i+1)+' · '+group.label+' · '+group.count.toLocaleString();
 option.title=group.gate;
 option.value=String(i);waveBox.append(option)
});
waveBox.onchange=()=>{
 waveKeys=waveBox.value===''?null:new Set(field.waves[Number(waveBox.value)].keys);
 if(waveKeys)toggle('priority').checked=false;
 if(!waveKeys){active=-1;draw();return}
 const group=field.waves[Number(waveBox.value)];
 const box=[Infinity,Infinity,-Infinity,-Infinity];
 for(const [x,y,width,height,k] of rows){
   if(!waveKeys.has(k))continue;
   box[0]=Math.min(box[0],x-4);box[1]=Math.min(box[1],y-4);
   box[2]=Math.max(box[2],x+width+4);box[3]=Math.max(box[3],y+height+4)
 }
 if(Number(waveBox.value)===0)box.splice(0,4,64,-81,317,50);
 tabs[waveView]=[group.label,...box];
 select(waveView)
};
const show=k=>waveKeys?waveKeys.has(k):toggle('priority').checked?early.has(k):interior(k)?toggle('inland').checked:toggle('builds').checked||names[k][1].startsWith('kw_rim_')||['roboport','land-mine','gun-turret'].includes(names[k][2]);
for(const id of ['reach','targets','builds','inland','priority'])toggle(id).onchange=()=>{if(id==='priority'&&toggle(id).checked){waveKeys=null;waveBox.value=''}active=-1;draw()};
function statusLine(){
 if(waveKeys||toggle('priority').checked){
   const title=waveKeys?field.waves[Number(waveBox.value)].label:'Early supply';
   let total=0,built=0,open=0;const missing=new Map();
   for(let i=0;i<field.planned;i++){
     const k=rows[i][4];if(!show(k))continue;
     total++;
     const code=layer?.state[i];
     if(code===1)built++;
     if(code===2||code===3){
       open++;const item=names[k][2];missing.set(item,(missing.get(item)||0)+1);
     }
   }
   const parts=[title,total.toLocaleString()+' placements'];
   if(waveKeys&&!layer)parts.push(field.waves[Number(waveBox.value)].gate);
   if(layer){
     parts.push(layer.run,built.toLocaleString()+(layer.history?' confirmed':' standing'),open.toLocaleString()+(layer.history?' unconfirmed orders':' ghosts'));
     const common=Array.from(missing).sort((a,b)=>b[1]-a[1]).slice(0,3);
     if(common.length)parts.push(common.map(([name,n])=>n.toLocaleString()+' × '+name.replaceAll('-',' ')).join(', '));
   }
   toggle('rimStats').textContent=parts.join(' · ');return
 }
 if(tabs[ix]?.[0]==='West iron'&&layer?.west){
   const lines=layer.west.map(([built,total,active,belts],i)=>{
     const title=['Pit','Junction','Furnaces'][i];
     return title+' '+built+'/'+total+(i===1?'':' · '+active+' working')+(belts?' · '+belts+' belt ghost'+(belts===1?'':'s'):'');
   });
   toggle('rimStats').textContent=lines.join('    /    ');return
 }
 if(layer?.history){toggle('rimStats').textContent=layer.run+' · '+layer.issued.toLocaleString()+' accepted · '+layer.seen.toLocaleString()+' confirmed in this run · '+layer.count.toLocaleString()+' orders match this plan · '+layer.bots+' builders · '+layer.outside.toLocaleString()+' jobs out of reach';return}
 if(layer){toggle('rimStats').textContent=layer.run+' · Mint standing · Amber ghost · Dim unconfirmed · '+layer.ports.length+' ports seen'+(toggle('targets').checked?contactLegend(layer):'')+(toggle('reach').checked?' · Range of surveyed ports only, orange for weak power':'');return}
 const filled=toggle('inland').checked;
 toggle('rimStats').textContent=field.ring.toLocaleString()+' perimeter mines · 4 rows · '+(field.posts-(filled?0:field.inland))+' new ports · '+(filled?field.ground.toLocaleString()+' land tiles in reach':field.blind.toLocaleString()+' land tiles out of reach in orange');
}
legend.insertAdjacentHTML('beforeend','<span><i style="background:#7cebd5"></i>Mine loop</span>');
function ground(){
 c.save();c.translate(X,Y);c.scale(z,z);
 c.fillStyle='#133857';for(const [a,b,d] of field.water)c.fillRect(a,b,d-a+1,1+.4/z);
 c.fillStyle='#675540';for(const [a,b,d,e] of field.cliffs)c.fillRect(a,b,d-a,e-b);
 c.lineWidth=.6/z;c.strokeStyle='#264253';c.beginPath();
 for(let a=-350;a<=650;a+=50){c.moveTo(a,-365);c.lineTo(a,315)}
 for(let a=-350;a<=300;a+=50){c.moveTo(-350,a);c.lineTo(650,a)}
 c.stroke();
 if(toggle('reach').checked&&layer?.ports){
 c.lineWidth=1.4/z;
 for (const [x,y,state] of layer.ports){
 const good=state==='working';
 c.fillStyle=good?'rgba(110,237,209,.07)':'rgba(255,170,74,.065)';
 c.strokeStyle=good?'rgba(110,237,209,.62)':'rgba(255,170,74,.8)';
 c.fillRect(x-55,y-55,110,110);c.strokeRect(x-55,y-55,110,110);
 }
 }else if(toggle('reach').checked&&!layer){
 c.fillStyle='rgba(110,237,209,.07)';c.strokeStyle='rgba(110,237,209,.30)';c.lineWidth=.9/z;
 for(const [x,y] of field.inherited){c.fillRect(x-55,y-55,110,110);c.strokeRect(x-55,y-55,110,110)}
 for(const [x,y,,,k] of posts){if(!show(k))continue;c.fillRect(x-53,y-53,110,110);c.strokeRect(x-53,y-53,110,110)}}
 if(!layer&&!toggle('inland').checked){c.fillStyle='rgba(255,142,69,.51)';for(const [x,y,end] of field.spans)c.fillRect(x,y,end-x,1+.35/z)}
 c.restore()
}
function contactLegend(l){
 if(!l.enemies)return ' · Scout positions'
 const worms=l.enemies.filter(e=>e[2].includes('worm')).length, n=l.survivors?.length||0
 const when=l.patrolSecond, src=when?'Last patrol '+Math.floor(when/60)+'m '+(when%60)+'s':'Field survey'
 return ' · '+src+' · '+worms+' worm'+(worms===1?'':'s')+(n?' · '+n+' near fallen nests (gold rings)':'')
}
function mark(){
 if(toggle('targets').checked)for(let [i,j,k] of (layer?.enemies||field.nests)){
 const a=(i+.5)*z+X,b=(j+.5)*z+Y,r=Math.max(2.1,Math.min(9,2.6*z));
 if(k.endsWith('biter')||k.endsWith('spitter')){
   c.fillStyle='#ff496e';c.beginPath();c.arc(a,b,Math.max(1.65,z*.52),0,2*Math.PI);c.fill();continue
 }
 c.strokeStyle='#341621';c.lineWidth=1.1;c.fillStyle=k.endsWith('spawner')?'#ff885c':'#ffe0ab';c.beginPath();c.arc(a,b,r,0,2*Math.PI);c.fill();c.stroke()}
 if(toggle('targets').checked && layer?.survivors?.length)for(const [i,j] of layer.survivors){
   const a=(i+.5)*z+X,b=(j+.5)*z+Y;
   c.strokeStyle='#ffbf48';c.lineWidth=2.3;c.beginPath();c.arc(a,b,Math.max(8,Math.min(16,4*z+6)),0,2*Math.PI);c.stroke()
 }
 if(ix!==0||z>2.6)return;
 c.font='600 11px system-ui';c.textAlign='center';
 for(const [s,i,j] of [['STONE',-218,-252],['WEST IRON',-138,109],['COPPER',6,-235],['STARTER',-32,112],['BUS',159,19],['LABS',144,182],['SCIENCE',243,175],['OIL',177,216],['URANIUM',421,148],['STEEL',473,-14],['EAST IRON',530,-105]]){
 const a=i*z+X,b=j*z+Y,d=c.measureText(s).width+13;c.fillStyle='#09131de8';c.fillRect(a-d/2,b-11,d,17);c.fillStyle='#d0dfea';c.fillText(s,a,b+1)}
}
function visibleRow(i,k){return i<field.planned?show(k):!waveKeys&&!toggle('priority').checked&&!!layer?.state[i]&&toggle('builds').checked}
function route(){
 const pit=tabs[ix]?.[0]==='West iron';
 if(!(pit||tabs[ix]?.[0]==='Ore shuttle'||(waveKeys&&waveBox.value==='0')))return;
 const pts=(pit?field.pitRoute:field.shuttle).map(([i,j])=>[i*z+X,j*z+Y]);
 c.save();c.setLineDash([5,4]);c.strokeStyle='#ffd485';c.lineWidth=1.6;
 c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.stroke();c.setLineDash([]);
 c.textAlign='center';c.textBaseline='middle';c.font='bold 11px system-ui';
 for(const [i,[x,y]] of pts.entries()){
   if(toggle('reach').checked){
     const r=21.21*z;c.fillStyle='rgba(255,212,133,.044)';c.fillRect(x-r,y-r,2*r,2*r);
     c.strokeStyle='rgba(255,212,133,.44)';c.strokeRect(x-r,y-r,2*r,2*r);
   }
   c.beginPath();c.arc(x,y,9,0,Math.PI*2);c.fillStyle='#ffd485';c.fill();
   c.fillStyle='#192631';c.fillText(String(i+1),x,y+.4);
 }
 c.restore()
}
function draw(){statusLine();c.clearRect(0,0,w,h);ground();let n=0,standing=0,ghosts=0,orders=0;let gap=Math.min(z*.08,.9);
 for(let i=0;i<rows.length;i++){let [a,b,d,e,k]=rows[i],x=a*z+X,y=b*z+Y;if(!visibleRow(i,k)||x>w||x+d*z<0||y>h||y+e*z<0)continue;n++;
 const [tag,s,item,r,dir]=names[k];const code=layer?.state[i];if(code===1)standing++;else if(code===2)ghosts++;else if(code===3)orders++;c.fillStyle=i===active?'white':layer?(code===1?'#6fe5c3':code===2?'#ffa54f':code===3?'#609bd8':'#233541'):colours[k];c.fillRect(x+gap,y+gap,d*z-2*gap,e*z-2*gap);
 if(layer&&!code)continue;
 if(z>=6&&(item.includes('belt')||item.includes('inserter')||item=='splitter')){
 c.save();c.translate(x+z*d/2,y+z*e/2);c.rotate(Math.PI*dir/8+(item.includes('inserter')?Math.PI:0));c.beginPath();c.moveTo(-.25*z,.14*z);c.lineTo(0,-.17*z);c.lineTo(.25*z,.14*z);c.lineWidth=Math.max(1,z*.105);c.strokeStyle=item.includes('underground')?'#ffffff':'#162639';c.stroke();c.restore()}
 if(z>=10&&r&&d>=2){c.font='bold '+Math.min(16,z*.72)+'px system-ui';c.fillStyle='#0d2330';c.textAlign='center';c.fillText(r.split('-').map(a=>a[0].toUpperCase()).join(''),x+d*z/2,y+e*z/2+z*.2)}
 }
 if(layer?.area){
   const [l,t,r,b]=layer.area;
   c.save();c.strokeStyle='#aedcf4';c.lineWidth=1;c.setLineDash([4,6]);
   c.strokeRect(X+l*z,Y+t*z,(r-l+1)*z,(b-t+1)*z);c.restore();
 }
 route();mark();if(layer?.history&&active<0){focusLabel.textContent=layer.label+' · In view '+standing.toLocaleString()+' seen built, '+orders.toLocaleString()+' accepted without confirmation · Counted once per position and item';return}
 if(layer?.area&&active<0){focusLabel.textContent='In view   ·   '+standing.toLocaleString()+' standing   ·   '+ghosts.toLocaleString()+' ghosts   ·   Dashed outline shows surveyed area. Dim sites have no matching reading.';return}
 if(layer&&active<0){focusLabel.textContent=layer.label+' · In view '+standing+' standing, '+ghosts+' ghosts, '+(n-standing-ghosts)+' unconfirmed placements · Hover for inventory';return}
 if(active<0){focusLabel.textContent=tabs[ix][0]+' · '+n.toLocaleString()+' planned placements in view · Point to a machine for its recipe';return}
 const [a,b,d,e,k]=rows[active],[tag,s,item,r]=names[k],[u,v]=field.origins[active]||[a,b];const status=layer?(['Unconfirmed',layer.history?'Seen built':'Standing','Ghost','Order accepted'][layer.state[active]||0]+' · '):'';
 focusLabel.textContent=status+(r?r+' · ':'')+item+' · '+(active>=field.planned?'Observed site':s+'.fkp · '+tag)+' · ('+u+', '+v+')'+(layer?.detail[active]?' · '+layer.detail[active]:'')}
can.onpointerdown=e=>{can.setPointerCapture(e.pointerId);drag=[e.clientX-X,e.clientY-Y]};
can.onpointerup=can.onpointercancel=()=>drag=null;
can.onpointermove=e=>{if(drag){X=e.clientX-drag[0];Y=e.clientY-drag[1];active=-1;draw();return}
 let x=(e.offsetX-X)/z,y=(e.offsetY-Y)/z,a=rows.findLastIndex(([i,j,d,f,k],index)=>visibleRow(index,k)&&i<=x&&x<i+d&&j<=y&&y<j+f);if(a!==active){active=a;draw()}};
can.onwheel=e=>{e.preventDefault();let q=Math.min(62,Math.max(.25,z*Math.exp(-e.deltaY*.0018)));X=e.offsetX-(e.offsetX-X)*q/z;Y=e.offsetY-(e.offsetY-Y)*q/z;z=q;active=-1;draw()};
function resize(){const d=window.devicePixelRatio||1;w=can.clientWidth;h=can.clientHeight;can.width=w*d;can.height=h*d;c.setTransform(d,0,0,d,0,0);select(ix)}
window.onresize=resize;resize()
</script></html>"""


def render(entries):
    # A scout can look at an empty patch before the mine order is accepted.
    # Keep that read in the replay. Only offer map layers with observations.
    world=entries[2]
    world['surveys']=[s for s in world['surveys']
                      if s['state'] or s.get('enemies') or s.get('wholeMap') or s.get('totals')]
    print(world['planned'],'planned placements from FK stamps')
    Path('Kilnway-atlas.html').write_text(PAGE.replace('__FK__',json.dumps(entries,separators=(',',':'))),encoding='utf8')


if __name__=='__main__':
    render(data())
