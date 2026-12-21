"""Commission both bus plate lanes from the starter while remote ore travels."""
import json
from collections import Counter
from fk.api import Catalog, force, read_layout
from spine_build import Parts


def build():
    p = Parts()

    def pickup(x, y, item):
        # Sample the ends of mixed lanes at one yellow arm each.
        filters = json.dumps([dict(index=1, name=item)], separators=(',', ':'))
        p.put('inserter', x, y, f"W filters='{filters}' use_filters=true")

    def east(x, end, y):
        assert 2 <= end-x <= 5
        p.put('underground-belt', x, y, 'E ug=in')
        p.put('underground-belt', end, y, 'E ug=out')

    pickup(30, 28, 'copper-plate')
    p.row(31, 48, 28)
    east(49, 53, 28)
    p.row(54, 78, 28)
    east(79, 82, 28)       # Quarry pair
    p.col(83, 28, 32)
    p.row(83, 83, 33)
    p.col(84, 33, 56)
    p.under(84, 57, 62)    # Iron injection and the return lane
    p.row(84, 96, 63)
    east(97, 101, 63)      # Arm workshop
    p.row(102, 104, 63)

    pickup(27, 52, 'iron-plate')
    p.row(28, 28, 52)
    east(29, 31, 52)
    p.row(32, 35, 52)
    p.col(36, 47, 52, 'N')
    p.row(36, 48, 46)
    east(49, 51, 46)
    p.row(52, 78, 46)
    east(79, 82, 46)
    p.col(83, 46, 57)
    p.row(83, 83, 58)
    east(84, 87, 58)       # Leave the iron ore and coal at (85,57) isolated
    p.row(88, 89, 58)
    p.save('kw_prime')


def check():
    cat = Catalog.load()
    l = read_layout('kw_prime.fkp')
    here = {l.xy(e): e for e in l.entities.values()}
    assert len(here) == len(l.entities)
    # Check both complete paths from the mixed starter belts to their joins.
    reached = set()
    for x, y, item, destination in ((30,28,'copper-plate',(105,63)),
                                     (27,52,'iron-plate',(90,58))):
        arm = here[x,y]
        attrs = dict(arm.attrs)
        assert l.dir(arm) == 12 and attrs['use_filters'] == 'true'
        assert json.loads(attrs['filters']) == [dict(index=1, name=item)]
        reached.add((x,y))
        x += 1
        while (x,y) != destination:
            assert (x,y) not in reached, (x,y)
            reached.add((x,y))
            segment = here[x,y]
            d = l.dir(segment) or 0
            dx, dy = [(0,-1),(1,0),(0,1),(-1,0)][d//4]
            if dict(segment.attrs).get('ug') == 'in':
                for skip in range(1,6):
                    exit_ = here.get((x+dx*skip,y+dy*skip))
                    if exit_ and l.dir(exit_) == d and dict(exit_.attrs).get('ug') == 'out':
                        break
                else:
                    raise AssertionError((x,y,'unpaired underground'))
                x, y = x+dx*skip, y+dy*skip
            else:
                x, y = x+dx, y+dy
    assert reached == set(here)
    assert (85,58) not in here  # No ore or coal from the outer iron lane
    for stem in ('kw_armwing', 'kw_quarryfeed', 'kw_iron_return', 'sb_head', 'kilnway_iron',
                 'kw_firsthead', 'kw_armfeed', 'kw_pipebench', 'kw_shopline'):
        other = read_layout(stem + '.fkp')
        for e in other.entities.values():
            overlap = set(other.cells(cat, e)) & here.keys()
            assert not overlap, (stem, overlap)
        if stem == 'sb_head':
            exits = {other.xy(e): other.dir(e) for e in other.entities.values()}
            assert exits[90,58] == 8 and exits[105,63] == 4
    print(Counter(e.name for e in here.values()))


if __name__ == '__main__':
    force(research='none')
    build()
    check()
