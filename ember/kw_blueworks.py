"""Test fifteen engine assemblers, the actual bus split and eight chemical
assemblers as a single factory. Feed plates, boards, plastic and sulfur.
Neither engines nor advanced circuits come from the lab supply chests.
"""
from collections import Counter
from pathlib import Path
import json
import sys

from fk.api import Catalog, Oracle, force, read_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt


def sections():
    force(research='none')
    d,t,tail=compiled('scholar_east')
    interrupt(d,t,tail,[(160,71),(164,80),(165,104),(166,108),(172,104),(171,121)])
    assert signatures(tail)==signatures(read_layout('kw_scholar_east.fkp'))
    d,t,span=compiled('enginespan')
    interrupt(d,t,span,[(174,67),(215,57),(227,58),(228,67),(229,57)])
    district=read_layout('kw_supply_industry.fkp')
    link=read_layout('sb_motor_return.fkp')
    assert not signatures(link)-signatures(span)
    assert not signatures(span)-signatures(link)-signatures(district)
    source=read_layout('sb_science.fkp')
    assert signatures(source)==signatures(read_layout('kw_bay_science.fkp'))+signatures(read_layout('kw_bay_power.fkp'))
    engines=read_layout('sb_engines.fkp')
    print('Checked engine shop, tail and pipe branch, bus and blue bay',
          len(engines.entities),len(tail.entities),len(span.entities),len(source.entities),flush=True)
    return engines,tail,span,source,district


def fixture():
    base,tail,span,bay,district=sections()
    new=[]
    hot={(168,69),(170,69),(167,71),(172,72),(173,71)}
    def put(n,x,y,d=0,attrs=()):
        new.append(base.entity('rig/s'+str(len(new)),n,x,y,d,attrs))
    def copy(l,e):
        x,y=l.xy(e)
        kind=e.name
        if (x,y) in hot:
            assert kind=='inserter'
            kind='fast-inserter'
        put(kind,x,y,l.dir(e) or 0,e.attrs)
    remove=[]
    for k,e in base.entities.items():
        if base.xy(e) in hot:
            copy(base,e)
            remove.append(k)
    for l in (tail,span,bay):
        for e in l.entities.values():copy(l,e)
    for e in district.entities.values():
        x,y=district.xy(e)
        if (x==160 and y==68) or (160<=x<=164 and y==74):copy(district,e)

    # The original bin is limited by network stock. Use its real port.
    put('roboport',175,88)
    put('small-electric-pole',176,85)
    # The splitter sends the second half of its flow to a separate bin.
    put('fast-inserter',230,57,12)
    put('steel-chest',231,57)
    put('small-electric-pole',230,56)
    feeds=[]
    def stock(x,y,item,n):
        put('steel-chest',x,y)
        feeds.append('{%d,%d,"%s",%d}'%(x,y,item,n))
    # Each arm on the iron intake can only load one side of the belt.
    for x in range(156,160):put('transport-belt',x,68,4)
    for x,d,step in [(156,0,-1),(157,8,1),(158,0,-1),(159,8,1)]:
        stock(x,68+2*step,'iron-plate',3200)
        put('fast-inserter',x,68+step,d)
    put('small-electric-pole',157,67)
    put('small-electric-pole',158,69)
    put('fast-inserter',159,74,12)
    stock(158,74,'steel-plate',2600)
    put('small-electric-pole',159,73)
    for x,item in [(214,'electronic-circuit'),(218,'copper-plate')]:
        stock(x,65,item,3400)
        put('fast-inserter',x,66,0)
        put('transport-belt',x,67,8)
        put('small-electric-pole',x+1,66)
    put('transport-belt',222,67,8)
    stock(220,67,'plastic-bar',3400)
    stock(224,67,'sulfur',1200)
    put('fast-inserter',221,67,12)
    put('fast-inserter',223,67,4)
    put('small-electric-pole',222,66)
    l=base.with_entities(remove=remove,add=new)
    cat=Catalog.load()
    cells=Counter(p for e in l.entities.values() for p in l.cells(cat,e))
    assert max(cells.values())==1,[p for p,n in cells.items() if n>1]
    return l,','.join(feeds)


def lab(l,feeds):
    with Oracle(name='kw-blueworks',research='none') as o:
        p=o.paste(l)
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(s):return o._send("local s=game.get_surface('oracle')\n"+s)
        send("""
        for _,q in ipairs{"""+feeds+"""} do
            local box=assert(s.find_entity('steel-chest',{q[1]+.5,q[2]+.5}))
            assert(box.insert{name=q[3],count=q[4]}==q[4],q[3])
        end""")
        last=0
        for m in (3,7,11,15):
            o.advance((m-last)*3600)
            last=m
            row=json.loads(send("""
            local r={regular=0,extra=0,gears=0,pipes=0,red=0,packs=0,spare=0,cold={}}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
                local recipe=e.get_recipe().name
                local k=({['iron-gear-wheel']='gears',['pipe']='pipes',['advanced-circuit']='red',
                         ['engine-unit']=e.position.y>106 and 'extra' or 'regular'})[recipe]
                if k then r[k]=r[k]+e.products_finished end
                if e.products_finished==0 then table.insert(r.cold,{e.position.x,e.position.y,e.status}) end
            end
            for _,e in pairs(s.find_entities_filtered{type={'logistic-container','container'}}) do
                r.packs=r.packs+e.get_item_count('chemical-science-pack')
                if e.position.x>230 then r.spare=r.spare+e.get_item_count('engine-unit') end
            end
            rcon.print(helpers.table_to_json(r))"""))
            print(m,row,flush=True)
            if m==7:start=row
        rates={k:(row[k]-start[k])/8 for k in ('regular','extra','red','spare','packs')}
        print('Rates per minute after warmup',rates,flush=True)
        assert not row['cold'] and rates['packs']>=28 and rates['spare']>=20,rates


if __name__=='__main__':
    l,inputs=fixture()
    if '--lab' in sys.argv:lab(l,inputs)
