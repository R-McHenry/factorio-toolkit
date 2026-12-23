"""FK-routed western iron feed. FK tunnels below two poles, steel and copper.
The supplied test makes gears, pipes and engines from iron and steel.
"""
from collections import Counter
import json
import sys

from fk.api import Catalog,Oracle,read_layout,write_layout
from kw_firstshift import signatures
from fk.api import force,route,Options,Effort,Scoped
from kw_nets_test import compiled,check,interrupt

def extension(save=False):
    force(research='none')
    d,t,l=compiled('crank')
    add=[]
    blocked={(-44,42),(-38,42),(-29,42),(-26,37),
             (-17,27),(-20,30),(-12,30),(-14,24),(-15,23),(-16,23)}
    spans=[('AcrossSteel',-52,42),('AcrossCopper',-26,33),
           ('ToPipe',-26,25),('ToGears',-14,23)]
    for module,x,y in spans:
        design,tasks,base=compiled('crankrun',module=module)
        avoid=frozenset((a-x,b-y) for a,b in blocked)
        options=Options(keep_off=avoid,work=15000,effort=Scoped(Effort(inserters=('inserter',),ground=True)))
        segment=route(design,base,tasks,options=options).layout
        check(design,tasks,segment)
        for k,e in segment.entities.items():
            a,b=segment.xy(e)
            assert e.name in ('transport-belt','underground-belt')
            assert (a+x,b+y) not in blocked and dict(e.attrs)['net']=='iron'
            # Preserve the router's underground end and direction on the parent net.
            attrs=dict(e.attrs,net='mill/plates')
            add.append(l.entity('mill/lifts/'+module+str(len(add)),e.name,a+x,b+y,segment.dir(e) or 0,attrs))
    new=l.with_entities(add=add)
    ends=sorted(new.xy(e) for e in add if e.name=='underground-belt')
    assert len(ends)==8 and len({new.xy(e) for e in new.entities.values()})==len(new.entities)
    assert [new.xy(e) for e in new.entities.values() if e.name=='long-handed-inserter']==[(-15,20)]
    print(len(add),'routed, four tunnels',ends,flush=True)
    interrupt(d,t,new,ends+[(-26,32),(-15,25),(-10,23),(-15,20)])
    if save:write_layout(new,'kw_underdrive.fkp',catalog=Catalog.load())
    built=read_layout('kw_underdrive.fkp')
    assert signatures(built)==signatures(new)
    return built


def fixture(l):
    extra=[]
    def put(n,x,y,d=0,attrs=()):
        extra.append(l.entity('lab/s'+str(len(extra)),n,x,y,d,attrs))
    for x,y in [(-53,41),(-44,42),(-38,42),(-28,35),(-8,22),(-14,20),(-12,18),
                (-44,13),(-44,17),(-38,13),(-38,17),(-32,13),(-32,17),
                (-26,13),(-26,17),(-20,13),(-20,17),(-14,13),(-14,17),
                (-45,20),(-11,13)]:
        put('small-electric-pole',x,y)
    put('steel-chest',-54,45)
    put('fast-inserter',-54,44,8)
    for y in (43,42,41):put('transport-belt',-54,y,0)
    put('inserter',-54,40,8)
    put('steel-chest',-54,39)
    put('steel-chest',-46,19)
    put('fast-inserter',-45,19,12)
    for x in range(-44,-14):put('transport-belt',x,19,4)
    for x in range(-43,-13):put('transport-belt',x,12,4)
    put('fast-inserter',-13,12,12)
    put('steel-chest',-12,12)
    # The standing gear bench and the last turn onto the mixed belt.
    put('assembling-machine-1',-10,20,0,{'recipe':'iron-gear-wheel'})
    put('inserter',-12,20,4)
    for y in (20,19):put('transport-belt',-13,y,0)
    for x in range(-13,-44,-1):put('transport-belt',x,18,12)
    for x in range(-43,-15,3):
        put('assembling-machine-2' if x<-31 else 'assembling-machine-1',x,15,0,{'recipe':'engine-unit'})
        put('inserter',x,13,8)
        put('inserter',x,17,8)
        put('long-handed-inserter',x+1,17,8)
    out=l.with_entities(add=extra)
    cat=Catalog.load()
    cells=Counter(p for e in out.entities.values() for p in out.cells(cat,e))
    assert max(cells.values())==1,[p for p,n in cells.items() if n>1]
    return out


def lab(l):
    with Oracle(name='kw-crank',research='none') as o:
        p=o.paste(fixture(l))
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(body):return o._send("local s=game.get_surface('oracle')\n"+body)
        send("""
        s.find_entity('steel-chest',{-53.5,45.5}).insert{name='iron-plate',count=2400}
        s.find_entity('steel-chest',{-45.5,19.5}).insert{name='steel-plate',count=800}""")
        for m in (3,6,9,12):
            o.advance(10800)
            r=json.loads(send("""
            local a={iron=0,pipe=0,cog=0,engines=0,stored=0}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
                local k=({['iron-gear-wheel']='cog',['pipe']='pipe',['engine-unit']='engines'})[e.get_recipe().name]
                a[k]=a[k]+e.products_finished
            end
            a.iron=s.find_entity('steel-chest',{-53.5,39.5}).get_item_count('iron-plate')
            a.stored=s.find_entity('steel-chest',{-11.5,12.5}).get_item_count('engine-unit')
            rcon.print(helpers.table_to_json(a))"""))
            print(m,r,flush=True)
            if m==6:start=r
        assert min(r.values())>0 and r['stored']-start['stored']>=48,r
        print('Engines per minute, last six minutes',(r['stored']-start['stored'])/6)


if __name__=='__main__':
    l=extension('--build' in sys.argv)
    print(len(l.entities),'placements, twelve deliberate breaks detected')
    if '--lab' in sys.argv:lab(l)
