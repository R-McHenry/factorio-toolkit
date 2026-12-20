from fk.api import *
force(research='none')
def build(name):
    d=elaborate(name+'.fk')
    t=asks(d)
    l=standing_layout(d)
    j=judge(d,l,t)
    print(name,len(l.entities),j.verdict)
    for f in [f for f in (*d.findings,*t.findings,*j.findings) if not f.warning][:5]:
        print(f.code,f.msg)
    if not j.verdict.complete or any(not f.warning for f in (*d.findings,*t.findings,*j.findings)):
        raise ValueError(name)
    write_layout(l,name+'.fkp')
    if name=='kilnway_extended':
        patch=select(l,d,['shop/labParts','shop/labs','shop/labBox'])
        existing=read_reading('kilnway123.json').layout
        cat=Catalog.load()
        occupied={p for e in existing.entities.values() for p in existing.cells(cat,e)}
        conflicts=[p for e in patch.entities.values() for p in patch.cells(cat,e) if p in occupied]
        if conflicts: raise ValueError(conflicts)
        print('Lab addition',len(patch.entities))
        write_layout(patch,'kilnway_lab.fkp')
def check_expansions():
    # Compare footprints with the archived district. Terrain still needs a play.
    cat=Catalog.load()
    district=read_reading('kilnway123.json').layout
    occupied={p:e.name for e in district.entities.values() for p in district.cells(cat,e)}
    swaps={'kw_auto':{(1,-2),(1,0),(-3,-2),(3,0)},'kw_drill':{(27,30)}}
    for name in ["kw_auto","kw_drill","kw_gray","kw_mines","kw_reach","kw_crude","kw_wells","kw_refine"]:
        patch=read_layout(name+'.fkp')
        for e in patch.entities.values():
            for pos in patch.cells(cat,e):
                if pos in occupied and not (pos in swaps.get(name,()) and
                        occupied[pos] in ('inserter','fast-inserter') and e.name=='inserter'):
                    raise ValueError((name,pos,occupied[pos],e.name))
                occupied[pos]=name
    print('Expansion footprints checked')

if __name__=='__main__':
    build('kilnway_iron')
    build('kilnway_head')
    build('kilnway_mall')
    build('kilnway_copper')
    build('kilnway_intake')
    build('kilnway_return')
    build('kilnway_bus')
    build('kilnway_extended')
    build('kilnway_starter')
    build('kilnway_steel')
    build('kilnway_oil')
    build('kilnway_reserve')
    build('kw_auto')
    build('kw_drill')
    build('kw_gray')
    build('kw_mines')
    build('kw_reach')
    build('kw_crude')
    build('kw_wells')
    build('kw_refine')
    check_expansions()
