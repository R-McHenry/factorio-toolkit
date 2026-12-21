"""Verify the starter AM1 and drill branch plus the larger AM2 reserve.

Run python -B kw_amspur.py --build to recompile both FK sources.
Use --field kw_mall141 to check the old play's starter surveys.
"""
import argparse
import json
from pathlib import Path

from fk.api import Catalog, force, read_layout
from make_kilnway import build


def check(field=None):
    cat = Catalog.load()
    spur = read_layout('kw_amspur.fkp')
    footprint = {p: e for e in spur.entities.values() for p in spur.cells(cat, e)}
    # The two machine taps, the shared storage bin and power poles already exist.
    start = json.loads(Path('sprout90.json').read_text())['entities']
    site = {(e['x'], e['y']): e['name'] for e in start}
    for stem in ('gantryprime', 'kilnway_starter'):
        starter = read_layout(stem+'.fkp')
        for e in starter.entities.values():
            for p in starter.cells(cat,e):
                site[p] = e.name
    assert site[24,32] == 'assembling-machine-1' and site[28,32] == 'assembling-machine-2'
    assert site[26,52] == 'transport-belt' and site[26,36] == 'transport-belt'
    assert not site.keys() & footprint.keys()
    for stem in ('kw_prime', 'kw_armfeed', 'kw_drill', 'kw_amfeed'):
        layout = read_layout(stem+'.fkp')
        for e in layout.entities.values():
            for p in layout.cells(cat,e):
                assert p not in footprint, (stem,p)

    def power(grid):
        for (x,y), e in footprint.items():
            if 'inserter' in e.name:
                assert any(n == 'medium-electric-pole' and max(abs(i-x),abs(j-y)) <= 3
                           for (i,j),n in grid.items()), (x,y)
    power(site)

    # Follow the shared run and both exit paths. No turns on underground ends.
    source = footprint[26,51]
    attrs = dict(source.attrs)
    assert attrs['use_filters'] == 'true'
    assert json.loads(attrs['filters']) == [dict(index=1, name='iron-plate')]
    assert spur.dir(source) == 8
    fork = footprint[29,37]
    assert fork.name == 'splitter' and not spur.dir(fork)
    assert set(spur.cells(cat,fork)) == {(28,37),(29,37)}
    seen = {(26,51), (28,37), (29,37)}

    def trace(x,y,end):
        while (x,y) != end:
            assert (x,y) not in seen
            seen.add((x,y))
            entity = footprint[x,y]
            dx,dy = {0:(0,-1),4:(1,0),12:(-1,0)}[spur.dir(entity) or 0]
            assert entity.name == 'transport-belt'
            if (x,y) == (27,36):
                # Jump the live green science line without consuming a tunnel pair.
                arm = footprint[25,36]
                assert arm.name == 'long-handed-inserter' and spur.dir(arm)==4
                # Stop on a blind corner. A west-facing pickup sideloads
                # plates onto the lab conveyor whenever the arm is busy.
                assert (dx,dy)==(0,-1) and (x+dx,y+dy)==(27,35)
                assert (27,35) not in site and (27,35) not in footprint
                assert spur.dir(footprint[28,36])==12
                assert (x-4,y)==(23,36)
                seen.add((25,36))
                dx,dy = -4,0
            x,y = x+dx,y+dy
    trace(26,50,(29,37))
    for x,split_x in [(23,28),(29,29)]:
        trace(split_x,36,(21,35) if x==23 else (x,34))
        assert footprint[x,34].name == 'inserter' and spur.dir(footprint[x,34]) == 8
        seen.add((x,34))
    # The AM1 arm still picks up at (23,35). Plates that pass it turn
    # west into the same network bin as the starter inserter press.
    assert spur.dir(footprint[23,35]) == 12 and site[20,35] == 'storage-chest'
    outlet=footprint[21,35]
    assert outlet.name == 'inserter' and spur.dir(outlet) == 4
    condition=json.loads(dict(outlet.attrs)['logistic_condition'])
    assert condition['first_signal']['name']=='iron-plate'
    assert condition['constant']==120 and condition['comparator']=='<'
    seen.add((21,35))
    assert seen == set(footprint)
    prior = Path('kw_auto_core.fkp').read_text()
    cap = prior.replace('kw_auto_core','kw_presscap').replace('"constant":12,','"constant":36,')
    assert cap == Path('kw_presscap.fkp').read_text()
    print('AM1, drill and plate storage traced, five inserters in power coverage, AM2 cap change isolated')
    if field:
        surveys = 0
        with Path('../.game/ember/plays',field+'.jsonl').open() as f:
            for line in f:
                if 'read -80,' not in line:
                    continue
                row = json.loads(line)
                if row['row'] != 'view':
                    continue
                live = {}
                for key,obj in row['result']['seen'].items():
                    i,j,name = key.split('/')[-1].split('#')[0].split(',')
                    x,y = int(i),int(j)
                    if not (18 <= x <= 33 and 29 <= y <= 56):
                        continue
                    live[x,y] = name
                    if name.startswith('assembling-machine') or name in ('radar','roboport'):
                        width = 2 if name == 'roboport' else 1
                        assert all(max(abs(x-m),abs(y-n)) > width for m,n in footprint)
                assert not live.keys() & footprint.keys()
                power(live)
                assert live[26,52] == 'transport-belt'
                assert live[24,32] == live[28,32] == 'assembling-machine-2'
                surveys += 1
        assert surveys
        print(surveys, 'earlier starter surveys clear')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--build',action='store_true')
    parser.add_argument('--field')
    options = parser.parse_args()
    force(research='none')
    if options.build:
        for stem in ('kw_presscap','kw_amspur'):
            build(stem)
    check(options.field)
