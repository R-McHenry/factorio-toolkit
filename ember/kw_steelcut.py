"""Feed the two halves of the steel row in parallel with a live bypass.

The prepared branch is empty until the last of three turns. The original
belt stays open while the splitter and one underground pair are in flight.
"""
import json, sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from fk.api import Catalog, Oracle, force, read_layout, write_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt

TURNS={(-42,55):0,(-41,62):0,(-39,62):8}
EXISTING={(-38,62):12,(-39,62):12,(-41,62):12,(-42,62):12,
          (-43,55):4,(-42,55):4,(-41,55):4}


def project(build=False):
    force(research='none')
    cat=Catalog.load()
    d,t,l=compiled('steelcut')
    interrupt(d,t,l,[(-40,63),(-41,63),(-41,64),(-42,63),(-41,61),(-41,56),(-42,55)])
    old={l.xy(e):l.dir(e) or 0 for k,e in l.entities.items() if k.startswith('cut/old/')}
    assert old==EXISTING|TURNS,old
    new=l.with_entities(remove=[k for k in l.entities if k.startswith('cut/old/')])
    name='kw_steelcut'
    new=replace(new,name=name)
    if build:write_layout(new,name+'.fkp',catalog=cat)
    assert signatures(read_layout(name+'.fkp'))==signatures(new)
    assert Counter(e.name for e in new.entities.values())=={
        'transport-belt':5,'splitter':1,'underground-belt':2}
    print(len(new.entities),'new sites, 3 turns,',len(d.nets),'nets, 7 cuts',flush=True)
    return l


def fixture(l):
    # Use the actual steel row, both steel branches and their coal pickup.
    # The west input loops back over the ore line. Two more ore users per
    # side simulate the competing starter furnaces on the south edge.
    bank=read_layout('kw_scholar_steel.fkp')
    extra=[]
    def put(n,x,y,d=0,attrs=()):
        extra.append(l.entity('fixture/e'+str(len(extra)),n,x,y,d,attrs))
    for e in bank.entities.values():put(e.name,*bank.xy(e),bank.dir(e) or 0,e.attrs)
    def belt(x,y,d):put('transport-belt',x,y,d)
    for x in range(-37,-31):belt(x,62,12)
    belt(-40,62,12)
    for x in range(-43,-51,-1):belt(x,62,12)
    for y in range(62,55,-1):belt(-51,y,0)
    for x in range(-51,-43):belt(x,55,4)
    for x in range(-40,-30):belt(x,55,4)
    for x in (-48,-46,-40,-38):
        put('inserter',x,56,0)
        put('stone-furnace',x,58)
        put('small-electric-pole',x+1,56)
    for x in (-33,-35,-37):
        put('steel-chest',x,64)
        put('fast-inserter',x,63,8)
    put('steel-chest',-33,60)
    put('inserter',-33,61,0)
    for x in (-34,-36):put('small-electric-pole',x,61)
    # Collect steel at the two planned handoffs.
    put('steel-chest',-30,42)
    put('fast-inserter',-30,43,8)
    put('small-electric-pole',-31,43)
    put('steel-chest',-23,56)
    put('fast-inserter',-24,56,12)
    put('small-electric-pole',-24,57)
    out=l.with_entities(add=extra)
    cat=Catalog.load()
    cells=Counter(p for e in out.entities.values() for p in out.cells(cat,e))
    assert max(cells.values())==1,[p for p,n in cells.items() if n>1]
    return out


def lab(l):
    with Oracle(name='kw-steelcut',research='none') as o:
        p=o.paste(fixture(l))
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(body):return o._send("local s=game.get_surface('oracle')\n"+body)
        send("""
        for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
            if e.position.y>=60 then
                local item=e.position.y>=64 and 'iron-ore' or 'coal'
                assert(e.insert{name=item,count=1400}==1400)
            end
        end""")
        for m in (2,4,6,8,10):
            o.advance(7200)
            row=json.loads(send("""
            local r={west=0,east=0,least=9999,engines=0,shops=0}
            for _,e in pairs(s.find_entities_filtered{name='stone-furnace'}) do
                if e.position.y<50 then
                    local k=e.position.x< -41 and 'west' or 'east'
                    r[k]=r[k]+e.products_finished
                    r.least=math.min(r.least,e.products_finished)
                end
            end
            for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
                if e.position.y<60 then
                    r[e.position.y<50 and 'engines' or 'shops']=e.get_item_count('steel-plate')
                end
            end
            rcon.print(helpers.table_to_json(r))"""))
            print('Minute',m,row,flush=True)
            if m==6:base=row
        assert min(row.values())>0 and row['west']+row['east']>=105,row
        rate=(row['west']+row['east']-base['west']-base['east'])/4
        print('Steel per minute in minutes 7 to 10',rate)
        assert rate>=24


if __name__=='__main__':
    l=project('--build' in sys.argv)
    if '--lab' in sys.argv:lab(l)
