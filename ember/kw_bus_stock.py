"""A small gear shop and circuit outlet inside the starter bay of the main bus."""
from fk.api import Catalog,force,read_layout
from spine_build import Parts


def build():
    p=Parts()
    # The iron branch at y71 runs west to the cable/circuit pair. The two
    # poles at x126 already cover all the inserters and the gear machine.
    p.put('assembling-machine-1',129,74,'recipe=iron-gear-wheel')
    p.put('inserter',128,72,'N')
    for x,y,d,cx,cy,item,cap in [
        (127,74,'E',126,74,'iron-gear-wheel',150),
        (127,76,'S',127,75,'electronic-circuit',160)]:
        p.put('inserter',x,y,d+' connect_to_logistic_network=true '
              'logistic_condition=\'{"comparator":"<","constant":%d,'
              '"first_signal":{"name":"%s","type":"item"}}\'' % (cap,item))
        p.put('storage-chest',cx,cy)
    p.save('kw_bus_stock')
    cat=Catalog.load()
    old=read_layout('kw_shopline.fkp')
    add=read_layout('kw_bus_stock.fkp')
    occupied={cell:e.name for e in old.entities.values() for cell in old.cells(cat,e)}
    for e in add.entities.values():
        cells=add.cells(cat,e)
        assert not occupied.keys() & cells
        if e.name!='storage-chest':
            assert any(occupied.get((126,p))=='small-electric-pole'
                       and max(abs(x-126),abs(y-p))<=2
                       for p in (72,76) for x,y in cells)
    assert all(occupied[q]=='transport-belt' for q in [(128,71),(127,77)])


if __name__=='__main__':
    force(research='none')
    build()
