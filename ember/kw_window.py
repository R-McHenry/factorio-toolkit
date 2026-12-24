"""Compare common game ticks or run an observation from Kilnway.

  python -B kw_window.py --brief kw_gearfront136 kw_directarms108 --end 108
  python -B kw_window.py kw_spring136 kw_watch132 --start 115 --end 132
  python -B kw_window.py --play kw_next --end 127
  python -B kw_window.py --parallel --final-only --play kw_next98 --end 98
"""
from pathlib import Path
import argparse,json,re,sys

BASE=Path('../.game/ember')
ITEMS=('iron-plate steel-plate copper-plate stone stone-brick stone-furnace transport-belt underground-belt splitter '
    'inserter long-handed-inserter fast-inserter assembling-machine-1 assembling-machine-2 '
    'storage-chest small-electric-pole roboport construction-robot electric-mining-drill steel-furnace pipe pipe-to-ground '
    'steam-engine boiler gun-turret firearm-magazine steel-chest chemical-plant storage-tank piercing-rounds-magazine logistic-robot military-science-pack explosives land-mine electronic-circuit advanced-circuit battery '
    'automation-science-pack logistic-science-pack chemical-science-pack production-science-pack '
    'utility-science-pack space-science-pack processing-unit low-density-structure rocket-fuel '
    'uranium-ore uranium-fuel-cell heat-exchanger steam-turbine nuclear-reactor rocket-part').split()


def record(stem,ext):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',stem):
        raise ValueError('Pass a record name without path or extension.')
    path=BASE/'plays'/(stem+ext)
    # Read a recorded comparison from the independent field by the same name.
    # New records stay in BASE. A primary record always wins as one unit.
    if BASE.name=='ember' and not (BASE/'plays'/(stem+'.jsonl')).exists():
        for folder in ('ember-parallel','ember-reach'):
            other=BASE.with_name(folder)/'plays'/(stem+ext)
            # Keep new surveys next to the record, including live previews.
            if (other.parent/(stem+'.jsonl')).exists():return other
    return path


def structures(row):
    """Count fixed Nauvis structures on the same basis as a paused field survey."""
    return sum(n for name,n in row['stands'].items()
               if name not in ('construction-robot','logistic-robot','item-request-proxy','spidertron')
               and not name.startswith('spidertron-leg-'))


