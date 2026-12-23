"""Offline integration and transport checks for the western machine workshop.

Run in ember with PYTHONPATH=C:/fk. Use --build when the FK or literal changes.
"""
from collections import Counter
from dataclasses import replace
from math import dist
from pathlib import Path
import argparse
import json
import re

from fk.api import Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout, write_layout
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from kw_masonry import terrain

NAME = 'kw_machinefeed'
PORT = (-81, 47)
BIN = (-72, 58)
TIES = [((-63, 8), (-61, 8)), ((-78, 49), (-76, 48))]
FEEDERS = {(-60, 7): 'base', (-44, 45): 'kw_scholar_steel',
           (-76, 60): 'kw_stores_west', (-75, 60): 'kw_stores_west'}
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


def compile_shop(cat, build):
    force(research='none')
    d = elaborate(NAME + '.fk')
    layout = standing_layout(d)
    table = asks(d)
    result = judge(d, layout, table)
    errors = [f for f in (*d.findings, *table.findings, *result.findings) if not f.warning]
    assert result.verdict.complete and not errors, errors
    path = NAME + '.fkp'
    if build:
        write_layout(layout, path, catalog=cat)
    wired = replace(layout, wires=tuple(wires_of(layout, cat)))
    assert dumps(wired, cat) == Path(path).read_text(), 'Regenerate with --build'
    return read_layout(path)


