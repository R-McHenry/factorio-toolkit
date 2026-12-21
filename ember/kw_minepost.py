"""Free the battery acid tap when the explosives shop is already standing."""
from fk.api import Catalog, force, read_layout
from spine_build import Parts


def check():
    cat=Catalog.load()
    def footprint(stem):
        layout=read_layout(stem+'.fkp')
        return {q:e.name for e in layout.entities.values() for q in layout.cells(cat,e)}
    shop=footprint('kw_mines')
    supply=footprint('kw_framefeed')
    assert shop.keys() & supply.keys()=={(3,-32)}
    assert shop.pop((3,-32))=='small-electric-pole'
    assert supply[3,-32]=='pipe-to-ground'
    assert footprint('kw_acid_tap')=={(3,-32):'pipe-to-ground'}
    assert footprint('kw_minepost')=={(1,-32):'small-electric-pole'}
    assert (1,-32) not in shop and (1,-32) not in supply
    shop[1,-32]='small-electric-pole'
    # The plan wires the new post to these two existing poles before removal.
    assert all(shop[pos]=='small-electric-pole' for pos in [(-3,-33),(6,-32)])
    poles=[p for p,k in shop.items() if k=='small-electric-pole']
    for (x,y),kind in shop.items():
        if 'inserter' in kind:
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in poles),(x,y)
    def tap(stem):
        l=read_layout(stem+'.fkp')
        return [l.dir(e) for e in l.entities.values() if l.xy(e)==(3,-32)]
    assert tap('kw_acid_tap')==tap('kw_framefeed')==[12]
    print('Mine shop clear of frame fluids after pole relocation')


if __name__=='__main__':
    force(research='none')
    p=Parts()
    p.pole(1,-32)
    p.save('kw_minepost')
    p=Parts()
    p.put('pipe-to-ground',3,-32,'W')
    p.save('kw_acid_tap')
    check()
