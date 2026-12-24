"""Refuel the entire western iron bank independently of the explosives coal split."""
from pathlib import Path
import json,re,sys
from fk.api import Catalog,read_layout,read_reading
from kw_westbelts import compile_site
NAME='kw_redpower_coal'


def orders():
    return """[
  at 93m
  # Take any coal on the ore belt. The hopper at (-78,50) fuels the row independently.
  request @-50,30 requester-chest coal=120
  westFuel: paste kw_redpower_coal.fkp @0,0 ghosts strict
]
[
  when done westFuel and free fast-inserter >= 1
  upgrade @-51,30 inserter fast-inserter
]"""


def build():
    for name in (NAME,'kw_westhopper'):
        compile_site(Catalog.load(),True,name)


def check():
    cat=Catalog.load()
    plan=Path('kilnway.plan').read_text()
    allcells={}
    for stem,i,j in [('base',0,0)]+re.findall(r'paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)',plan):
        if stem==NAME:continue
        l=read_reading('history90_layout.json').layout if stem=='base' else read_layout(stem+'.fkp')
        for e in l.entities.values():
            for a,b in l.cells(cat,e):
                allcells[a+int(i),b+int(j)]=e.name,l.dir(e) or 0
    l=read_layout(NAME+'.fkp')
    cells={p:(e.name,l.dir(e) or 0) for e in l.entities.values() for p in l.cells(cat,e)}
    assert not cells.keys()&allcells.keys(),cells.keys()&allcells.keys()
    assert allcells[-50,30][0]=='requester-chest'
    assert allcells[-51,30]==('inserter',4)
    assert allcells[-57,28][0]==allcells[-60,56][0]=='small-electric-pole'
    assert allcells[-61,56]==allcells[-61,27]==('transport-belt',0)
    assert cells[-62,56]==('inserter',4)
    assert cells[-63,56]==('transport-belt',12)
    assert cells[-64,54]==cells[-63,54]==('splitter',0)
    assert all(cells[-64,y][1]==0 for y in (53,55,56))
    assert all(cells[-63,y]==('transport-belt',0) for y in range(28,54))
    assert cells[-63,27]==cells[-62,27]==('transport-belt',4)
    assert allcells[-64,52]==('transport-belt',12)
    # The original belt can carry only iron ore for minutes at a time.
    # Send fuel onto the westbound belt downstream of this pickup.
    if 'kw_westhopper.fkp' in plan:
        from fk.facts import rates
        from kw_masonry import terrain
        name='kw_westhopper'
        hopper=compile_site(cat,False,name)
        order=Path(name+'.plan').read_text()
        for file in ('kilnway-open.plan','kilnway.plan'):
            assert Path(file).read_text().count(order)==1
        _,water,_,survey=terrain()
        for e in hopper.entities.values():
            x,y=hopper.xy(e)
            assert (x,y) not in water and (x//32,y//32) in survey
            assert all(-25<=a-b<25 for a,b in ((x,-56),(y,41)))
        assert allcells[-78,49][0]=='small-electric-pole'
        assert allcells[-78,50][0]=='iron-chest' and allcells[-78,51]==('inserter',0)
        assert all(allcells[x,52]==('transport-belt',12) for x in range(-109,-77))
        assert allcells[-110,52]==('splitter',12) and allcells[-111,53]==('transport-belt',12)
        assert allcells[-112,53]==('transport-belt',8)
        assert allcells[-113,52]==('transport-belt',12) and allcells[-114,52]==('transport-belt',12)
        assert allcells[-117,57]==allcells[-117,61]==('underground-belt',8)
        fuels=json.loads(Path('../fk/facts/data/facts.json').read_text())['fuels']
        bank=read_layout('kw_westmill_bank.fkp')
        ovens=[e.name for e in bank.entities.values() if 'furnace' in e.name]
        assert len(ovens)==32
        demand=sum(cat.entity(n)['energy']['usage_w'] for n in ovens)*60/float(fuels['coal']['fuel_value_j'])
        interval,amount=map(int,re.search(r'on millCoal repeat (\d+)s [^\n]+carry coal (\d+) in @-78,50',order).groups())
        transfer=60*rates.inserter_rate('inserter',hand=1,bulk_hand=1)
        assert min(amount*60/interval,transfer)>=demand
        print('Western coal bin reaches both furnace rows.',round(demand,2),'coal/min at full load.',amount*60/interval,'ordered per minute.')


if __name__=='__main__':
    if '--check' not in sys.argv:build()
    check()
