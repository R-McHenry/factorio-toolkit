"""Route the starter centrifuge shop, issue it before mining and test six deliveries.

python -B kw_die.py --build --lab
The shared iron belt belongs to redSpur. The tools order sets the press
recipe after the first uranium mining trigger. The gear and concrete benches
can already work while mining is being built.
"""
from dataclasses import replace
import json, sys

from fk.api import (Catalog, Effort, Options, Oracle, Scoped, asks, elaborate,
                    force, judge, read_layout, read_reading, route, standing_layout, write_layout)
from fk.circuits.copper import wires_of
from kw_firstshift import signatures, joins
from kw_nets_test import interrupt


def routed():
    d=elaborate('kw_die.fk')
    base=standing_layout(d)
    t=asks(d)
    opts=Options(keep_off=frozenset((i,-36) for i in range(-22,-9)),work=5500,
                 effort=Scoped(Effort(inserters=('inserter','long-handed-inserter'),ground=True)))
    r=route(d,base,t,options=opts)
    assert not [f for f in r.findings if not f.warning],r.findings
    return d,t,r.layout


def issue(build=False):
    force(research='none')
    cat=Catalog.load()
    d,t,l=routed()
    hands=[l.xy(e) for e in l.entities.values() if 'inserter' in e.name]
    assert len(hands)==5 and len(d.nets)==6
    interrupt(d,t,l,hands+[(-11,-38)])
    v=judge(d,l,t)
    assert v.of('shop/tools').got>=.006
    starter=read_reading('history90_layout.json').layout
    assert any(starter.xy(e)==(-11,-36) and e.name=='pipe' for e in starter.entities.values())
    spur=read_layout('kw_redstock_iron.fkp')
    assert any(spur.xy(e)==(-19,-35) and e.name=='small-electric-pole' for e in spur.entities.values())
    shared=[k for k,e in l.entities.items() if l.xy(e)[1]==-35]
    borrowed=l.with_entities(remove=set(l.entities)-set(shared))
    assert len(shared)==3 and not signatures(borrowed)-signatures(spur)
    # Keep the router's choices. Only the temporary recipe and the three
    # tiles already in redSpur differ between the design and this order.
    def bench(e):
        active=l.xy(e)!=(-17,-40)
        return l.entity(e.key,e.name,*l.xy(e),l.dir(e),tuple(
            (k,v) for k,v in e.attrs if k!='recipe' or active))
    shop=l.with_entities(remove=list(l.entities))
    shop=replace(shop.with_entities(add=[bench(e) for k,e in l.entities.items() if k not in shared]),
                 name='kw_die')
    shop=replace(shop,wires=tuple(wires_of(shop,cat)))
    assert len(shop.wires)==2
    occupied={p for layout in (starter,spur) for e in layout.entities.values()
              for p in layout.cells(cat,e)}
    assert not occupied.intersection(p for e in shop.entities.values() for p in shop.cells(cat,e))
    dest='kw_die.fkp'
    if build:write_layout(shop,dest,catalog=cat)
    actual=read_layout(dest)
    assert signatures(shop)==signatures(actual) and joins(actual)==joins(shop)
    print(len(actual.entities),'new sites. All six FK nets checked, each physical cut detected.',flush=True)
    # Run the entire upstream order, including both existing long transfers.
    return actual.with_entities(add=[actual.entity('spur/'+str(i),e.name,*spur.xy(e),spur.dir(e),e.attrs)
                                     for i,e in enumerate(spur.entities.values())])


def lab(site):
    # Feed plates at redSpur's west edge. Keep the circuit outlet under
    # continuous demand as the gear pickup taps the same iron stream.
    fixtures=[site.entity('test/'+str(i),name,x,y,heading,()) for i,(name,x,y,heading) in enumerate([
        ('steel-chest',-35,-26,0),('fast-inserter',-34,-26,12),
        ('small-electric-pole',-34,-27,0),('fast-inserter',-6,-30,0),
        ('steel-chest',-6,-29,0),('small-electric-pole',-7,-32,0)])]
    with Oracle(name='kw-die',research='none') as o:
        paste=o.paste(site.with_entities(add=fixtures))
        print('Revived',paste.revived,'dark',paste.dark,flush=True)
        def send(body):
            return o._send("""local s=game.get_surface('oracle')
            local mix=s.find_entity('assembling-machine-2',{-10.5,-39.5})
            local press=s.find_entity('assembling-machine-2',{-16.5,-39.5})
            local cog=s.find_entity('assembling-machine-1',{-20.5,-39.5})
            local box=s.find_entity('steel-chest',{-16.5,-42.5})
            """+body)
        send("""local src=s.create_entity{name='infinity-pipe',position={-10.5,-35.5},force=game.forces.oracle}
        src.set_infinity_pipe_filter{name='water',percentage=1,mode='at-least'}
        assert(not press.get_recipe())
        assert(s.find_entity('steel-chest',{-34.5,-25.5}).insert{name='iron-plate',count=4000}==4000)
        """)
        stock={'iron-ore':60,'stone-brick':300,'steel-plate':300,'advanced-circuit':600}
        previous=0
        for minute in range(26):
            if minute==3:
                send("press.set_recipe('centrifuge')")
            row=json.loads(send("""
            local q={mixes=mix.products_finished,gears=cog.products_finished,
                     downstream=s.find_entity('steel-chest',{-5.5,-28.5}).get_item_count('iron-plate'),
                     count=box.get_item_count('centrifuge'),done=press.products_finished}
            local stock=helpers.json_to_table([["""+json.dumps(stock)+"""]])
            for item,count in pairs(stock) do
                local concrete=(item=='iron-ore' or item=='stone-brick')
                local e=concrete and mix or press
                local quota={['iron-ore']=q.mixes>=20 and 60 or 50,
                             ['stone-brick']=100*(1+math.floor(q.mixes/20)),
                             ['steel-plate']=50*(q.done+1),['advanced-circuit']=100*(q.done+1)}
                local total={['iron-ore']=60,['stone-brick']=300,['steel-plate']=300,['advanced-circuit']=600}
                local due=math.min(total[item],quota[item])-(total[item]-count)
                if e.get_recipe() and due>0 then
                    q[item]=e.insert{name=item,count=due}
                    assert(q[item]==due)
                end
            end
            rcon.print(helpers.table_to_json(q))
            """))
            for i in stock:stock[i]-=row.get(i,0)
            if minute%5==0 or previous!=row['count']:
                print('Minute',minute,'mixes',row['mixes'],'gears',row['gears'],'shipped',row['count'],'downstream',row['downstream'],flush=True)
            previous=row['count']
            if minute==3:assert row['mixes']>0 and not row['done']
            if row['count']==6:break
            o.advance(3600)
        assert not any(stock.values()) and row['mixes']==60 and row['gears']>=600
        assert row['count']==row['done']==6,(row,stock)
        assert row['downstream']>=(minute-1)*60,row
        print('Six centrifuges in the output chest by minute',minute)


if __name__=='__main__':
    shop=issue('--build' in sys.argv)
    if '--lab' in sys.argv:lab(shop)
