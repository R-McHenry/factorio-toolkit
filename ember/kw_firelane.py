"""Load the two press-mill rows with ore and coal in a private Factorio fixture.

The return belt is the only coal source. Simulate a working central pickup
and the observed construction gap at (0,70) with all four top furnaces cut
off from indirect fuel by the underground ore crossing.
"""
from collections import Counter
from pathlib import Path
import sys

from fk.api import Catalog, Oracle, force, read_layout, read_reading
from kw_westbelts import compile_site


def check():
    cat=Catalog.load()
    stamped=compile_site(cat,'--build' in sys.argv,'kw_firelane')
    zones=('kw_beltmill','kw_pitlift')
    base=read_reading('history90_layout.json').layout
    grid={}
    for area in (base,*(read_layout(n+'.fkp') for n in zones)):
        for e in area.entities.values():
            for p in area.cells(cat,e):grid[p]=(e.name,area.dir(e) or 0)
    assert len(stamped.entities)==7
    for e in stamped.entities.values():
        x,y=stamped.xy(e)
        assert (x,y) not in grid
        assert grid[x,69]==('transport-belt',12)
        top=y==67
        assert (stamped.dir(e) or 0)==(8 if top else 0)
        assert e.name==('long-handed-inserter' if top else 'inserter')
        assert grid[x,65 if top else 71][0]=='stone-furnace'
        anchor=(3,64) if top and x<=6 else (9,67) if top else (x-2,70)
        radius=3 if anchor==(3,64) else 2
        assert grid[anchor][0].endswith('electric-pole')
        assert max(abs(x-anchor[0]),abs(y-anchor[1]))<=radius
    for file in ('kilnway.plan','kilnway-open.plan'):
        plan=Path(file).read_text()
        assert 'when done beltMill\n  returnFuel: paste kw_firelane.fkp @0,0 ghosts strict' in plan
        assert 'when built millClear\n  beltMill: paste kw_beltmill.fkp' in plan
        assert 'at 90m40s\n  pressOre:' in plan
        assert 'pressOre: paste kw_pressore.fkp @0,0 ghosts strict\n  when done ridge\n  wire @-15,87' in plan
    print('All seven coal arms fit. Both rows and their permanent pole locations verified.')
    return stamped


def rig(stamped,missing):
    site=read_layout('kw_beltmill.fkp')
    add=[]
    def put(name,x,y,d=None,attrs=()):
        add.append(site.entity(f'test/feeder{len(add)}',name,x,y,d,attrs))
    for e in stamped.entities.values():
        put(e.name,*stamped.xy(e),stamped.dir(e))
    # Upgrade both ore inputs as in the plan. Hold the central fuel pickup
    # back in the second test to check three independent lower transfers.
    drop=[]
    for k,e in site.entities.items():
        x,y=site.xy(e)
        if (x,y)==(0,70) and missing:drop.append(k)
        if (x,y) in ((0,76),(0,77)):
            drop.append(k)
            put('fast-inserter',x,y,12)
    put('medium-electric-pole',3,64)
    put('small-electric-pole',9,67)
    for x in (1,3,5,7):
        put('stone-furnace',x,66)
        put('inserter',x-1,64,0)
        put('inserter',x-1,67,0)
    for x in range(-1,8):put('transport-belt',x,63,4)
    for y in range(64,68):put('transport-belt',-1,y,0)
    for y,side in ((70,'in'),(68,'out')):
        put('underground-belt',-1,y,0,{'ug':side})
    for y in range(71,86):put('transport-belt',-1,y,0)
    for x in range(0,19):
        put('transport-belt',x,69,12)
        put('transport-belt',x,68,4)
    # Sink the remaining coal separately to avoid blocking the fixture.
    put('steel-chest',-1,69)
    for x,y,d,box in [(0,83,4,1),(-2,82,12,-3),(19,69,4,20)]:
        put('steel-chest',box,y)
        put('fast-inserter',x,y,d)
    for x,y in [(-3,81),(1,81),(19,67),(15,66),(12,66)]:put('small-electric-pole',x,y)
    for x in (14,16,18):
        put('fast-inserter',x,67,8)
        put('steel-chest',x,66)
    return site.with_entities(add=add,remove=drop)


def measure(stamped,missing):
    with Oracle(research='none') as o:
        o.paste(rig(stamped,missing))
        o._send("""local s=game.get_surface('oracle')
        for _,q in ipairs{{1.5,83.5},{-2.5,82.5}} do
          s.find_entity('steel-chest',q).insert{name='iron-ore',count=2000}
        end
        s.find_entity('steel-chest',{20.5,69.5}).insert{name='coal',count=2100}""")
        prev=0
        for minute in (2,6):
            o.advance(3600*(2 if minute==2 else 4))
            data=o.reading(None)
            plates=0
            rows=Counter()
            for k,e in data.layout.entities.items():
                x,y=data.layout.xy(e)
                v=data.seen[k]
                if e.name=='steel-chest' and y==66:
                    plates+=sum(n for _,item,n in v.holds if item=='iron-plate')
                if e.name=='stone-furnace' and v.doing=='working':rows[y]+=1
            if minute==2:prev=plates
        rate=(plates-prev)/4
        print('Missing central arm' if missing else 'Both rows intact',dict(rows),rate,'plates/min')
        assert rate>=(115 if missing else 165),rate


if __name__=='__main__':
    force(research='none')
    stamped=check()
    if '--lab' in sys.argv:
        for missing in (False,True):measure(stamped,missing)