def read(stem):
    rows={}
    patrols={}
    with record(stem,'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if 'kw_patrol.lua' in line and 'patrol' in line:
                action=json.loads(line)
                for reply in (action.get('changed') or {}).get('lines',[]):
                    if '"patrol"' in reply:
                        patrol=json.loads(reply)
                        patrols[patrol['at']]=patrol
            if '"interval"' not in line:continue
            r=json.loads(line)
            if r.get('row')=='interval':
                rows[r['tick']]=r
    # A reused prefix stores actions before the interval readings. Associate
    # patrols by game tick so no reading inherits a future combat report.
    if patrols:
        times=sorted(patrols,reverse=True)
        patrol=None
        for t in sorted(rows):
            while times and times[-1]<=t:patrol=patrols[times.pop()]
            if patrol is not None:rows[t]['patrol']=patrol
    if not rows:raise ValueError('No interval readings in '+stem)
    return rows


def report(series,start=None,end=None,brief=False):
    common=set.intersection(*(set(d) for d in series.values()))
    times=sorted(t for t in common if (start is None or t>=3600*start) and
                 (end is None or t<=3600*end))
    if len(times)<2:raise ValueError('Need two or more common observation ticks.')
    a,b=times[0],times[-1]
    last=next(t for t in times if t>=b-5*3600)
    print(f'Shared game minutes {a/3600:g} to {b/3600:g}. Recent window {(b-last)/3600:g} min.')
    if brief:
        # One row per run, always at identical ticks. Counts on the left
        # are standing. The rest are items made during the common window.
        products=('electric-mining-drill','inserter','long-handed-inserter','assembling-machine-1',
                  'assembling-machine-2','engine-unit','advanced-circuit','chemical-science-pack')
        width=max(6,max(map(len,series)))
        print(f'{"record":<{width}}  sites ports  bots  open | drill  arms  long   AM1   AM2 motor  reds  blue | research')
        for name,d in series.items():
            r=d[b]
            station=(structures(r),r['stands'].get('roboport',0),sum(r['robots']),sum(r['ghosts'].values()))
            made=[r['made'].get(k,0)-d[a]['made'].get(k,0) for k in products]
            tech,progress=r['research'][:2]
            print(f'{name:<{width}} '+''.join(f'{n:6d}' for n in station)+' |'+''.join(
                  f'{n:6d}' for n in made)+f' | {tech} {progress:.1%}')
        return
    totals=[]
    for name,d in series.items():
        prev,now=d[a],d[b]
        def change(field,key,since=a):
            return now[field].get(key,0)-d[since][field].get(key,0)
        def combat(k):
            return sum(now['alerts'].get(k,{}).values())-sum(prev['alerts'].get(k,{}).values())
        low,at=min((d[t]['power']['0']['met'],t) for t in times)
        tech,progress=now['research'][:2]
        print(f'\n{name}    {tech} {progress:.1%}    builders {sum(now["robots"])} '
              f'({now["robots"][1]} idle)    grid minimum {low:.1%} at {at/3600:g}m')
        killed=now['alerts'].get('kills',{})
        enemy=sum(n-prev['alerts'].get('kills',{}).get(k,0) for k,n in killed.items()
                  if k.endswith(('-biter','-spitter','-spawner','-worm-turret')))
        print(f'  Enemy kills {enemy}    losses {combat("lost")}    open ghosts {sum(now["ghosts"].values())}')
        alerts=now['alerts']
        print('  FK reports',sum(alerts.get('out-of-reach',{}).values()),'jobs outside construction range,',
              sum(alerts.get('no-robots',{}).values()),'in range waiting for builders,',
              sum(alerts.get('no-material',{}).values()),'ghosts short of parts (may overlap).')
        lost=prev['alerts'].get('lost',{})
        first=next((t for t in times if d[t]['alerts'].get('lost',{})!=lost),None)
        if first is not None:
            damaged=sorted(((n-lost.get(k,0),k) for k,n in d[first]['alerts']['lost'].items() if n>lost.get(k,0)),reverse=True)
            print(f'  First losses by {first/3600:g}m    '+', '.join(f'{k} {n}' for n,k in damaged[:6]))
        print(f'  Haulers {sum(now["logistic"])} ({now["logistic"][1]} idle)    '
              f'armed turrets {now["stands"].get("gun-turret",0)-now["alerts"].get("no-ammo",{}).get("gun-turret",0)}')
        patrol=now.get('patrol')
        if patrol:
            print(f'  Patrol at {patrol["at"]/3600:g}m    rows {patrol["rows"]}    missing {patrol["missing"]}    '
                  f'nests {len(patrol["nests"])}    worms {len(patrol["worms"])}    units {patrol["units"]}    '
                  f'volley {patrol["volley"]}    closed {patrol["closed"]}')
        def owed(k):return now['owed'].get(k,0)
        def missing(k):return now['ghosts'].get(k,0)
        paused=sorted((owed(k),k) for k in ITEMS if owed(k)>0 and change('made',k,last)==0)
        print('  Orders with zero recent production   '+(', '.join(f'{k} {n}' for n,k in reversed(paused[-6:])) or 'none'))
        totals.append({k:(change('made',k),change('made',k,last),change('stands',k),
                         now['stock'].get(k,0),missing(k),owed(k)) for k in ITEMS})
    print('\n'+f'{"Item":26}'+''.join(f'{k:>36}' for k in series))
    print(' '*26+f'{"made  last  live stock ghost  owed":>36}'*len(series))
    for k in ITEMS:
        if not any(any(t[k]) for t in totals):continue
        print(f'{k:26}'+''.join(''.join(f'{n:6d}' for n in t[k]) for t in totals))
    print('Live is the net change in standing buildings. Stock, ghosts and orders are end values.')
    return a,b


# Group the actual orders from each record, including older runs with a
# different footprint. Read all pieces of one stamp from the same survey.
FRONTS={
    'Nuclear':'isotopes cellshop uranium reactorTools lakeside lakePaving turbines southTie',
    'Western supply':'westRelay westQuarry westRoad quarrySeven steelExport portBend westBooster westAnchor westPort westDig westMix westRow westBins westLink relaySteel westFuel coalHopper rowFuel bankFuel linePress labPush drillCircuits westCoal westTunnels coalReserve westBelts',
    'Power and robots':'prime campusWorkers campusHaulers upperCopper hiveFuel driveRelay driveCell driveMotor driveFrames hatchery hatchJoin hatchTip wingBridge frameLift poleWire plateBuffer copperPass pipeShop oilKit boardBridge',
    'Construction':'pitCrew portWorks westBuffer bank speedway pressOre pressCross beltMill primeMetals primeCore techGears cratePress machineFeed machineStore oreInfill copperInfill armWing armSpan eastPower plantWorks mill cuMill shop',
    'Relay inputs':'steelLift motorSteelLine motorQueue motorIron blueTail drillMetal steamIron northCopperRow redOre redOverflow redSpur portChips',
    'Districts':'plantUtilities plantEastIron plantService plantCopper plantIndustry plantOil plantBulk plantMall plantCampus plantBrick plantAdvanced plantNuclear plantHeavy plantFlight plantStone',
    'Approaches':'westGuard bankWall ridgeGuard highGuard innerGuard northGuard guardShop guardBins',
    'Reinvestment':'starter study scienceBoards frameSteel frameIron caseShop caseFeed westBlanks poleFeed longBin robotBoards wireAssist foundryArms foundryFast builderOutput swarmWing courier',
    'Eastern metals':'reach east1 east2 oreReach lead eastOre steelrow backhaul bins',
    'Quarry':'pitDrills eastpit nearStone pitFace quarryHead stonePress fireBrick',
    'Explosives':'gray grayHandling grayTransfers grayRapid studyBoost chargeTools kilnPair kilnNorth kilnSouth siegeFeed blast blastStore charges chargeEast',
    'Perimeter':'pitGuard rimWest1 rimRidge1 rimQuarry1 rimLake1 rimSouth1 rimEast1 rimCliff1 inlandMeadow',
    'Flight':'deckShop flightStores dockBins dockWire dockOre dockPaving dockRamp dockRefining dockHoses midRocketSilo midStarter midLandingPad midFoundations siloStop',
}


def fronts(stem,end=None):
    from collections import Counter
    from kw_districts import furnace_readings
    offsets=furnace_readings()
    wanted=set(' '.join(FRONTS.values()).split())
    stamps={}
    submitted={}
    readings={}
    upgrades={}
    with record(stem,'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if 'paste ' not in line and 'seen' not in line and 'upgrade @' not in line:continue
            r=json.loads(line)
            at=r.get('tick') or r.get('done')
            if not at or (end and at>end*3600):continue
            tag=r.get('name')
            if r['row']=='action' and r.get('done'):
                change=re.fullmatch(r'upgrade @(-?\d+),(-?\d+) ([\w-]+) ([\w-]+)',r.get('words',''))
                if change:
                    x,y,old,new=change.groups()
                    upgrades[int(x),int(y),old]=new
            if r['row']=='action' and tag in wanted and r['words'].startswith('paste '):
                # Count accepted sites only. A held paste still carries intentions.
                delta=r.get('changed') or {}
                pieces=delta.get('pasted') or []
                if pieces:
                    stamps[tag]=[(tuple(q),n) for q,n,*_ in pieces]
                    submitted.setdefault(tag,at)
            if r['row']!='view' or not r['words'].startswith('read '):continue
            box=re.fullmatch(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',r['words'])
            if not box:continue
            x0,y0,x1,y1=map(int,box.groups())
            live={}
            for key,b in r['result']['seen'].items():
                i,j,name=key.split('/')[-1].split(',')
                name=name.split('#')[0]
                q=int(i),int(j),name
                live[offsets.get(q,q)]=b
            for label,items in stamps.items():
                if not all(x0<=x<=x1 and y0<=y<=y1 for (x,y),n in items):continue
                gaps=Counter()
                running=Counter()
                cargo=Counter()
                changed=0
                missing=[]
                for (x,y),n in items:
                    obs=live.get((x,y,n),{})
                    # A recorded upgrade only counts after a survey sees its replacement.
                    if not obs and (x,y,n) in upgrades:
                        new=upgrades[x,y,n]
                        target=live.get((x,y,new),{})
                        if target.get('state')=='standing':
                            obs=target
                            changed+=1
                    state=obs.get('state')
                    if state=='standing':
                        if n in ('stone-furnace','steel-furnace','electric-mining-drill','assembling-machine-1','assembling-machine-2'):
                            running[obs.get('doing') or 'standing']+=1
                        if 'belt' in n or n=='splitter':
                            for _,kind,num in obs['holds']:cargo[kind]+=num
                        continue
                    missing.append((x,y))
                    if state=='ghost':gaps[n]+=1
                    else:gaps['absent or changed']+=1
                readings[label]=(at,len(items),gaps,running,cargo,changed,missing)
    print(f'\n{stem}   Standing / ordered in the last survey covering each entire stamp')
    # Use the archived plan for this replay. A missing row can mean the order
    # never went out, even when the workshop that supplies it was already built.
    source=record(stem,'.plan')
    if source.exists():
        planned=set(re.findall(r'^  (\w+): paste ',source.read_text(encoding='utf8'),re.M))
        critical=('westRelay westQuarry westRoad westBooster westPort steelExport frameSteel frameIron scienceBoards hiveFuel upperCopper westDig westMix westRow relaySteel portWorks machineFeed '
                  'armWing armSpan beltMill pressOre speedway bank robotBoards foundryArms '
                  'westBelts westTunnels steelLift').split()
        waiting=[t for t in critical if t in planned and t not in submitted]
        print('  Construction supply orders still to issue    '+(', '.join(waiting) or 'none'))
    for group,labels in FRONTS.items():
        for tag in labels.split():
            if tag not in readings:continue
            t,count,gaps,running,cargo,changed,missing=readings[tag]
            detail=', '.join(f'{n} {v}' for n,v in gaps.most_common(3))
            if 0<len(missing)<=3:detail+=' at '+', '.join(f'({x},{y})' for x,y in missing)
            if changed:detail+=f'  upgraded {changed}'
            print(f'  {group:16} {tag:17} {t/3600:6.2f}m  {count-sum(gaps.values()):4d}/{count:<4d} ordered {submitted[tag]/3600:.2f}m  {detail}')
            if group in ('Western supply','Construction') and (running or cargo):
                parts=[]
                if running:parts.append('machines '+', '.join(f'{k} {v}' for k,v in running.most_common()))
                if cargo:parts.append('belt contents '+', '.join(f'{k} {v}' for k,v in cargo.most_common()))
                print(' '*38+' · '.join(parts))
    unseen=sorted(set(stamps)-readings.keys())
    if unseen:print('  Awaiting full survey    '+', '.join(unseen))


def workshop_gaps(stem,end=None):
    """Find blocked machinery and its pending feeds in the latest individual site reads."""
    from collections import Counter
    last={}
    # Give each read authority over its rectangle, even if a previous building
    # has disappeared. The factory can change recipes while the replay runs.
    with record(stem,'.jsonl').open(encoding='utf8') as stream:
        for line in stream:
            if 'seen' not in line or 'read ' not in line:continue
            r=json.loads(line)
            if r.get('row')!='view' or (end and r['tick']>end*3600):continue
            box=re.fullmatch(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',r['words'])
            if not box:continue
            x0,y0,x1,y1=map(int,box.groups())
            for x,y in list(last):
                if x0<=x<=x1 and y0<=y<=y1:del last[x,y]
            for k,b in r['result']['seen'].items():
                x,y,n=k.split('/')[-1].split(',')
                n=n.split('#')[0]
                if b['state']!='standing' or not (n.startswith('assembling-machine-') or n.endswith('-furnace') or n=='chemical-plant'):continue
                last[int(x),int(y)]=r['tick'],n,b
    print(f'\n{stem}   Latest machine readings by site')
    groups=Counter(b.get('doing') or 'unknown' for t,n,b in last.values())
    print('  '+', '.join(f'{k} {v}' for k,v in groups.most_common()))
    for desc,kind in [('Blocked output','full_output'),('Unfilled deliveries','item_ingredient_shortage')]:
        data=[]
        for (x,y),(t,n,b) in last.items():
            if b.get('doing')!=kind:continue
            qty=Counter()
            if kind=='full_output':
                for slot,k,count in b['holds']:
                    if slot=='crafter_output':qty[k]+=count
            else:
                for k,count in b.get('awaits',[]):qty[k]+=count
            if qty:data.append((-sum(qty.values()),x,y,t,n,qty))
        print(f'  {desc} at {len(data)} sites. Up to 12 largest shown.')
        for _,x,y,t,n,qty in sorted(data)[:12]:
            pos=f'({x},{y})'
            print(f'    {t/3600:6.2f}m  {pos:11} {n:22} '+', '.join(f'{k} x{q}' for k,q in qty.most_common()))


def supplies(stem,rows,end=None):
    """Compare production with the actual hands at the two starter presses."""
    hands={(20,30):'gear',(18,31):'board',(20,34):'pickup',(28,34):'drill',
           (-8,42):'circuit out',(-8,44):'circuit in',(-8,48):'gears',(-10,46):'arm out'}
    planfile=record(stem,'.plan')
    source=planfile.read_text(encoding='utf8') if planfile.exists() else ''
    direct=any(stem+'.fkp' in source for stem in ('kw_foundryarms_link','kw_firstshift','kw_firstshift_iron'))
    if direct:
        hands.update({(-9,43):'direct boards',(-10,43):'arm return'})
    start=rows[min(rows)]
    endtick=min(max(rows),end*3600) if end is not None else max(rows)
    print(stem,'survey   totals | arms  long  drills  AM2  belts  steel  reds  ports  builders | absent hands')
    seen=set()
    def show(tick,status):
        interval=max(t for t in rows if t<=tick)
        b=rows[interval]
        def made(k):
            return b['made'].get(k,0)-start['made'].get(k,0)
        values=[made(k) for k in ('inserter','long-handed-inserter','electric-mining-drill',
                  'assembling-machine-2','transport-belt','steel-plate','advanced-circuit','roboport')]
        print(f'{tick/3600:6.2f}  {interval/3600:6.2f}',*(f'{n:5d}' for n in values),f"{sum(b['robots']):6d}",' | ',status)
    with record(stem,'.jsonl').open('rb') as stream:
        for line in stream:
            if b'"seen"' not in line:continue
            r=json.loads(line)
            if r.get('row')!='view' or r['tick']>endtick or r['tick'] in seen:continue
            bounds=re.fullmatch(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',r['words'])
            if not bounds:continue
            x,y,i,j=map(int,bounds.groups())
            if not all(x<=a<=i and y<=b<=j for a,b in hands):continue
            live=set()
            for key,info in r['result']['seen'].items():
                x,y,n=key.split('/')[-1].split(',')
                if 'inserter' in n and info['state']=='standing':live.add((int(x),int(y)))
            absent=[name for q,name in hands.items() if q not in live]
            seen.add(r['tick'])
            show(r['tick'],', '.join(absent) or f'all {len(hands)} installed')
    if endtick not in seen:show(endtick,'production through last interval')
    furnace_supply(stem,endtick)


def furnace_supply(stem,endtick):
    """Check actual hopper transfers and western production on matching wide surveys."""
    from collections import Counter
    from fk.api import read_layout
    from kw_districts import furnace_readings
    offsets=furnace_readings()
    districts={}
    for key,source in [('drills','kw_westmill_pit'),('iron','kw_westmill_bank'),
                       ('steel','kw_relayworks_steel'),('new copper','kw_cured')]:
        layout=read_layout(source+'.fkp')
        districts[key]={layout.xy(e) for e in layout.entities.values()
                        if (e.name=='electric-mining-drill' if key=='drills' else e.name.endswith('-furnace'))}
    bins={'west':((-78,50),(-78,51)), 'row':((-60,53),(-60,54)), 'bank':((-21,64),(-21,63))}
    monitored=set.union(*districts.values(),*(set(pair) for pair in bins.values()))
    tools={(-56,66):'west',(-16,53):'row',(0,2):'starter'}
    ports={(-106,47):'mine',(77,58):'arms',(-81,47):'steel',(127,88):'bus'}
    snapshot=record(stem,'.plan')
    plan=snapshot.read_text() if snapshot.exists() else ''
    wing=read_layout('kw_armworks.fkp' if 'paste kw_armworks.fkp' in plan else 'kw_stores_arms.fkp')
    wing_sites={wing.xy(e):e.name for e in wing.entities.values()}
    reserve=(54,51)
    input_belts={(x,y) for x in range(-108,-76) for y in (55,65)}
    paired={(x,53) for x in range(-48,-33,2)}
    blanks={(-23,53),(-28,70),(-4,6),(-65,46)}
    extras=input_belts|paired|blanks|{(-49,63),(-73,71),(-8,43),(-80,50)}
    print('Survey  Coal in bins and pickup status  |  Working / installed / planned machines')
    with record(stem,'.jsonl').open('rb') as stream:
        for line in stream:
            if b'"seen"' not in line:continue
            r=json.loads(line)
            if r.get('row')!='view' or r['tick']>endtick:continue
            box=re.fullmatch(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',r['words'])
            if not box:continue
            x0,y0,x1,y1=map(int,box.groups())
            if not all(x0<=x<=x1 and y0<=y<=y1 for x,y in monitored):continue
            at={}
            keys_at={}
            coverage={q:'absent' for q in ports if x0<=q[0]<=x1 and y0<=q[1]<=y1}
            for key,info in r['result']['seen'].items():
                x,y,name=key.split('/')[-1].split(',')
                point=int(x),int(y),name.split('#')[0]
                q=offsets.get(point,point)[:2]
                if point[2]=='roboport' and q in coverage:
                    coverage[q]=info['doing'] if info['state']=='standing' else info['state']
                if (q in monitored or q in tools or q in extras or q in wing_sites or q==reserve) and info['state']=='standing':
                    at[q]=(point[2],info)
                    keys_at[q]=key
            line=[]
            for name,(box,arm) in bins.items():
                kind,obs=at.get(box,('',{}))
                n=sum(n for _,item,n in obs.get('holds',[]) if item=='coal')
                action=at.get(arm,('',{}))[1].get('doing','no arm')
                if action.startswith('waiting_for_'):action='waiting'
                line.append(f"{name} {n if kind.endswith('chest') else 'no bin'} {action}")
            numbers=[]
            for name,points in districts.items():
                state=Counter(at[q][1]['doing'] for q in points if q in at and
                              at[q][0].endswith('drill' if name=='drills' else 'furnace'))
                numbers.append(f"{name} {state['working']}/{sum(state.values())}/{len(points)}")
            if reserve in at:
                n=sum(n for _,item,n in at[reserve][1].get('holds',[]) if item=='coal')
                line.append(f"pit {n}")
            print(f"{r['tick']/3600:6.2f}",', '.join(line),' | ', ', '.join(numbers))
            presses=[]
            for q,key in tools.items():
                if q not in at or not at[q][0].startswith('assembling-machine-'):continue
                obs=at[q][1]
                stock=Counter()
                for _,item,n in obs.get('holds',[]):stock[item]+=n
                recipe=dict(r['result']['layout']['entities'][keys_at[q]]['attrs']).get('recipe','')
                if recipe!='roboport':continue
                presses.append(key+' '+'/'.join(str(stock[item]) for item in
                               ('steel-plate','iron-gear-wheel','advanced-circuit')))
            if presses:print('       Port presses, steel/gears/red circuits (45 each)  '+', '.join(presses))
            if coverage:
                print('       Port sites  '+', '.join(ports[q]+' '+v for q,v in coverage.items()))
            if all(x0<=x<=x1 and y0<=y<=y1 for x,y in wing_sites):
                built=sum(q in at and (at[q][0]==name or
                          (name=='assembling-machine-1' and at[q][0]=='assembling-machine-2'))
                          for q,name in wing_sites.items())
                print(f'       Inserter wing installed  {built}/{len(wing_sites)}')
            def stored(group,item):
                return sum(n for q in group if q in at
                           for _,k,n in at[q][1].get('holds',[]) if k==item)
            def bin_state(q):
                name,obs=at.get(q,('',{}))
                if not name.endswith('chest'):return 'missing'
                return obs.get('doing','unknown').replace('out_of_logistic_network','out of range')
            mixed=[]
            for q in sorted(input_belts & at.keys()):
                lanes={}
                for lane,k,n in at[q][1].get('holds',[]):
                    if n:lanes.setdefault(lane,set()).add(k)
                if any(len(v)>1 for v in lanes.values()) or sum('coal' in v for v in lanes.values())>1:
                    mixed.append(q)
            print('       Furnace outputs  iron',stored(paired,'iron-plate'),
                  'steel',stored(districts['steel'],'steel-plate'),
                  '  Chest blanks in presses',stored(blanks,'steel-chest'))
            print('       Steel bin',bin_state((-73,71)),'  Export',bin_state((-49,63)),
                  '  Inserter bin',bin_state((-8,43)),'  Mixed lanes',len(mixed),
                  'of',len(input_belts & at.keys()),'observed',mixed[:2] if mixed else '')


def starter(stem,end=None):
    """A converted assembler must never put construction parts into the science belt."""
    from collections import Counter
    checks=0
    incidents=[]
    names='builderOutput foundryArms robotBoards scienceCopper scienceIron sideLanes wirePlate grayHandling gray charges chargeTools swarmFuel auto pitFuel westRelay westQuarry westDig westRow relaySteel westBelts portWorks frameSteel frameIron motorQueue scienceBoards steelExport coalHopper rowFuel bankFuel armWing armSpan eastPower northCopperRow motorIron grayTransfers redOre redOverflow redSpur studyBoost'.split()
    stamps={}
    for line in record(stem,'.jsonl').open('rb'):
        if b'"view"' not in line and b'"action"' not in line:continue
        r=json.loads(line)
        if r['row']=='action' and r.get('name') in names:
            done,built=r.get('done'),r.get('built')
            if not done or (end and done>3600*end):continue
            if built and (not end or built<=3600*end):stamps[r['name']]=f'{built/3600:.2f}m'
            else:stamps.setdefault(r['name'],'ordered')
        if r['row']!='view' or not r['words'].startswith('read ') or (end and r['tick']>3600*end):continue
        on_belt=Counter()
        count=0
        for k,b in r['result']['seen'].items():
            if k.split('/')[-1] not in ('12,-1,transport-belt','13,-1,transport-belt') or b['state']!='standing':continue
            count+=1
            for _,item,n in b['holds']:
                if not item.endswith('-science-pack'):on_belt[item]+=n
        if count:
            checks+=1
            if on_belt:incidents.append((r['tick']/3600,dict(on_belt)))
    print(stem,'   Starter orders and completion minute')
    for row in (names[:7],names[7:14],names[14:]):
        print('  '+'    '.join(f'{name} {stamps.get(name,"pending")}' for name in row))
    print(f'  Lab belt at (12,-1) and (13,-1) surveyed {checks} times. Surveys with construction items {len(incidents)}.')
    if incidents:print('  First unexpected cargo at %.2fm'%incidents[0][0],incidents[0][1])
    return checks,incidents


def window(minutes,planfile='kilnway-open.plan'):
    source=Path(planfile).read_text(encoding='utf8')
    m=re.search(r'(?m)^end (\d+)m\s*\Z',source)
    if not m or not source.startswith('from steady50_ninety\n'):
        raise ValueError('Expected the continuous Kilnway campaign.')
    # Keep the four-hour benchmark in source. A preview may shorten it or
    # follow the original orders further without adding a staging point.
    if minutes<=90:raise ValueError('Observation must end after the 90-minute opening.')
    from fk.planner import plan as parser
    s=source[:m.start()]+f'end {minutes}m\n'
    doc=parser.parse(s)
    parser.check(doc)
    parser.check_names(doc)
    return s


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('names',nargs='*')
    ap.add_argument('--start',type=int)
    ap.add_argument('--end',type=int,help='Absolute game minute. A preview may continue beyond the source end.')
    ap.add_argument('--brief',action='store_true',help='Compare installed capacity and production at the same game ticks in one row per run.')
    ap.add_argument('--fronts',action='store_true',help='Check installed pieces against issued stamp orders in recorded site reads.')
    ap.add_argument('--supply',action='store_true',help='Compare construction output and both sets of starter inserters.')
    ap.add_argument('--starter',action='store_true',help='Check early build milestones and the original lab belt for misplaced items.')
    ap.add_argument('--workshops',action='store_true',help='Show full outputs and unfilled ingredient deliveries with coordinates.')
    ap.add_argument('--plan',choices=['kilnway.plan','kilnway-open.plan'],default='kilnway-open.plan')
    ap.add_argument('--play',metavar='NEW_RECORD')
    ap.add_argument('--parallel',action='store_true',help='Play in the separate ember-parallel private field.')
    ap.add_argument('--final-only',action='store_true',help='Omit intermediate checkpoint saves during this preview. Keep every scheduled look, interval and final save.')
    args=ap.parse_args()
    if (args.parallel or args.final_only) and not args.play:
        ap.error('--parallel and --final-only apply to --play only.')
    base=BASE.with_name('ember-parallel') if args.parallel else BASE
    code=0
    if args.play:
        if not args.end:ap.error('Give the observation minute with --end.')
        import kw_looks as k
        source=window(args.end,args.plan)
        path=record(args.play,'.plan')
        if args.parallel:
            path=base/'plays'/path.name
        if record(args.play,'.jsonl').exists() or path.exists():ap.error('Use a fresh record name.')
        # FK resolves every relative layout and Lua reference beside the plan.
        # Use an exclusive sibling while playing and archive the copy afterward.
        local=Path('preview_'+args.play+'.plan')
        with local.open('x',encoding='utf8',newline='\n') as f:f.write(source)
        k.install()
        try:
            # Large surveys can take longer than FK's ten-second transport
            # timeout. Extend only this private run. Keep the game clock intact.
            from fk.game.server import Server
            from unittest.mock import patch
            start=Server.start
            def start_field(server, **options):
                options.setdefault('rcon_timeout',60.0)
                return start(server,**options)
            # A short test needs one world snapshot at its observation tick.
            # Leave all FK readings, actions and the unconditional final save intact.
            driver=k.field.driver
            spacing=(args.end+1)*3600 if args.final_only else driver.CHECKPOINT_TICKS
            with patch.object(Server,'start',start_field), patch.object(driver,'CHECKPOINT_TICKS',spacing):
                code=k.field.main(['sim','play',str(local),'--folder',str(base),'--new-record','--record',args.play])
        finally:
            if not path.exists():local.rename(path)
        if not record(args.play,'.jsonl').exists():return code or 1
        args.names.append(args.play)
    if not args.names:ap.error('Give at least one record name or --play.')
    rows={s:read(s) for s in args.names}
    if args.play and len(rows[args.play])<2:
        print('Stopped before a second interval. Check',record(args.play,'.log'))
        return code or 1
    report(rows,args.start,args.end,brief=args.brief)
    if args.supply:
        for name in args.names:supplies(name,rows[name],args.end)
    if args.fronts:
        for name in rows:fronts(name,args.end)
    if args.starter or args.play:
        for name in rows:starter(name,args.end)
    if args.workshops:
        for name in rows:workshop_gaps(name,args.end)
    if args.play:
        final=max(rows[args.play])
        print(f'Recorded through {final/3600:g}m. FK exit status {code}.')
        if final<args.end*3600:return code or 1
    return code


if __name__=='__main__':sys.exit(main())