def check(plan, build=False):
    cat = Catalog.load()
    site = compile_shop(cat, build)
    lines = [s for s in plan.read_text().splitlines() if ' on platform-' not in s]
    placements = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)', '\n'.join(lines))
    old = {}
    for name, dx, dy in [('base', 0, 0)] + placements:
        if name == 'kw_linepress_out':
            # These two arms are removed until the bin and the belt are safe.
            # Check their exact placement, conditions and the rebuild order.
            text='\n'.join(lines)
            assert text.index('machineFeed: paste')<text.index('lineBasicOff: decon -73,48,-73,48')
            assert text.index('machineFeed: paste')<text.index('lineFastOff: decon -71,48,-71,48')
            gate=text.index('when built lineBasicOff and built lineFastOff and built westBins')
            assert gate>max(text.index('lineBasicOff: decon'),text.index('lineFastOff: decon'))
            assert gate<text.index('lineStore: paste kw_linepress_out.fkp @0,0')
            restore=read_layout(name+'.fkp')
            from kw_firstshift import signatures
            assert int(dx)==int(dy)==0 and len(restore.entities)==2
            assert {restore.xy(e) for e in restore.entities.values()}=={(-73,48),(-71,48)}
            assert not signatures(restore)-signatures(site)
            continue
        if name == NAME:
            assert (int(dx), int(dy)) == (0, 0)
            continue
        layout = read_reading('history90_layout.json').layout if name == 'base' else read_layout(name + '.fkp')
        for e in layout.entities.values():
            x, y = layout.xy(e)
            if not (-90 <= x+int(dx) <= -37 and 0 <= y+int(dy) <= 68):
                continue
            for a, b in layout.cells(cat, e):
                old[a+int(dx), b+int(dy)] = (name, e.name, layout.dir(e) or 0, dict(e.attrs))

    assert old[PORT][1] == 'roboport'
    assert old[BIN][1] == 'storage-chest' and int(old[BIN][3].get('bar', 12)) >= 8, old[BIN]
    for p, source in FEEDERS.items():
        assert old[p][:3] == (source, 'transport-belt', 4), (p, old[p])

    def near(a, b, r):
        return max(abs(x-y) for x, y in zip(a, b)) <= r

    _, blocked, _, chunks = terrain()
    cells, parts = {}, {}
    for e in site.entities.values():
        q = site.xy(e)
        parts[q] = (e.name, site.dir(e) or 0, dict(e.attrs))
        for p in site.cells(cat, e):
            assert p not in cells and p not in old, (p, old.get(p))
            assert p not in blocked and (p[0] // 32, p[1] // 32) in chunks, ('terrain', p)
            assert near(p, PORT, 54), ('construction range', p)
            cells[p] = q

    # The two power groups tie to the starter copper line and west relay.
    live = {q for q, item in old.items() if item[1] == 'small-electric-pole'}
    assert all(a in live for a, b in TIES)
    wires = TIES + [(site.xy(site.entities[w.a]), site.xy(site.entities[w.b]))
                    for w in site.wires if w.colour == 'copper']
    for _ in wires:
        for a, b in wires:
            assert dist(a, b) <= 7.5
            if a in live or b in live:
                live.update((a, b))
    for q, (name, direction, attrs) in parts.items():
        if 'belt' in name:
            continue
        if name == 'small-electric-pole':
            assert q in live, ('unwired', q)
        else:
            assert any(near(s, p, 2) for s in live for p in cat.cells(name, q, direction)), ('power', q)
        if 'logistic_condition' in attrs:
            assert near(q, PORT, 24) and attrs['connect_to_logistic_network']
    assert near(BIN, PORT, 24)

    # Walk each ingredient from its external pickup to every consuming arm.
    visited = set()
    def point(p, d, scale=1):
        i, j = STEP[d]
        return p[0]+i*scale, p[1]+j*scale

    def arm(p, source, target):
        n, d, attrs = parts[p]
        assert 'inserter' in n
        reach = 2 if n == 'long-handed-inserter' else 1
        a, b = point(p, d, reach), point(p, d, -reach)
        assert (cells.get(a, a), cells.get(b, b)) == (source, target), (p, a, b)
        visited.add(p)

    def belt(start, end):
        p = start
        seen = set()
        while True:
            assert p not in seen, ('belt loop', p)
            seen.add(p)
            visited.add(p)
            n, d, attrs = parts[p]
            assert 'belt' in n
            if p == end:
                return seen
            if attrs.get('ug') == 'in':
                peer = next((point(p, d, i) for i in range(2, 6)
                             if point(p, d, i) in parts and parts[point(p, d, i)][:2] == (n, d)), None)
                assert peer and parts[peer][2].get('ug') == 'out', p
                p = peer
            else:
                p = point(p, d)

    cable, boards, gears = (-70,35), (-70,39), (-75,40)
    basic, upgrade = (-74,46), (-70,46)
    recipes = {cable:'copper-cable', boards:'electronic-circuit', gears:'iron-gear-wheel',
               basic:'assembling-machine-1', upgrade:'assembling-machine-2'}
    for p, recipe in recipes.items():
        assert parts[p][2]['recipe'] == recipe
    arm((-60,8), (-60,7), (-60,9))
    belt((-60,9), (-60,15))
    arm((-62,15), (-60,15), (-64,15))
    belt((-64,15), (-70,32))
    arm((-70,33), (-70,32), cable)
    arm((-70,37), cable, boards)
    arm((-44,44), (-44,45), (-44,43))
    belt((-44,43), (-51,43))
    arm((-53,43), (-51,43), (-55,43))
    belt((-55,43), (-60,43))
    arm((-62,43), (-60,43), (-64,43))
    belt((-64,43), (-69,49))
    arm((-69,48), (-69,49), upgrade)
    for x in (-76,-75):
        arm((x,59), (x,60), (x,58))
    iron = belt((-76,58), (-73,39))
    assert {(-75,58), (-75,49), (-78,40)} <= iron
    arm((-75,48), (-75,49), basic)
    arm((-77,40), (-78,40), gears)
    arm((-72,39), (-73,39), boards)
    arm((-75,42), gears, (-75,43))
    belt((-75,43), (-69,43))
    arm((-69,41), boards, (-69,42))
    assert (-71,42) in belt((-69,42), (-73,42))
    for press, gear_x, board_x in [(basic,-75,-73), (upgrade,-69,-71)]:
        arm((gear_x,44), (gear_x,43), press)
        arm((board_x,44), (board_x,42), press)
    arm((-72,46), basic, upgrade)
    for press, x, cap in [(basic,-73,20), (upgrade,-71,24)]:
        arm((x,48), press, (x,49))
        rule = json.loads(parts[x,48][2]['logistic_condition'])
        assert (rule['first_signal']['name'], rule['comparator'], rule['constant']) == (recipes[press], '<', cap)
        assert (-72,49) in belt((x,49), (-72,51))
    arm((-72,53), (-72,51), (-72,55))
    belt((-72,55), (-72,56))
    arm((-72,57), (-72,56), BIN)
    assert {p for p, (n, d, a) in parts.items() if 'belt' in n or 'inserter' in n} == visited
    print('Checked', len(cells), 'tiles against history90 and', len(placements), 'surface pastes.')
    print('All feeder paths, power, terrain, logistics, handoffs and exports verified.')
    print(dict(Counter(e.name for e in site.entities.values())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--plan', type=Path, default=Path('kilnway-open.plan'))
    args = parser.parse_args()
    check(args.plan, args.build)
