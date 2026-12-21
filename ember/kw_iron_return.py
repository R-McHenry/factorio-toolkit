"""Feed the starter from the new iron stack without interrupting the eastern bus."""
from fk.api import Catalog,force,read_layout
from spine_build import Parts

CROSSINGS=(56,39,35,30,26,17,10)

def iron_return():
    p=Parts()
    # One powered arm on the outside of the stack. Retain the existing
    # eastbound belt in full while the return is under construction.
    p.put('fast-inserter',89,60,'E')
    p.put('transport-belt',88,60,'S')
    for x in range(88,-2,-1):
        if x in CROSSINGS:continue
        if x-1 in CROSSINGS:
            p.put('underground-belt',x,61,'W ug=in')
        elif x+1 in CROSSINGS:
            p.put('underground-belt',x,61,'W ug=out')
        else:
            p.put('transport-belt',x,61,'W')
    p.save('kw_iron_return')

def check(record):
    from sb_site import load_site
    cat=Catalog.load()
    layout=read_layout('kw_iron_return.fkp')
    tick,site=load_site(record)
    assert (90,60,'transport-belt') in site and (-2,61,'transport-belt') in site
    assert site[87,62,'small-electric-pole']['state']=='standing'
    occupied={(x,y) for x,y,n in site}
    for entity in layout.entities.values():
        assert not occupied.intersection(layout.cells(cat,entity)),entity
    row={layout.xy(e)[0]:e for e in layout.entities.values() if layout.xy(e)[1]==61}
    assert set(row)==set(range(-1,89))-set(CROSSINGS)
    assert all(layout.dir(e)==12 for e in row.values())
    assert all(row[x-1].name==row[x+1].name=='underground-belt' for x in CROSSINGS)
    print(tick,'westbound path clear at seven crossings')

if __name__=='__main__':
    import sys
    force(research='none')
    iron_return()
    for record in sys.argv[1:]:check(record)
