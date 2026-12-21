"""Split the native kw_prime layout at the two science taps without changing any tile.

Run python -B kw_techfeed.py --build after regenerating kw_prime. Without --build
the checks compare the deployed pieces with the single source layout.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import sys

from fk.api import read_layout, write_layout
from fk.layout.text import dumps
from kw_prime import check as check_prime

CORE = 'kw_techfeed_core'
BUS = 'kw_techfeed_prime'


def split():
    original = read_layout('kw_prime.fkp')
    assert not original.wires and not original.nets
    # Keep both sides of the underground at x29..31 in the first paste.
    # The two local exports end immediately under the military pickups.
    core = {(x, 28) for x in range(30, 39)}
    core.update((x, 52) for x in range(27, 36) if x != 30)
    core.update((36, y) for y in range(47, 53))
    core.update((x, 46) for x in range(36, 40))
    subset = {CORE: {}, BUS: {}}
    for key, entity in original.entities.items():
        which = CORE if original.xy(entity) in core else BUS
        subset[which][key] = entity
    assert {original.xy(e) for e in subset[CORE].values()} == core
    assert len(subset[CORE]) == 27
    assert len(subset[BUS]) == 146
    return {stem: replace(original, name=stem, entities=entities)
            for stem, entities in subset.items()}


def check(build=False):
    check_prime()
    layouts = split()
    for stem, layout in layouts.items():
        path = Path(stem + '.fkp')
        if build:
            write_layout(layout, str(path))
        assert dumps(layout) == path.read_text(), f'Regenerate {path}'
        saved = read_layout(str(path))
        assert set(saved.entities) == set(layout.entities)
        print(stem, dict(Counter(e.name for e in saved.entities.values())))
    local = layouts[CORE]
    points = {local.xy(e): e for e in local.entities.values()}
    assert {p for p,e in points.items() if e.name=='underground-belt'} == {(29,52),(31,52)}
    study = read_layout('kw_studyboost.fkp')
    taps = {(study.xy(e),study.dir(e)) for e in study.entities.values() if e.name=='inserter'}
    for x,y in ((39,46),(38,28)):
        assert ((x,y-1),8) in taps
        assert points[x,y].name == 'transport-belt' and local.dir(points[x,y]) == 4
    assert layouts[CORE].entities.keys().isdisjoint(layouts[BUS].entities)
    print('Both military inputs are reachable before the remote bus order.')


if __name__ == '__main__':
    check('--build' in sys.argv)
