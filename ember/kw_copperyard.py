"""Check the shared copper belt and the roboport press against the actual orders.

python -B kw_copperyard.py --lab
The supplied bench drives the mixed belt before the bend and collects from
both outlets. The drills and their external trunks are checked in kw_cured.py.
"""
from collections import Counter
import json, sys
from fk.api import Catalog, Oracle, force, judge, read_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt


def verify():
    force(research='none')
    fixtures = {
        'portworks': (['kw_portworks'], [(-13,54),(-14,56),(-20,54),(-18,53),(-15,55)]),
        'cured': (['kw_cured'], [(-58,23),(-37,38),(-56,2),(-67,-3)]),
        'copperyard': (['forge2west','kw_cured'],
                       [(-74,6),(-74,7),(-74,8),(-66,2),(-62,2),(-69,-3),
                        (-55,-13),(-48,-28),(-72,6),(-58,23),(-37,38)])
    }
    for name,(orders,cuts) in fixtures.items():
        d,t,l=compiled(name)
        assert signatures(l)==sum((signatures(read_layout(s+'.fkp')) for s in orders),Counter())
        interrupt(d,t,l,cuts)
        print(name,len(l.entities),'sites',len(d.nets),'nets',len(cuts),'cuts detected',flush=True)
        if name=='copperyard':
            v=judge(d,l,t)
            assert v.of('yard/ore').got>=4.375 and v.of('yard/north').got>=2.8125
            yard=l.with_entities(remove=[k for k in l.entities if k.startswith('infill/')])
    return yard


def supplied(yard):
    add=[]
    def put(name,x,y,d=0):
        add.append(yard.entity('fixture/'+str(len(add)),name,x,y,d,()))
    for x in range(-72,-65):
        put('transport-belt',x,12,12)
    for x in (-72,-70,-68):
        put('steel-chest',x,10)
        put('fast-inserter',x,11)
    put('steel-chest',-70,14)
    put('inserter',-70,13,8)
    put('small-electric-pole',-70,15)
    for x in (-71,-67):
        put('small-electric-pole',x,11)
    for x in range(-72,-63,2):
        put('steel-chest',x,7)
    for x in range(-46,-42):
        put('transport-belt',x,-28,4)
        put('fast-inserter',x,-27)
        put('steel-chest',x,-26)
    put('small-electric-pole',-45,-25)
    result=yard.with_entities(add=add)
    cat=Catalog.load()
    assert max(Counter(p for e in result.entities.values() for p in result.cells(cat,e)).values())==1
    return result


def lab(yard):
    with Oracle(name='kw-copperyard',research='none') as o:
        p=o.paste(supplied(yard))
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(body):
            return o._send("local s=game.get_surface('oracle')\n"+body)
        send("""
        for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
            if e.position.y>10 then
                local item=e.position.y>13 and 'coal' or 'copper-ore'
                assert(e.insert{name=item,count=1000}==1000)
            end
        end""")
        for minute in range(1,5):
            o.advance(3600)
            row=json.loads(send("""
            local a={north=0,south=0,ovens=0,least=999}
            for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
                local dest=e.position.y<0 and 'north' or 'south'
                a[dest]=a[dest]+e.remove_item{name='copper-plate',count=500}
            end
            for _,e in pairs(s.find_entities_filtered{name='stone-furnace'}) do
                a.ovens=a.ovens+1
                a.least=math.min(a.least,e.products_finished)
            end
            rcon.print(helpers.table_to_json(a))"""))
            print('Minute',minute,row,flush=True)
            if minute>=3:
                assert row['ovens']==14 and row['least']>0 and row['north']>=158 and row['south']>=88,row


if __name__=='__main__':
    yard=verify()
    if '--lab' in sys.argv:lab(yard)
