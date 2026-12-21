"""Shrink the far ore route and split its 32 drills into 8 plus 24.

Run from ember with the FK checkout on PYTHONPATH. The first paste includes
all mine poles so both rows use the same power trunk. Both junctions are
permanent kw_orepair splitters from the start. No live belt swaps.
"""
import argparse
import re
from pathlib import Path
from collections import Counter
from dataclasses import replace
from fk.api import Catalog, read_layout, write_layout

STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def source(name):
    return read_layout(name + '.fkp')


def tunnel(layout, runs):
    by_pos = {layout.xy(e): e for e in layout.entities.values()}
    remove, add = set(), []
    for x, y, direction, pairs in runs:
        dx, dy = STEP[direction]
        for i in range(6 * pairs):
            pos = x + dx*i, y + dy*i
            e = by_pos[pos]
            assert e.name == 'transport-belt' and layout.dir(e) == direction
            assert e.key not in remove
            remove.add(e.key)
            if i % 6 in (0, 5):
                attrs = {'ug': 'in' if i % 6 == 0 else 'out'}
                add.append(layout.entity(e.key, 'underground-belt', *pos, direction, attrs))
    return layout.with_entities(add=add, remove=remove)


def modules():
    trunk = tunnel(source('kw_east'), [(245, -52, 8, 8), (244, -4, 12, 2)])
    pit = tunnel(source('kw_firstpit'), [(259, -53, 12, 2), (275, -53, 12, 2)])
    lead = {}
    rest = {}
    for key, e in pit.entities.items():
        x, y = pit.xy(e)
        early = (e.name == 'small-electric-pole' or
                 (e.name == 'electric-mining-drill' and y >= -55 and x <= 287) or
                 (e.name.endswith('belt') and y == -53 and x <= 287))
        (lead if early else rest)[key] = e
    return {
        'trunk': replace(trunk, name='kw_eastcap_trunk'),
        'lead': replace(pit, name='kw_eastcap_lead', entities=lead),
        'rest': replace(pit, name='kw_eastcap_rest', entities=rest, wires=()),
    }


def survey(drills):
    # A local terrain read from before construction. Count overlap only once.
    path = Path('gantryore.txt')
    if not path.exists():
        return
    raw = next(s for s in path.read_text().splitlines() if s.startswith('resource iron-ore '))
    ore = {(int(x), int(y)): int(amount)
           for x, y, amount in re.findall(r'(-?\d+),(-?\d+)=(\d+)', raw)}
    covered = set()
    for x, output, direction in drills:
        y = output - STEP[direction][1]*2
        deposit = {(i, j) for i in range(x-2, x+3) for j in range(y-2, y+3)} & ore.keys()
        assert deposit, ('no iron', x, y)
        covered.update(deposit)
    print('Ore in surveyed mining area', sum(ore[pos] for pos in covered))


def check(parts, full, head='kw_firsthead'):
    cat = Catalog.load()
    names = f'gt_east2 gt_east1 gt_spur gt_entry {head} kilnway_iron kw_orepair'
    layouts = [source(n) for n in names.split()]
    layouts += [parts['trunk'], parts['lead']]
    if full:
        layouts.append(parts['rest'])
    cells, drills = {}, []
    for layout in layouts:
        for e in layout.entities.values():
            d = layout.dir(e) or 0
            for pos in layout.cells(cat, e):
                assert pos not in cells, (pos, e)
                cells[pos] = e.name, d, dict(e.attrs).get('ug')
            if e.name == 'electric-mining-drill':
                x, y = layout.xy(e)
                assert d in (0, 8)
                drills.append((x, y + STEP[d][1]*2, d))
    assert Counter(d for x,y,d in drills) == {0: 16 if full else 4, 8: 16 if full else 4}
    survey(drills)
    for x, y, direction in drills:
        for side in (85, 95):
            p = (x, y)
            seen = set()
            while p != (side, 34):
                assert p not in seen and p in cells, (x, y, p)
                seen.add(p)
                k, d, end = cells[p]
                if k == 'splitter':
                    if p in ((261, -53), (261, -54)):
                        p = (260, -53)
                    else:
                        assert p == (90, 31)
                        p = (90 if side == 85 else 91, 32)
                else:
                    assert k in ('transport-belt', 'underground-belt')
                    dx, dy = STEP[d]
                    distance = 5 if end == 'in' else 1
                    p = p[0] + dx*distance, p[1] + dy*distance
                    if end == 'in':
                        assert cells[p] == (k, d, 'out'), p
            assert cells[p][0] == 'transport-belt'
    # Unmoduled electric drills at 0.5 ore/s. Two lanes of 450/min.
    # 24 steel furnaces x 60 / 1.6 s for a single yellow belt of plates.
    print(len(drills), 'drills reach both furnace banks, nominal ore/min',
          min(len(drills) * 30, 900))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true', help='verify without rewriting layouts')
    args = p.parse_args()
    parts = modules()
    check(parts, False)
    check(parts, True)
    for stem, layout in parts.items():
        print(stem, Counter(e.name for e in layout.entities.values()))
        if args.check:
            saved = source(layout.name)
            def contents(l):
                return {(l.xy(e), e.name, l.dir(e), e.attrs) for e in l.entities.values()}
            assert contents(saved) == contents(layout)
        else:
            write_layout(layout, layout.name + '.fkp')
