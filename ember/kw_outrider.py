"""Check both mining routes and the starter dock in real construction surveys.

    python -B kw_outrider.py [kw_trestle111 ...]
"""
from collections import Counter
from pathlib import Path
import json
import sys

from fk.api import read_layout
from kw_window import record

STAMP = ('kw_district_eastiron','kw_firstmill_east2')
CARGO = ('electric-mining-drill','transport-belt','splitter','small-electric-pole')


def manifest():
    result = {}
    for stamp in STAMP:
        view = read_layout(stamp+'.fkp')
        for e in view.entities.values():
            pt = view.xy(e)
            assert pt not in result
            result[pt] = e.name
    return result


ROUTE = ((283,-53,38),(269,-25,21),(249,-41,48),(246,-10,48),(213,-9,46),
         (180,8,46),(147,9,46),(114,9,46),(92,14,46))


QUARRY="""  game --file spider.lua go 68,-6
  when arrived kit-spider
  at +52s
  game --file spider.lua state
  read 58,-24,82,12"""


BOARDS="""  # Close the red circuit feed while the two eastern arms are still nearby.
  game --file spider.lua go 12,-24
  when arrived kit-spider
  at +26s
  game --file spider.lua go 48,-24
  when arrived kit-spider
  at +36s
  game --file spider.lua state
  read -7,-40,65,-15"""


def circuit(dock=False):
    lines=BOARDS.splitlines()+QUARRY.splitlines()
    for i,(x,y,seconds) in enumerate(ROUTE):
        via='' if i else '165,-3 '
        lines.extend([f'  game --file spider.lua go {via}{x},{y}',
                      '  when arrived kit-spider', f'  at +{seconds}s'])
    lines+=['  game --file spider.lua state','  read 84,-70,304,42',
            '  game --file spider.lua go -32,4 14,4','  when arrived kit-spider',
            '  '+('shuttleDock: ' if dock else '')+'game --file spider.lua state']
    return '\n'.join(lines)


WORKSHOPS = ((-81,39,40),(-73,63,40),(-106,62,40),(-129,67,30),(-143,75,42),(-60,26,22))
SHOP_STAMPS = ('rigshop','westport','machinefeed','linepress','linepress_out','westbelts','westtunnel',
               'relayworks_steel','westmill_bank','wellpipe','westmill_pit')


def orders():
    """The spider always returns before the second loading order."""
    lines=[circuit(True),"""]
# One crew visits the western shops and pit, reloads, then closes the eastern line.
on oreShuttle repeat 20m when done shuttleDock and arrived kit-spider and stands roboport < 21 and (ghosts transport-belt >= 80 or ghosts electric-mining-drill >= 6) and (have transport-belt >= 100 or have electric-mining-drill >= 2) do [
  game --file kw_dock.lua westWorks
  at +138s
  game --file spider.lua state"""]
    for x,y,t in WORKSHOPS:
        lines.extend([f'  game --file spider.lua go {x},{y}',
                      '  when arrived kit-spider', f'  at +{t}s'])
    lines.append("""  game --file spider.lua state
  read -163,6,-39,95
  game --file spider.lua go -32,4 14,4
  when arrived kit-spider
  game --file kw_dock.lua east
  at +138s
  game --file spider.lua state""")
    lines.append(circuit())
    return '\n'.join(lines)


def workshop_stops(plan):
    targets={}
    for stamp in SHOP_STAMPS:
        l=read_layout('kw_'+stamp+'.fkp')
        targets.update({l.xy(e):e.name for e in l.entities.values()})
    presses=read_layout('kw_machinefeed.fkp')
    machines=[presses.xy(e) for e in presses.entities.values() if e.name=='assembling-machine-1']
    assert len(machines)==5 and all(max(abs(x+72),abs(y-37))<=18 for x,y in machines)
    # With three tiles of parking tolerance and a 3x3 footprint, none of
    # the four competing machines seen at 98m53s can take the first five.
    early={(-56,66),(-60,66),(-67,65),(-71,65)}
    assert all(y-37-3-1.5>21.213 and max(abs(x+72),abs(y-65))<=18 for x,y in early)
    assert len(machines)+len(early)+1==10
    assert 'at 94m\n  machineFeed: paste kw_machinefeed.fkp' in plan
    distances={p:min(max(abs(x-p[0]),abs(y-p[1])) for x,y,t in WORKSHOPS) for p in targets}
    assert max(distances.values())<=18, {p:n for p,n in distances.items() if n>18}
    # At the old stops the parked spider could hide the press or furnace
    # under a carry command. Keep six tiles of clearance at every pickup.
    pickups=machines+[(x,69) for x in (-76,-78,-81,-83,-86,-88,-91,-93,-96,-98,-101,-103)]
    assert min(distances[p] for p in pickups)>=6
    assert plan.count('on oreShuttle ')==1 and orders() in plan
    assert plan.index('shuttleDock:')<plan.index('kw_dock.lua westWorks')<plan.index('kw_dock.lua east')
    print(len(targets),'western sites within reach. Maximum distance',max(distances.values()),'tiles per axis.')


