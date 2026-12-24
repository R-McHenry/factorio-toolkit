"""Check the paired western belt presses against the mine, stores and steel row.

Run from ember with PYTHONPATH=C:/fk. Use --build after editing the FK or literal.
"""
import argparse
from collections import Counter
from dataclasses import replace
import json
from math import dist
from pathlib import Path
import re

from fk.api import (
    Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout,
    write_layout,
)
from fk.circuits.copper import wires_of
from fk.layout.text import dumps
from kw_masonry import terrain

NAME = 'kw_westbelts'
ANCHOR = (-71, 61)
ENTRY = (-66, 61)
RELAY = (-81, 47)
DIRECTIONS = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def starter_arms(d,table,finished):
    """Issue ordinary arms now. Both plans must upgrade every job in the design."""
    arms={finished.xy(e):e for e in finished.entities.values() if e.name=='fast-inserter'}
    assert len(arms)==11
    opening=finished.with_entities(add=[replace(e,name='inserter') for e in arms.values()])
    for path in ('kilnway.plan','kilnway-open.plan'):
        text=Path(path).read_text()
        orders=[tuple(map(int,p)) for p in re.findall(
            r'^  upgrade @(-?\d+),(-?\d+) inserter fast-inserter$',text,re.M)]
        assert Counter(p for p in orders if p in arms)==Counter(arms.keys()),path
    old=judge(d,opening,table)
    assert old.verdict.unresolved==5 and old.verdict.unrouted==old.verdict.leaking==0
    for net in ('site/iron','site/north','site/west','site/rowNorth/gearsOut','site/rowSouth/gearsOut'):
        assert old.of(net).got < old.of(net).asked
    capacity=judge(d,finished,table).of('site/iron').got
    assert capacity>=6,capacity
    print('West belt presses start with eleven ordinary arms. All eleven have upgrades. Iron capacity',capacity)
    return opening


def compile_site(cat, build, stem=NAME):
    force(research='none')
    d = elaborate(stem + '.fk')
    layout = standing_layout(d)
    table = asks(d)
    verdict = judge(d, layout, table)
    errors = [f for f in (*d.findings, *table.findings, *verdict.findings) if not f.warning]
    assert verdict.verdict.complete and not errors, errors
    if stem==NAME:
        layout=starter_arms(d,table,layout)
    target = Path(stem + '.fkp')
    if build:
        write_layout(layout, str(target), catalog=cat)
    wired = replace(layout, wires=tuple(wires_of(layout, cat)))
    assert target.read_text() == dumps(wired, cat), f'Regenerate {stem}.fkp with --build'
    return read_layout(str(target))


def check(plan, build=False):
    cat = Catalog.load()
    site = compile_site(cat, build)
    occupied = {}
    placements = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)', plan.read_text())
    for name, dx, dy in [('base', 0, 0)] + placements:
        if name == NAME:
            assert (int(dx), int(dy)) == (0, 0)
            continue
        layout = read_reading('history90_layout.json').layout if name == 'base' else read_layout(name + '.fkp')
        for e in layout.entities.values():
            x, y = layout.xy(e)
            if not (-88 <= x + int(dx) <= -58 and 40 <= y + int(dy) <= 80):
                continue
            for tx, ty in layout.cells(cat, e):
                occupied[tx + int(dx), ty + int(dy)] = (e.name, layout.dir(e) or 0, name)

    _, blocked, _, chunks = terrain()
    assert occupied[ANCHOR][0] == 'small-electric-pole'
    assert occupied[RELAY][0] == 'roboport'
    cells = {}
    at = {site.xy(e): e for e in site.entities.values()}
    for q, e in at.items():
        for p in site.cells(cat, e):
            assert p not in occupied and p not in cells, (p, occupied.get(p), cells.get(p))
            assert p not in blocked and (p[0] // 32, p[1] // 32) in chunks, ('terrain', p)
            assert max(abs(a-b) for a, b in zip(p, RELAY)) < 55, ('robot reach', p)
            cells[p] = q

    # Include the cross-stamp wire from the plate collection bins.
    wires = [(ANCHOR, ENTRY)] + [
        (site.xy(site.entities[w.a]), site.xy(site.entities[w.b]))
        for w in site.wires if w.colour == 'copper'
    ]
    live = {ANCHOR}
    for _ in wires:
        for a, b in wires:
            assert dist(a, b) <= 7.5
            if a in live or b in live:
                live.update((a, b))
    assert {q for q, e in at.items() if e.name == 'small-electric-pole'} <= live
    for q, e in at.items():
        if e.name == 'transport-belt':
            continue
        assert any(max(abs(x-i), abs(y-j)) <= 2 for i, j in live
                   for x, y in site.cells(cat, e)), ('power', q)
        if 'inserter' in e.name:
            assert max(abs(a-b) for a, b in zip(q, RELAY)) < 25, ('logistic reach', q)

    # Prove the three pickups are downstream of both plate and steel taps.
    for x in range(-76, -64):
        assert occupied[x, 60][:2] == ('transport-belt', 4), (x, 60)
    for x in (-75, -74, -72, -69):
        assert 'inserter' in occupied[x, 61][0] and occupied[x, 61][1] == 0
    assert occupied[-72, 62][0] == 'storage-chest'
    assert occupied[-73, 71][0] == 'storage-chest'

    # All inserter directions point toward the pickup in FK.
    def transfer(p, source, target):
        arm = at[p]
        assert 'inserter' in arm.name
        x, y = p
        i, j = DIRECTIONS[site.dir(arm) or 0]
        a, b = (x+i, y+j), (x-i, y-j)
        assert (cells.get(a, a), cells.get(b, b)) == (source, target), p

    def condition(p, item, op, count):
        attrs = dict(at[p].attrs)
        cond = attrs['logistic_condition']
        if isinstance(cond, str):
            cond = json.loads(cond)
        assert attrs['connect_to_logistic_network']
        assert (cond['first_signal']['name'], cond['comparator'], cond['constant']) == (item, op, count)

    for x in (-68, -67, -65):
        transfer((x, 61), (x, 60), (x, 62))
    condition((-65, 61), 'iron-plate', '>', 60)
    feed = ([(-68, 62), (-67, 62), (-66, 62)]
            + [(-65, y) for y in range(62, 68)]
            + [(x, 68) for x in range(-65, -72, -1)])
    for (x, y), goal in zip(feed, feed[1:] + [(-72, 68)]):
        e = at[x, y]
        assert e.name == 'transport-belt'
        i, j = DIRECTIONS[site.dir(e) or 0]
        assert (x+i, y+j) == goal, ((x, y), goal)
    assert (-72, 68) not in occupied
    for x, y, intake, out, store in [
        (-71, 65, 67, (-72, 63), (-72, 62)),
        (-70, 71, 69, (-72, 71), (-73, 71)),
    ]:
        gear, press = (x+4, y), (x, y)
        assert dict(at[gear].attrs)['recipe'] == 'iron-gear-wheel'
        assert dict(at[press].attrs)['recipe'] == 'transport-belt'
        transfer((x+4, intake), (x+4, 68), gear)
        transfer((x, intake), (x, 68), press)
        transfer((x+2, y), gear, press)
        transfer(out, press, store)
        condition(out, 'transport-belt', '<', 600)

    print('Checked', len(placements), 'pastes and history90, terrain, power, logistics and all handoffs.')
    print(dict(Counter(e.name for e in site.entities.values())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--plan', type=Path, default=Path('kilnway-open.plan'))
    args = parser.parse_args()
    check(args.plan, args.build)
