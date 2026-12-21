"""Verify the six-piece steel chest press. Run from ember with PYTHONPATH=C:/fk."""
import argparse
import json
from math import dist
from pathlib import Path
import re

from fk.api import (
    Catalog, asks, elaborate, force, judge, read_layout, read_reading, standing_layout,
    write_layout,
)
from fk.layout.text import dumps
from kw_masonry import terrain

NAME = 'kw_casefeed'
ANCHOR = (-29, 73)
POLE = (-26, 70)
BIN = (-25, 71)
RELAY = (-7, 54)
PRESS = (-28, 70)


def check(plan, build=False):
    force(research='none')
    cat = Catalog.load()
    d = elaborate(NAME + '.fk')
    layout = standing_layout(d)
    table = asks(d)
    result = judge(d, layout, table)
    errors = [f for f in (*d.findings, *table.findings, *result.findings) if not f.warning]
    assert result.verdict.complete and not errors, errors
    path = NAME + '.fkp'
    if build:
        write_layout(layout, path, catalog=cat)
    assert dumps(layout, cat) == Path(path).read_text(), 'Regenerate with --build'
    _, water, _, chunks = terrain()
    cells, pieces = {}, {}
    i, j = POLE
    for e in layout.entities.values():
        q = layout.xy(e)
        pieces[q] = (e.name, layout.dir(e) or 0, dict(e.attrs))
        for p in layout.cells(cat, e):
            assert p not in cells and p not in water and (p[0] // 32, p[1] // 32) in chunks
            assert max(abs(a-b) for a, b in zip(p, RELAY)) < 25, ('logistic reach', p)
            cells[p] = q
        assert any(max(abs(x-i), abs(y-j)) <= 2 for x, y in layout.cells(cat, e)), ('power', q)

    old = {}
    lines = [s for s in plan.read_text().splitlines() if ' on platform-' not in s]
    placements = re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)', '\n'.join(lines))
    for name, dx, dy in [('base', 0, 0)] + placements:
        if name == NAME:
            assert (int(dx), int(dy)) == (0, 0)
            continue
        base = read_reading('history90_layout.json').layout if name == 'base' else read_layout(name + '.fkp')
        for e in base.entities.values():
            x, y = base.xy(e)
            q = x + int(dx), y + int(dy)
            if q in [ANCHOR, BIN, RELAY, (-24, 71), (-5, -1), (-5, 0), (-4, 2)]:
                old[q] = (e.name, base.dir(e) or 0, dict(e.attrs))
            if -36 <= q[0] <= -18 and 62 <= q[1] <= 78:
                for a, b in base.cells(cat, e):
                    p = a + int(dx), b + int(dy)
                    assert p not in cells, (p, name, e.name)
    assert old[ANCHOR][0] == 'medium-electric-pole' and dist(ANCHOR, POLE) <= 7.5
    assert old[RELAY][0] == 'roboport'
    assert old[BIN][0] == 'storage-chest' and 'bar' not in old[BIN][2]
    assert old[-24, 71][:2] == ('inserter', 4)
    assert pieces[POLE][0] == 'small-electric-pole'
    assert pieces[PRESS][2]['recipe'] == 'steel-chest'

    # The adjacent steel furnaces and this press share a storage bin.
    assert pieces[-26, 71][:2] == ('inserter', 4) and cells[-27, 71] == PRESS
    attrs = pieces[-26, 71][2]
    assert attrs['use_filters'] and json.loads(attrs['filters'])[0]['name'] == 'steel-plate'
    condition = json.loads(attrs['logistic_condition'])
    assert attrs['connect_to_logistic_network'] and condition['first_signal']['name'] == 'steel-chest'
    assert (condition['comparator'], condition['constant']) == ('<', 3)
    assert pieces[-26, 69][:2] == ('inserter', 12) and cells[-27, 69] == PRESS
    assert pieces[-25, 69][:2] == ('transport-belt', 8)
    assert pieces[-25, 70][:2] == ('inserter', 0)
    assert old[-5, -1][0] == 'requester-chest'
    assert old[-5, 0][:2] == ('inserter', 0)
    assert (-5, 1) in cat.cells(old[-4, 2][0], (-4, 2), 0)
    print('Checked', len(cells), 'cells against history90 and', len(placements), 'surface pastes.')
    print('Steel bin, chest return, logistic reach, power and final requester arm verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--plan', type=Path, default=Path('kilnway-open.plan'))
    args = parser.parse_args()
    check(args.plan, args.build)
