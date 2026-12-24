"""Check the refit against the last recorded ship. Run from ember with PYTHONPATH=C:/fk."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from fk.api import Catalog, read_layout
from fk.facts import platform
from fk.planner.plan import parse
from kw_window import read, record


def verify(name):
    source = Path('five-refit.plan').read_text(encoding='utf8')
    parse(source)
    if name is None:
        name = source.splitlines()[0].split()[1].replace('kilnway_', 'kw_')
    strips = [tuple(map(int, row.split(','))) for row in
              re.findall(r'decon ([-\d,]+) on platform-1', source)]
    assert len(strips) == 4
    cat = Catalog.load()
    ship = None
    for line in record(name, '.jsonl').open(encoding='utf8'):
        if '"seen"' in line and ' on platform-' in line:
            view = json.loads(line)
            if view.get('row') == 'view' and ' on platform-' in view['words']:
                ship = view['result']
    assert ship
    occupied = set()
    remove, stay = Counter(), Counter()
    for key, state in ship['seen'].items():
        assert state['state'] != 'ghost', key
        x, y, kind = key.split('/')[-1].split(',')
        x, y, kind = int(x), int(y), kind.split('#')[0]
        if any(a <= x <= c and b <= y <= d for a, b, c, d in strips):
            remove[kind] += 1
        else:
            stay[kind] += 1
            occupied.update(cat.cells(kind, (x, y), 0))
    assert remove['assembling-machine-2'] == 4
    assert set(remove) <= {'assembling-machine-2','transport-belt','inserter','long-handed-inserter'}
    for part, count in [('asteroid-collector', 3), ('crusher', 3), ('solar-panel', 31),
                        ('gun-turret', 12), ('fast-inserter', 14), ('space-platform-hub', 1)]:
        assert stay[part] == count, (part, stay[part])
    drive = read_layout('kw_cargo_drive.fkp')
    bill = Counter()
    extra = set()
    # kw_whitefloor measures the actual 11 x 22 central deck. The other
    # occupied cells must also be present, apart from collector overhangs.
    central = {(x,y) for x in range(-6, 5) for y in range(2, 24)}
    for part in drive.entities.values():
        cells = set(drive.cells(cat, part))
        assert not cells & occupied, (part.name, cells & occupied)
        occupied.update(cells)
        extra.update(cells - central)
        bill[part.name] += 1
    thrust = next(e for e in drive.entities.values() if e.name == 'thruster')
    x, y = drive.xy(thrust)
    base, clear = platform.edge_rule('thruster', drive.dir(thrust) or 0)
    assert {(x+i,y+j) for i,j in base} <= central
    assert not {(x+i,y+j) for i,j in clear} & (central | occupied)
    data = read(name)
    stock = data[max(data)]['stock']
    print(name, 'recover', dict(remove), 'keep', dict(stay))
    print('Kit required and on ground', {k:(n,stock.get(k,0)) for k,n in bill.items()})
    print('Drive cells beyond the measured central deck', sorted(extra))
    assert all(stock.get(k,0) >= n for k,n in bill.items())
    assert bill['thruster'] == 1 and bill['storage-tank'] == 2 and bill['chemical-plant'] == 3


if __name__ == '__main__':
    verify(sys.argv[1] if len(sys.argv)>1 else None)