WEST = ((-143,75,48),(-116,59,18),(-81,39,24),(-57,17,12))


def mill_stop(plan):
    """Bring the starter rows up on the way to the western dig."""
    assert """  game --file spider.lua go -3,68
  when arrived kit-spider
  at +55s
  millCrew: game --file spider.lua state
  read -23,50,28,94
  # Reload while the starter belt bench still has hundreds of spare belts.
  game --file spider.lua go 14,4
  when arrived kit-spider
  at +4s
  game --file kw_dock.lua foundry
  at +92s
  toolCargo: game --file spider.lua state
  game --file spider.lua go 13,32
  when arrived kit-spider
  at +24s
  toolCrew: game --file spider.lua state
  read -10,23,39,45
  game --file spider.lua go -69,4
  when arrived kit-spider
  at +64s
  shelfCrew: game --file spider.lua state
  read -78,-30,-34,43
  game --file spider.lua go -72,37
  when arrived kit-spider
  at +22s
  pressCrew: game --file spider.lua state
  read -92,6,-40,68
  game --file spider.lua go -72,65
  when arrived kit-spider
  at +16s
  beltCrew: game --file spider.lua state
  read -92,6,-40,77
  # Meet the drill output after the shop delivery. Head straight to the pit.
  game --file spider.lua go 14,4
  when arrived kit-spider
  at +4s
  game --file kw_dock.lua pit
  at +118s
  pitCargo: game --file spider.lua state
  game --file spider.lua go -143,75""" in plan
    for stem in ('kw_beltmill','kw_sortore'):
        if stem=='kw_beltmill':
            assert f'paste {stem}.fkp @0,0 ghosts strict' in plan
        else:
            assert 'decon 3,63,7,63' not in plan and 'paste kw_sortore.fkp' not in plan
        stamp=read_layout(stem+'.fkp')
        # Each personal port has 21.213 tiles of reach. Keep three
        # tiles in reserve for the difference between target and stop.
        assert all(max(abs(x+3),abs(y-68))<=18 for x,y in
                   (stamp.xy(e) for e in stamp.entities.values()))
    # The same visit covers the roboport gear feed. The following stop
    # covers both sides of the mixed copper line, including the return.
    ports=read_layout('kw_portworks.fkp')
    assert all(max(abs(x+3),abs(y-68))<=18 for x,y in
               (ports.xy(e) for e in ports.entities.values()))
    west=read_layout('forge2west.fkp')
    copper=read_layout('kw_cured.fkp')
    critical=[west.xy(e) for e in west.entities.values()]
    critical.extend(copper.xy(e) for k,e in copper.entities.items() if k.startswith('row/') and not k.startswith('row/spine/'))
    critical.extend([(-51,20),(-52,20),(-74,6),(-74,7),(-74,8)])
    assert len(critical)>100 and all(max(abs(x+69),abs(y-4))<=18 for x,y in critical)
    assert 'when done west and done copperInfill\n  northCopperRow:' in plan
    # Include both ends of the copper filter and the drill's entire local shop.
    board=read_layout('kw_pitboards.fkp')
    jobs=[(30,28),(31,28)]+[board.xy(e) for e in board.entities.values()]
    assert all(max(abs(x-13),abs(y-32))<=20 for x,y in jobs)
    print('Mobile stops cover the mill, port gears, drill circuits and both copper rows.')


