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


def circuit(dock=False):
    lines=[]
    for i,(x,y,seconds) in enumerate(ROUTE):
        via='' if i else '165,-3 '
        lines.extend([f'  game --file spider.lua go {via}{x},{y}',
                      '  when arrived kit-spider', f'  at +{seconds}s'])
    lines+=['  game --file spider.lua state','  read 84,-70,304,42',
            '  game --file spider.lua go -32,4 14,4','  when arrived kit-spider',
            '  '+('shuttleDock: ' if dock else '')+'game --file spider.lua state']
    return '\n'.join(lines)


def orders():
    """Second pass after scouting, then load again while the pit lacks fixed ports."""
    return circuit(True)+"""
]
# A loaded spider can close the gaps before the fixed eastern chain reaches the mine.
on oreShuttle repeat 15m when done shuttleDock and arrived kit-spider and stands roboport < 13 and ghosts transport-belt >= 80 and have transport-belt >= 120 do [
  game --file kw_dock.lua shuttle
  at +180s
  game --file spider.lua state
"""+circuit()


WEST = ((-143,75,82),(-116,59,40),(-57,17,48))


def west_stops(plan):
    """Finish the lower ore line before stopping for western copper."""
    lines=[]
    for i,(x,y,t) in enumerate(WEST):
        lines.extend([f'  game --file spider.lua go {x},{y}', '  when arrived kit-spider'])
        if i==2:
            lines.append('  copperCrew: game --file spider.lua state')
        if i==0:
            lines.extend(['  when done westDig','  westCrew: game --file spider.lua state'])
        lines.append(f'  at +{t}s')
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
    x0,y0=path[2]
    copper=[(-72,2),(-71,2),(-69,2),(-68,2),(-49,21),(-43,23),
            (-48,25),(-48,35),(-52,22),(-51,28),(-51,33)]
    assert max(max(abs(x-x0),abs(y-y0)) for x,y in copper)<=18
    print(f'Copper stop covers the missing belts and drills. Both iron stops cover all 157 sites, including 20 drills. Furthest iron site {gap} tiles per axis.')
    return path


def stops(plan):
    assert orders() in plan
    return [(x,y) for x,y,t in ROUTE]


def audit():
    plan=Path('kilnway-open.plan').read_text()
    west_stops(plan)
    goals=manifest()
    path=stops(plan)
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
