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
def direct_bus():
    """Omit temporary parts superseded by the return lane and two splitters."""
    from dataclasses import replace
    cat=Catalog.load()
    base=read_layout('kilnway_bus.fkp')
    occupied={p for e in base.entities.values() for p in base.cells(cat,e)}
    for src,dst,omit in [
        ('kw_supply','kw_grid',{(75,62):'steel-chest',(76,62):'inserter'}),
        ('kilnway_mall','kw_shop',{(90,58):'transport-belt'}),
        ('kilnway_return','kw_loop',{(105,81):'transport-belt'}),
    ]:
        l=read_layout(src+'.fkp')
        keep={}
        for key,e in l.entities.items():
            cells=set(l.cells(cat,e))
            if len(cells)==1 and next(iter(cells)) in omit:
                if omit.pop(next(iter(cells)))!=e.name: raise ValueError(key)
                continue
            if cells & occupied: raise ValueError((dst,key,cells & occupied))
            occupied.update(cells)
            keep[key]=e
        if omit: raise ValueError(omit)
        write_layout(replace(l,name=dst,entities=keep),dst+'.fkp')

def separate_ports():
    """Keep all non-port placements available while the long links compete for ports."""
    from dataclasses import replace
    cat=Catalog.load()
    groups={
        'gt_east3':('kw_east',[(270,-22)]),
        'kw_grid':('kw_poles',[(87,86)]),
        'kilnway_bus':('kw_spine',[(129,86)]),
        'kilnway_steel':('kw_alloy',[(152,50)]),
        'kw_reach':('kw_south',[(174,134),(174,182),(174,229)]),
    }
    for src,(dst,points) in groups.items():
        l=read_layout(src+'.fkp')
        ports={k:e for k,e in l.entities.items() if e.name=='roboport'}
        if sorted((x+2,y+2) for x,y in (min(l.cells(cat,e)) for e in ports.values()))!=points:
            raise ValueError(src)
        if any(w.a in ports or w.b in ports for w in l.wires):
            raise ValueError('wired port in '+src)
        write_layout(replace(l,name=dst,entities={k:e for k,e in l.entities.items() if k not in ports}),dst+'.fkp')

def check_expansions():
    # Compare footprints with the archived district. Terrain still needs a play.
    cat=Catalog.load()
    district=read_reading('kilnway123.json').layout
    occupied={p:e.name for e in district.entities.values() for p in district.cells(cat,e)}
    swaps={'kw_auto':{(1,-2),(1,0),(-3,-2),(3,0)},'kw_drill':{(27,30)}}
    for name in ["kw_cases","kw_longs","kw_auto","kw_north","kw_buffer","kw_motor","kw_taps","kw_poly","kw_polyfeed","kw_drill","kw_gray","kw_mines","kw_reach","kw_crude","kw_wells","kw_refine"]:
        patch=read_layout(name+'.fkp')
        for e in patch.entities.values():
            for pos in patch.cells(cat,e):
                if name=='kw_taps' and pos in {(134,49),(128,80)} and occupied.get(pos)=='transport-belt':
                    if e.name!='splitter': raise ValueError(pos)
                    occupied[pos]=name
                    continue
                if pos in occupied and not (pos in swaps.get(name,()) and
                        occupied[pos] in ('inserter','fast-inserter') and e.name=='inserter'):
                    raise ValueError((name,pos,occupied[pos],e.name))
                occupied[pos]=name
    print('Expansion footprints checked')

def early_ore():
    """Partition the two scarce splitters from the original layouts."""
    from dataclasses import replace
    for src,dst,pos in [('kw_pit','kw_firstpit',(261,-54)),('kilnway_head','kw_firsthead',(90,31))]:
        l=read_layout(src+'.fkp')
        keep={k:e for k,e in l.entities.items() if not (e.name=='splitter' and e.piece.xy(l.node)==pos)}
        if len(keep)!=len(l.entities)-1: raise ValueError(src)
        write_layout(replace(l,name=dst,entities=keep),dst+'.fkp')

def check_iron_route(full=True):
    """Trace every drill to the first pair of furnace feed belts, including both splitters."""
    cat=Catalog.load()
    belts={}
    starts=[]
    junctions='kw_orepair' if full else 'kw_firstore'
    for name in ('kw_firstpit kw_east gt_east2 gt_east1 gt_spur gt_entry kw_firsthead kilnway_iron '+junctions).split():
        layout=read_layout(name+'.fkp')
        for e in layout.entities.values():
            d=e.piece.dir(layout.node) or 0
            x,y=e.piece.xy(layout.node)
            if e.name=='electric-mining-drill':
                starts.append((x,y+{0:-2,8:2}[d]))
            if e.name in {'transport-belt','splitter'}:
                for cell in layout.cells(cat,e):
                    belts[cell]=(e.name,d)
    if len(starts)!=32: raise ValueError(starts)
    def trace(start,side):
        p=start
        seen=set()
        while p!=(side,34):
            if p in seen or p not in belts: raise ValueError(('ore route',start,side,p))
            seen.add(p)
            name,d=belts[p]
            x,y=p
            if name=='splitter':
                if x==261: p=(260,-53)
                elif y==31: p=(90 if side==85 else 91,32)
                else: raise ValueError(('unexpected junction',p))
            else:
                dx,dy={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}[d]
                p=(x+dx,y+dy)
        return len(seen)
    lengths=[trace(start,side) for start in starts for side in ([85,95] if full else [85])]
    print('Eastern ore paths',len(lengths),'range',min(lengths),max(lengths))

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
    build('kw_poly')
    build('kw_polyfeed')
    build('kw_motor')
    build('kw_taps')
    build('kw_cases')
    build('kw_longs')
    build('kw_auto')
    build('kw_ironbin')
    build('kw_north')
    build('kw_buffer')
    build('kw_drill')
    build('kw_gray')
    build('kw_mines')
    build('kw_reach')
    build('kw_crude')
    build('kw_wells')
    build('kw_refine')
    direct_bus()
    build('kw_port')
    separate_ports()
    check_expansions()
    build('kw_firstore')
    build('kw_orepair')
    early_ore()
    check_iron_route(False)
    check_iron_route()
