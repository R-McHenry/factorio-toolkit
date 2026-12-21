"""Check the two-step reactor extension against the starter and surface plan.

Run in ember with PYTHONPATH=C:/fk. Use --build after editing the FK sources.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from math import dist
from pathlib import Path
import argparse
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout, write_layout
from fk.circuits.copper import wires_of
from fk.facts.catalog import HEAT_W, STEAM_PER_S
from fk.layout.text import dumps
from kw_masonry import terrain

MAIN = 'kw_turbinepair'
SOUTH = MAIN + '_south'
REACTOR = (-12, -11)
PUMP = (-27, -37)
SOLO = (-10, -4)
EXCHANGERS = {(-10,-8), (-14,-8), (-19,-13), (-22,-13)}
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


def compile_site(cat, name, build):
    design = elaborate(name + '.fk')
    layout = standing_layout(design)
    table = asks(design)
    result = judge(design, layout, table)
    findings = [*design.findings, *table.findings, *result.findings]
    assert result.verdict.complete and not findings, findings
    path = name + '.fkp'
    if build:
        write_layout(layout, path, catalog=cat)
    wired = replace(layout, wires=tuple(wires_of(layout, cat)))
    assert dumps(wired, cat) == Path(path).read_text(), 'Regenerate with --build'
    return read_layout(path)


def connected(start, graph):
    found, work = {start}, [start]
    while work:
        for q in graph[work.pop()] - found:
            found.add(q)
            work.append(q)
    return found


def fluid_graph(cat, parts):
    # Follow real fluid-box mouths, including underground direction and reach.
    mouths = {}
    for p, (n, d) in parts.items():
        if n not in {'pipe', 'pipe-to-ground', 'storage-tank', 'offshore-pump',
                     'steam-turbine', 'heat-exchanger', 'steam-engine', 'boiler'}:
            continue
        for box in cat.fluid_boxes(n, p, d):
            for c in box.conns:
                mouths[c.tile, c.type, c.dir] = ((p, box.box), c.reach or 1)
    graph = defaultdict(set)
    for ((x, y), kind, d), (node, reach) in mouths.items():
        dx, dy = STEP[d]
        for i in range(1, reach+1):
            other = mouths.get(((x+dx*i, y+dy*i), kind, (d+8)%16))
            if other:
                graph[node].add(other[0])
                break
    return graph


def rating(cat, parts, joined):
    graph = fluid_graph(cat, parts)
    wet = connected((PUMP, 1), graph)
    assert all((q, 1) in wet for q in EXCHANGERS), 'incomplete water feed'
    assert not any((q, 2) in wet for q in EXCHANGERS)
    # The shared water trunk must still serve the coal-fired backup.
    boilers = [q for q, (n, d) in parts.items() if n == 'boiler' and q[1] in (82,86) and 17 <= q[0] <= 44]
    assert len(boilers) == 20 and all((q, 1) in wet for q in boilers)
    for p in [(-25,-15), (-17,-15), (-20,-20)]:
        assert (p, 1) not in wet, ('oil line joined water', p)

    turbines = {p for p, (n, d) in parts.items() if n == 'steam-turbine' and -45 <= p[0] <= -9}
    assert len(turbines) == (8 if joined else 9)
    steam = connected(((-22,-13), 2), graph)
    isolated = set() if joined else {SOLO}
    assert {p for p in turbines if (p, 1) in steam} == turbines - isolated
    assert {p for p in EXCHANGERS if (p, 2) in steam} == EXCHANGERS - (set() if joined else {(-10,-8)})
    assert not steam & wet
    if not joined:
        assert (SOLO, 1) in connected(((-10,-8), 2), graph)
    for node in steam | wet:
        assert all(node in graph[peer] for peer in graph[node]), ('unpaired mouth', node)
    turbine = cat.entity('steam-turbine')['energy']['output_w']
    exchanger = HEAT_W['heat-exchanger']
    grouped = min(8*turbine, (4-len(isolated))*exchanger)
    mw = min(HEAT_W['nuclear-reactor'], grouped + len(isolated)*min(exchanger, turbine))/1e6
    assert mw == (40 if joined else 35.82), mw
    print('Common header' if joined else 'Before retiring the isolated turbine', mw, 'MW nameplate')
    if joined:
        print('Steam supply and demand ceiling per second',
              round(4*STEAM_PER_S['heat-exchanger'], 2), 8*STEAM_PER_S['steam-turbine'])


def check(plan, build=False):
    force(research='none')
    cat = Catalog.load()
    main = compile_site(cat, MAIN, build)
    south = compile_site(cat, SOUTH, build)
    occupied, parts = {}, {}
    _, blocked, _, chunks = terrain()
    lines = [s for s in plan.read_text().splitlines() if ' on platform-' not in s]
    placements = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)', '\n'.join(lines))

    def collect(l, dx=0, dy=0, fresh=False):
        for e in l.entities.values():
            x, y = l.xy(e)
            q = x+dx, y+dy
            if not (-55 <= q[0] <= 53 and -50 <= q[1] <= 105):
                continue
            d = l.dir(e) or 0
            for p in cat.cells(e.name, q, d):
                if fresh:
                    assert p not in occupied, ('collision', p, occupied.get(p))
                    assert p not in blocked and (p[0]//32, p[1]//32) in chunks, ('terrain', p)
                occupied[p] = q
            parts[q] = (e.name, d)

    collect(read_reading('history90_layout.json').layout)
    for name, dx, dy in placements:
        if name in {MAIN, SOUTH, 'kw_turbines'}:
            continue
        if name == 'kw_coiltap':
            # The gear bench pasted at 100m replaces the lower of the two
            # historical turbines. Its upper neighbour remains until the tie.
            old = (-10, 1)
            assert parts.pop(old) == ('steam-turbine', 0)
            for p in cat.cells('steam-turbine', old, 0):
                if occupied.get(p) == old:
                    del occupied[p]
        collect(read_layout(name+'.fkp'), int(dx), int(dy))
    assert parts[SOLO] == ('steam-turbine', 0)
    assert parts[REACTOR][0] == 'nuclear-reactor' and parts[PUMP][0] == 'offshore-pump'
    collect(main, fresh=True)
    print('Checked history90, terrain and', len(placements), 'surface pastes.')

    # Heat travels from the reactor corner and along one straight row.
    # These south-facing exchangers have a north heat contact at their centre.
    assert occupied[-14,-13] == REACTOR and occupied[-14,-9] == REACTOR and occupied[-10,-9] == REACTOR
    for x in range(-22, -13):
        assert parts[x, -14][0] == 'heat-pipe'
    for x,y in EXCHANGERS:
        assert parts[x,y] == ('heat-exchanger', 8)
        assert parts[occupied[x,y-1]][0] in {'heat-pipe', 'nuclear-reactor'}

    # Existing links from the starter grid, followed by the new pole tie.
    poles = {(-15,-12), (-12,-4)}
    links = [((-15,-12),(-19,-7)), ((-19,-7),(-24,-7)), ((-24,-7),(-30,-7))]
    links += [(main.xy(main.entities[w.a]), main.xy(main.entities[w.b]))
              for w in main.wires if w.colour == 'copper']
    for _ in links:
        for a, b in links:
            assert dist(a,b) <= 7.5
            assert all(parts[q][0].endswith('electric-pole') for q in [a,b])
            if a in poles or b in poles:
                poles.update((a,b))
    for e in main.entities.values():
        if e.name == 'small-electric-pole':
            assert main.xy(e) in poles
    for p, (n, d) in parts.items():
        if n == 'steam-turbine':
            assert any(max(abs(x-i), abs(y-j)) <= (3 if parts[i,j][0] == 'medium-electric-pole' else 2)
                       for x,y in cat.cells(n,p,d) for i,j in poles), ('power', p)
    rating(cat, parts, False)
    for p in cat.cells('steam-turbine', SOLO, 0):
        del occupied[p]
    del parts[SOLO]
    collect(south, fresh=True)
    rating(cat, parts, True)
    print('Main stamp', dict(Counter(e.name for e in main.entities.values())))
    print('South connection', dict(Counter(e.name for e in south.entities.values())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--plan', type=Path, default=Path('kilnway-open.plan'))
    args = parser.parse_args()
    check(args.plan, args.build)
