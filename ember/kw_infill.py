"""Feed the western iron and copper furnaces together from the first drill orders.

python -B kw_infill.py --build regenerates the startup and reserve FK stamps.
The district compiler uses split_coal to keep the power trunk in its first order.
"""
from dataclasses import replace
from collections import Counter
from pathlib import Path
import sys
from fk.api import read_layout, write_layout
from fk.layout.text import dumps

DRILL = 'electric-mining-drill'
SEEDS = {
    'iron': ('westforgeore', {(-35,69),(-39,75)}),
    'red': ('kw_redstock_ore', {(-48,35)}),
}


def split_coal(layout):
    """The five south-facing drills feed plastic, separate from the pit coal tap."""
    drills = {k:e for k,e in layout.entities.items() if e.name==DRILL}
    assert {layout.xy(e) for e in drills.values()} == {(x,58) for x in range(42,55,3)}
    assert all(layout.dir(e)==8 for e in drills.values())
    assert not any(w.a in drills or w.b in drills for w in layout.wires)
    trunk = {k:e for k,e in layout.entities.items() if k not in drills}
    return (replace(layout, entities=trunk),
            replace(layout, entities=drills, wires=(), nets=(), covers=()))


def split():
    # Preserve both ore lanes and the tap nearest the existing copper pickup.
    # Each reserve stays with its own module, including the original FK entity keys.
    for group,(source,keep) in SEEDS.items():
        full = read_layout(source+'.fkp')
        assert not (full.wires or full.covers)
        if group=='red':
            assert set(full.nets)=={'ore/top','ore/lower'}
        else:
            assert not full.nets
        later = {k:e for k,e in full.entities.items() if e.name==DRILL and full.xy(e) not in keep}
        early = {k:e for k,e in full.entities.items() if k not in later}
        assert {full.xy(e) for e in early.values() if e.name==DRILL}==keep
        assert not (set(early)&set(later)) and {**early,**later}==full.entities
        for suffix,cells in [('',early),('_rest',later)]:
            # The early order owns both paths and the lower drill. All
            # three later drills join the upper path of the same module.
            nets=('ore/top',) if group=='red' and suffix else full.nets
            yield replace(full,name='kw_infill_'+group+suffix,entities=cells,nets=nets)


def check(build=False):
    jobs=0
    for l in split():
        path=l.name+'.fkp'
        if build:
            write_layout(l,path)
        actual=Counter(dumps(read_layout(path)).splitlines())
        expected=Counter(dumps(l).splitlines())
        assert not expected-actual and all(s.startswith('w 0 copper ') for s in actual-expected)
        if '_rest' in l.name:
            jobs+=len(l.entities)
    assert jobs==7
    line,pit=split_coal(read_layout('kw_generation_coal.fkp'))
    assert sum(e.name==DRILL for e in line.entities.values())==0
    assert jobs+len(pit.entities)==12
    if not build:
        for file in ('kilnway.plan','kilnway-open.plan'):
            plan=Path(file).read_text()
            for l in split():
                assert plan.count('paste '+l.name+'.fkp ')==1, l.name
            assert plan.index('  copperInfill: paste') < plan.index('  wire @-56,21 small-electric-pole @-53,19')
            assert 'when (built westDig and built westNorth) or made electric-mining-drill >= 74 or time >= 116m' in plan
            for count,x in ((30,28),(12,20),(18,24)):
                assert f'carry electronic-circuit {count} in @{x},32' in plan
        for main,qty in [('works',0),('utilities',18)]:
            layout=read_layout('kw_district_'+main+'.fkp')
            assert Counter(e.name for e in layout.entities.values())[DRILL]==qty
    print('Both copper feeds start with western iron. Four iron and five plastic drills follow.')


if __name__=='__main__':
    check('--build' in sys.argv)