def pressline():
    from fk.api import force, judge
    from kw_firstshift import signatures
    from kw_nets_test import compiled, interrupt
    force(research='none')
    d,t,l=compiled('pressline')
    stamps=[read_layout('kw_'+n+'.fkp') for n in ('beltmill','sortore')]
    from fk.api import read_reading
    original=read_reading('history90_layout.json').layout
    assert not signatures(stamps[1])-signatures(original)
    assert signatures(l)==sum(map(signatures,stamps),Counter())
    assert len(d.nets)==10
    # The 111m55s survey had four outstanding belts. Each gap in
    # isolation must be detected, as must a missing furnace output.
    interrupt(d,t,l,[(1,76),(4,63),(5,63),(7,63),(0,70)]+[(x,70) for x in range(2,13,2)])
    assert judge(d,l,t).of('press/lowerOre').got>=1.5
    print('Starter belts and mill agree with the ten-net FK design. All eleven cuts detected.')


def west_stops(plan):
    """Finish the lower ore line before stopping for western copper."""
    mill_stop(plan)
    lines=[]
    for i,(x,y,t) in enumerate(WEST):
        lines.extend([f'  game --file spider.lua go {x},{y}', '  when arrived kit-spider'])
        if i==3:
            lines.append('  copperCrew: game --file spider.lua state')
        if i==0:
            lines.extend(['  when done westDig','  westCrew: game --file spider.lua state'])
        lines.append(f'  at +{t}s')
        if i==0:
            lines.extend(['  game --file spider.lua state','  read -162,46,-73,92'])
        if i==2:
            lines.extend(['  rigCrew: game --file spider.lua state','  read -92,6,-40,68'])
    lines.extend(['  game --file spider.lua state','  read -162,46,-73,92',
                  '  game --file spider.lua go 165,-3 282,-53','  when arrived kit-spider',
                  '  eastSurvey: game --file spider.lua state','  when done east2'])
    assert '\n'.join(lines) in plan
    assert '  when done eastSurvey\n  plantEastIron: paste kw_district_eastiron.fkp' in plan
    assert 'at 93m05s\n  westDig: paste kw_pit_south.fkp @0,0 ghosts strict\n  when done westRoad\n  wire @-127,54' in plan
    assert '  at +4s\n  game --file kw_dock.lua reload\n  at +166s' in plan
    assert 'when done westDig and done copperCrew\n  westNorth: paste kw_pit_north.fkp' in plan
    assert 'carry transport-belt 200 in @14,4' in plan
    path=[(x,y) for x,y,t in WEST]
    pit=read_layout('kw_westmill_pit.fkp')
    assert len(pit.entities)==157
    def nearest(x,y):
        return min(max(abs(x-u),abs(y-v)) for u,v in path)
    gap=max(nearest(*pit.xy(e)) for e in pit.entities.values())
    assert gap<=18, gap
    # These are the missing feed belts and copper drill pads on the two
    # hour survey. Keep a three-tile tolerance for where the spider stops.
    x0,y0=path[3]
    shop=read_layout('kw_rigshop.fkp')
    assert len(shop.entities)==18
    assert all(max(abs(x+81),abs(y-39))<=18 for x,y in (shop.xy(e) for e in shop.entities.values()))
    copper=[(-72,2),(-71,2),(-69,2),(-68,2),(-49,21),(-43,23),
            (-48,25),(-48,35),(-52,22),(-51,28),(-51,33)]
    assert max(max(abs(x-x0),abs(y-y0)) for x,y in copper)<=18
    print(f'Copper stop covers the missing belts and drills. Both iron stops cover all 157 sites, including 20 drills. Furthest iron site {gap} tiles per axis.')
    return path


def stops(plan):
    assert orders() in plan
    return [(x,y) for x,y,t in ROUTE]


