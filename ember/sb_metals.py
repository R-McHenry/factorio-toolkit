"""Lab the three production rows as one layout with open belt ends."""
from fk.api import Oracle, asks, elaborate, force, read_layout, standing_layout
from collections import Counter
import argparse

def fixture(arm,double,mine):
    d=elaborate('lab_sb_double.fk' if double else 'lab_sb_metals.fk')
    layout=standing_layout(d)
    def piece(key,n,x,y,r,attrs=()):
        return layout.entity(key,n,x,y,r,attrs)
    entities=[piece('coal'+str(y),'transport-belt',50,y,0) for y in range(24,31)]
    occupied={}
    names='sb_coal gt_entry kilnway_intake kw_firsthead kw_orepair kilnway_iron kilnway_copper sb_head'.split()
    if double:names.append('sb_second')
    upstream='kw_firstpit kw_east gt_east2 gt_east1 gt_spur'.split()
    if mine:names.extend(upstream)
    for name in names:
        p=read_layout(name+'.fkp')
        for k,e in p.entities.items():
            x,y=p.xy(e)
            if name in upstream or (name=='gt_entry' and mine):pass
            elif name=='kw_orepair' and mine:pass
            elif y<20 or (name=='sb_second' and x>=140):continue
            n=e.name
            if (x,y)==(51,26) and arm:n=arm
            assert (x,y) not in occupied,(x,y,name)
            occupied[x,y]=n
            entities.append(piece(name+'_'+k,n,x,y,p.dir(e),(('resource','iron-ore'),) if n=='electric-mining-drill' else e.attrs))
    # The three recipe declarations in the lab source type the ports only.
    # Paste all actual machines, arms and belts from the production layouts.
    layout=layout.with_entities(remove=tuple(layout.entities),add=entities)
    assert sum(e.name=='steel-furnace' for e in layout.entities.values())==(68 if double else 44)
    return d,layout,asks(d)

def test(a):
    d,l,t=fixture(a.arm,a.double,a.mine)
    print('fixture',len(l.entities),'arm',a.arm or 'production',flush=True)
    if a.check:return
    with Oracle(research='none') as o:
        p=o.paste(l,design=d,table=t)
        for k,rate in [('ore',900),('cu',450),('fuel',150)]+([('moreOre',900)] if a.double else []):
            if a.mine and k=='ore':continue
            o.supply(d,t,'.'+k,rate=rate/60,paste=p)
        for k in ('sheet','wireMetal','alloy')+(('extra',) if a.double else ()):
            o.sink(d,t,'.'+k,rate=15,intermittent=False,paste=p)
        o.advance(a.warm*3600,warmup=True)
        for i in range(3):
            o.advance(7200)
            m=o.measured(d,t,paste=p)
            print(i+1,[(r.port,round(r.got*60,2)) for r in m.rows if r.port.startswith('.') and r.got is not None],flush=True)
        g=o.reading(None)
        print(Counter((g.layout.xy(e)[0],g.seen[k].doing) for k,e in g.layout.entities.items() if e.name=='steel-furnace'))

if __name__=='__main__':
    force(research='none')
    parser=argparse.ArgumentParser()
    parser.add_argument('--arm',choices=('inserter','fast-inserter'))
    parser.add_argument('--warm',type=int,default=6)
    parser.add_argument('--mine',action='store_true')
    parser.add_argument('--double',action='store_true')
    parser.add_argument('--check',action='store_true')
    test(parser.parse_args())
