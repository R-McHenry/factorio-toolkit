"""An iron feed for both the starter circuits and the construction arm assembler."""
from collections import Counter
import json
from pathlib import Path

from fk.api import Catalog, force, read_layout
from spine_build import Parts


def spur():
    p = Parts()
    # Split the return between the workshops and the downstream mill.
    p.put('splitter', 8, 57, 'E')
    p.col(9, 39, 56, 'N')
    # The bridge picks up at y38 before the turn towards the arm maker.
    p.row(9, 10, 38)
    p.col(11, 38, 38, 'N')
    p.put('long-handed-inserter', 11, 36, 'S')
    p.col(11, 34, 34, 'N')
    p.put('inserter', 11, 33, 'S')
    # The north output feeds the drill and machine lift across the two lanes.
    p.row(11, 14, 37)
    p.put('splitter', 15, 37, 'E')
    p.row(16, 16, 37)
    p.col(17, 37, 37, 'N')
    p.put('underground-belt', 17, 36, 'N ug=in')
    p.put('underground-belt', 17, 31, 'N ug=out')
    p.put('inserter', 18, 31, 'W')
    p.pole(7, 55)
    p.pole(10, 34)
    p.pole(16, 30)
    p.save('kw_armfeed',Path('kw_armfeed.fk').read_text(encoding='utf8'))
    q = Parts()
    for line in Path('kw_study.ent').read_text().splitlines():
        if line.split()[1] in ('20,59','21,59'):
            q.lines.append(line)
    assert len(q.lines) == 2
    q.save('kw_armbin')


def check():
    cat = Catalog.load()
    path = Path('../.game/ember/plays/kw_rush119.jsonl')
    with path.open() as src:
        row = next(json.loads(line) for line in src
                   if 'read -60,-38,78,90' in line and 'seen' in line)
    occupied = {}
    poles = {}
    for key in row['result']['seen']:
        i, j, n = key.split('/')[-1].split(',')
        x, y = int(i), int(j)
        if 'electric-pole' in n:
            poles[x,y] = 3 if n.startswith('medium') else 2
        size = 3 if n.startswith('assembling-machine') else 2 if 'furnace' in n else 1
        for a in range(-(size//2), (size+1)//2):
            for b in range(-(size//2), (size+1)//2):
                occupied[x+a,y+b] = n
    for pos in ((8,57), (9,57)):
        assert occupied[pos] == 'transport-belt'
    del occupied[8,57]  # explicit removal before study
    for stem in ('kw_armfeed','kw_armbin'):
        layout = read_layout(stem + '.fkp')
        for e in layout.entities.values():
            for pos in layout.cells(cat,e):
                assert pos not in occupied, (stem, pos, occupied.get(pos))
                occupied[pos] = e.name
                if 'electric-pole' in e.name:
                    poles[pos] = 2
        for e in layout.entities.values():
            if 'inserter' in e.name:
                x,y = layout.xy(e)
                assert any(max(abs(i-x),abs(j-y)) <= poles[i,j] for i,j in poles), (x,y)
        print(stem, Counter(e.name for e in layout.entities.values()))


if __name__ == '__main__':
    force(research='none')
    spur()
    check()