def quarry_stop(plan):
    from fk.api import force
    from kw_firstshift import signatures
    from kw_nets_test import compiled, interrupt
    force(research='none')
    d,t,l=compiled('stoneworks')
    stems=('nearstone','firebox_brick','pitstart','quarry_line','quarry_fire','stonepress')
    stamps=[]
    for stem in stems:
        path='kw_'+stem+'.fkp'
        assert 'paste '+path+' @0,0 ghosts' in plan
        stamps.append(read_layout(path))
    assert signatures(l)==sum(map(signatures,stamps),Counter())
    assert plan.count(QUARRY)==3
    assert plan.index('at 92m40s')<plan.index(QUARRY)<plan.index('millCrew:')
    assert plan.index('millCrew:')<plan.index('shelfCrew:')<plan.index('westCrew:')
    assert all(max(abs(x-68),abs(y+6))<=18 for x,y in (l.xy(e) for e in l.entities.values()))
    cuts=[(68,-18),(68,-5),(68,-4),(68,-1),(68,1),(68,3),(69,3),(70,3),
          (70,2),(67,4),(64,5),(65,0),(76,7)]
    interrupt(d,t,l,cuts)
    assert len(d.nets)==3
    print(len(l.entities),'quarry sites in reach. Stone, coal, and brick nets checked.')


def audit():
    plan=Path('kilnway-open.plan').read_text()
    west_stops(plan)
    pressline()
    quarry_stop(plan)
    goals=manifest()
    path=stops(plan)
    workshop_stops(plan)
    assert plan.count(BOARDS)==2 and plan.index(BOARDS)>plan.index('scoutHome:')
    board=read_layout('kw_redpower_bank.fkp')
    assert all(min(max(abs(x-i),abs(y+24)) for i in (12,48))<=18
               for x,y in (board.xy(e) for e in board.entities.values()))
    print('Both loaded passes cover all',len(board.entities),'eastern circuit sites.')
    def gap(x,y):
        return min(max(abs(x-i),abs(y-j)) for i,j in path)
    # The spider reported 21.213 tiles of construction reach on both personal
    # ports. Leave 3 tiles for where it actually parks. Spur poles at y33-38
    # serve the permanent relay at (148,40), off the mining power line.
    fixed = {(130,27),(131,33),(137,33),(142,35),(144,38)}
    exposed={p:n for p,n in goals.items() if n!='roboport' and p not in fixed}
    misses=[p for p in exposed if gap(*p)>18]
    assert not misses,misses
    assert all(goals[p]=='small-electric-pole' for p in fixed)
    assert Counter(goals.values())==dict(zip((*CARGO,'roboport'),(8,280,2,56,3)))
    print(len(path),'stops reach',len(exposed),'ore sites including every belt, drill and junction.')
    print('Furthest planned stop distance',max(gap(*p) for p in exposed),'tiles per axis.')
    assert 'oreline: paste kilnway_intake.fkp' in plan
    assert 'when done plantWorks\n  bins: paste ' in plan


def inspect(name):
    east=manifest()
    pit=read_layout('kw_westmill_pit.fkp')
    west={pit.xy(e):e.name for e in pit.entities.values()}
    print(name,'| drills, belts, splitters, poles | builders in crew, idle')
    with record(name,'.jsonl').open('rb') as stream:
        for line in stream:
            try:
                r=json.loads(line)
            except ValueError:
                continue
            w=r.get('words','')
            if w.endswith('spider.lua state'):
                state=json.loads(r['changed']['lines'][0])['unit']
                xy=tuple(round(q,1) for q in state['position'].values())
                hold=[state['cargo'].get(k,0) for k in CARGO]
                fleet=state['robots']
                print(f"{r['started']/3600:6.2f}",xy,hold,fleet['all'],fleet['available'])
            elif 'kw_dock.lua' in w:
                for raw in r['changed'].get('lines',[]):
                    print('Dock order',raw)
            elif 'spider_trunk' in w:
                for f in r['changed']['findings']:
                    if not f['warning']: print('Dock:',f['msg'])
            elif r['row']=='view' and 'seen' in r['result']:
                in_pit=w.startswith('read -162,46,-73,92')
                jobs=west if in_pit else east
                live=Counter()
                total=0
                for k,v in r['result']['seen'].items():
                    x,y,n=k.split('/')[-1].split(',')
                    if jobs.get((int(x),int(y)))!=n.split('#')[0]:continue
                    total+=1
                    if v['state']=='standing':live[n.split('#')[0]]+=1
                if total>=40:
                    print(f"{r['tick']/3600:6.2f}",'west' if in_pit else 'east',live.total(),'standing of',total,
                          'visible jobs',dict(live))


if __name__=='__main__':
    for name in sys.argv[1:]:inspect(name)
    audit()
