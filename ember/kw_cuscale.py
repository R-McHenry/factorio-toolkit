"""Check the northern copper chain from every drill through the furnace bank to the bus.

Run from ember with PYTHONPATH pointing at fk's parent. Optional replay names
report the last survey covering the entire chain, including independent holes
left by a deconstruction order or a raid.
"""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from fk.api import Catalog, read_layout


STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}
ORE = ('cascademine','kw_north','kilnway_intake')
BANK = 'kilnway_copper'
RELAYS = ('reachn1','reachn2','reachn3')


def routes():
    cat = Catalog.load()
    entities, drills, ports, bank = {}, {}, [], set()
    for stem in (*ORE, BANK, 'sb_head', *RELAYS):
        layout = read_layout(stem + '.fkp')
        for e in layout.entities.values():
            q = layout.xy(e)
            d = layout.dir(e) or 0
            if e.name == 'electric-mining-drill':
                dx, dy = STEP[d]
                drills[q] = q[0]+2*dx, q[1]+2*dy
            elif e.name == 'roboport':
                ports.append(q)
            elif e.name == 'steel-furnace' and stem == BANK:
                bank.add(q)
            if e.name in {'transport-belt','underground-belt','splitter'}:
                for p in layout.cells(cat,e):
                    assert p not in entities, p
                    entities[p] = e.name, d, dict(e.attrs).get('ug')
    spec = cat.entity('roboport')
    for (x,y),(i,j) in zip([(-14,-23),*ports],ports):
        assert max(abs(x-i),abs(y-j)) <= 2*spec['logistic_radius']
    assert len(ports) == 3 and len(drills) == 15 and len(bank) == 12
    assert all(max(abs(x-ports[-1][0]),abs(y-ports[-1][1])) <= spec['construction_radius']
               for x,y in drills)

    def walk(start, goal):
        q = start
        seen = set()
        while q != goal:
            assert q not in seen, ('loop', q)
            seen.add(q)
            name, d, ug = entities[q]
            dx, dy = STEP[d]
            if ug == 'in':
                for k in range(2,6):
                    end = q[0]+dx*k, q[1]+dy*k
                    if entities.get(end) == (name,d,'out'):
                        q = end
                        break
                else:
                    raise AssertionError(('no underground exit', q))
            else:
                q = q[0]+dx, q[1]+dy
        assert goal in entities
        return seen | {goal}

    ore = set().union(*(walk(q,(105,31)) for q in drills.values()))
    # Separate ore branches leave the splitter, then pick up coal on the free lane.
    for x in (100,110):
        ore.update(walk((105 if x == 100 else 106,32),(x,45)))
    plates = walk((105,34),(110,63))
    return {q: entities[q][0] for q in ore | plates}, drills, ports, bank


def check(plan, path):
    lines = [line.strip() for line in plan.splitlines()]
    for idx,line in enumerate(lines):
        m = re.fullmatch(r'\s*decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)\s*',line)
        if m:
            x,y,i,j = map(int,m.groups())
            hits = [q for q in path if x <= q[0] <= i and y <= q[1] <= j]
            if hits == [(105,49)] and (x,y)==(i,j)==(105,49):
                # The one intentional upgrade feeds the two board banks.
                # Check its actual downstream port, exact scope and order.
                commands=lines[idx+1:lines.index(']',idx)]
                assert commands==['decon 143,59,143,59','at +60s',
                                  'bankTaps: paste kw_banktaps.fkp @0,0 ghosts strict']
                assert 'built bankFeeds' in lines[idx-1]
                taps=read_layout('kw_banktaps.fkp')
                assert any(taps.xy(e)==(105,49) and taps.dir(e)==8 and
                           e.name=='splitter' for e in taps.entities.values())
                assert path[105,50]=='transport-belt'
                continue
            assert not hits, (line.strip(),'cuts copper at',hits)


def report(name, path, drills, ports, bank):
    last = None
    with Path('../.game/ember/plays',name+'.jsonl').open(encoding='utf8') as src:
        for line in src:
            if '"view"' not in line or 'read ' not in line:
                continue
            r = json.loads(line)
            if r['row'] != 'view' or not r['words'].startswith('read '):
                continue
            x,y,i,j = map(int,r['words'].split()[1].split(','))
            if x <= 17 and y <= -220 and i >= 111 and j >= 63:
                last = r
    if not last:
        print(name,'no complete northern site survey')
        return
    v = {}
    for key, b in last['result']['seen'].items():
        x,y,n = key.split('/')[-1].split('#')[0].split(',')
        v[(int(x),int(y)),n] = b

    def states(points, kind):
        return Counter(v.get((q,kind),{}).get('doing') or 'missing' for q in points)

    missing = {q:v.get((q,n),{}).get('state','absent') for q,n in path.items()}
    if ((105,49),'splitter') in v:
        missing[105,49]=v[(105,49),'splitter']['state']
    print(name, round(last['tick']/3600,2),'minutes')
    print('Ports',states(ports,'roboport'),'Drills',states(drills,'electric-mining-drill'))
    print('Furnaces',states(bank,'steel-furnace'))
    print('Ore and plate routes',Counter(missing.values()),'holes',
          sorted(q for q,state in missing.items() if state == 'absent')[:12])
    for q in ((30,-180),(30,-46),(105,22),(105,48),(110,63)):
        print(q,v.get((q,path[q]),{}).get('holds',missing[q]))


def iron_branch():
    cat = Catalog.load()

    def cells(stem):
        l = read_layout(stem+'.fkp')
        return {q:(e.name,l.dir(e) or 0) for e in l.entities.values() for q in l.cells(cat,e)}

    north = cells('broadnorth')
    gears = cells('kw_gearfeed')
    branch = cells('kw_cuscale_split')
    bin_feed = cells('kw_cuscale_bin')
    assert not (set(bin_feed) & set(cells('kw_mines')))
    assert set(branch) & set(north) == {(-7,-6)}
    assert set(branch) & set(gears) == {(-6,-7),(-5,-7),(-5,-8)}
    assert branch[-7,-6] == branch[-6,-6] == ('splitter',0)
    assert north[-7,-5] == north[-7,-7] == ('transport-belt',0)
    assert branch[-6,-7] == ('transport-belt',4)
    for y in (-8,-7):
        assert gears[-6,y] == ('inserter',12)
        assert branch[-5,y] == ('splitter',4)
        assert gears[-4,y] == ('transport-belt',4)
    assert bin_feed[10,-31] == ('inserter',0)
    assert north[10,-30] == ('transport-belt',4)
    assert bin_feed[11,-31] == ('small-electric-pole',0)
    pole = cat.entity('small-electric-pole')
    assert 6**2 + 2**2 <= pole['max_wire_distance']**2
    assert pole['supply_area_distance'] >= 1.5
    print('Iron branch and optional bin align with both gear lanes and the northern feeder')


if __name__ == '__main__':
    iron_branch()
    path, drills, ports, bank = routes()
    print(len(drills),'drills to',len(bank),'furnaces via',len(path),'belt cells')
    for name in sys.argv[1:]:
        report(name,path,drills,ports,bank)
    check(Path('kilnway.plan').read_text(encoding='utf8'),path)
    print('Copper line protected outside the verified splitter upgrade')
