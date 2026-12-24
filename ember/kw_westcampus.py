"""Load the mine once for iron, pipes and science. Test simultaneous output.

The iron ore comes only from the twenty drills. Use the campaign coal
hopper, copper inlet and output connections. There is no plate injection.
"""
from collections import Counter
import json
from fk.api import Catalog, Oracle, force, read_layout
from kw_westmill_test import fixture
from kw_westresearch import trial
from kw_wellpipe import PORT as PORT_SITE


def campus():
    site=fixture()
    # Test the larger hopper arm when both consumers draw from it.
    from dataclasses import replace
    base=next(k for k,e in site.entities.items() if site.xy(e)==(-78,51))
    assert site.entities[base].name=='inserter'
    site=replace(site,entities={**site.entities,base:replace(site.entities[base],name='fast-inserter')})
    extra=[]
    for n in ('wellpipe','westresearch'):
        part=read_layout('kw_'+n+'.fkp')
        for k,e in part.entities.items():
            extra.append(site.entity(n+'/'+k,e.name,*part.xy(e),part.dir(e) or 0,e.attrs))
    # The research fixture supplies its own iron ore and fuel in isolation.
    # Keep just the copper side here. Both iron consumers share the pit.
    copper,_=trial(part)
    for k,e in copper.entities.items():
        if k.startswith('feed/') and copper.xy(e)[1]<20:
            extra.append(site.entity('ore/'+k,e.name,*copper.xy(e),copper.dir(e) or 0,e.attrs))
    extra.append(site.entity('orders/port','roboport',*PORT_SITE,0,()))
    all_sites=site.with_entities(add=extra)
    cat=Catalog.load()
    pads=Counter(p for e in all_sites.entities.values() for p in all_sites.cells(cat,e))
    assert max(pads.values())==1,[p for p,n in pads.items() if n>1]
    counts=Counter(e.name for e in all_sites.entities.values())
    assert counts['electric-mining-drill']==20 and counts['stone-furnace']==56,counts
    return all_sites


def lab():
    force(research='none')
    site=campus()
    with Oracle(name='kw-westcampus',research='none') as o:
        stamp=o.paste(site)
        print('Revived',stamp.revived,'dark',stamp.dark,flush=True)
        def send(body):return o._send("local s=game.get_surface('oracle') "+body)
        send("""
        local old=s.find_entity('steel-chest',{-110.5,70.5})
        local chest={name='storage-chest',position=old.position,force=old.force}
        old.destroy()
        assert(s.create_entity(chest))
        for _,a in pairs{{9,'copper-ore',2250},{15,'coal',1000}} do
          local b=assert(s.find_entity('steel-chest',{-64.5,a[1]+.5}))
          assert(b.insert{name=a[2],count=a[3]}==a[3])
        end
        rcon.print('ready')
        """)
        results={}
        for minute in range(1,26):
            send("""s.find_entity('iron-chest',{-77.5,50.5}).insert{name='coal',count=200}""")
            o.advance(3600)
            if minute%5:continue
            row=json.loads(send("""
              local t={plates=0,ends=0,red=0,green=0,smelted=0,empty=0}
              for _,e in pairs(s.find_entities_filtered{type={'container','logistic-container'}}) do
                t.plates=t.plates+e.get_item_count('iron-plate')
                t.red=t.red+e.get_item_count('automation-science-pack')
                t.green=t.green+e.get_item_count('logistic-science-pack')
                t.ends=t.ends+e.get_item_count('pipe-to-ground')
              end
              for _,e in pairs(s.find_entities_filtered{type='furnace'}) do
                if e.position.y>18 then t.smelted=t.smelted+e.products_finished end
                if e.status==defines.entity_status.no_fuel then t.empty=t.empty+1 end
              end
              rcon.print(helpers.table_to_json(t))
            """))
            results[minute]=row
            print(minute,row,flush=True)
        rates={k:(results[20][k]-results[10][k])/10 for k in ('red','green','plates','smelted')}
        print('Per minute from 10 to 20',rates)
        assert min(rates['red'],rates['green'])>=20,rates
        assert row['ends']>=180 and row['plates']>=4000,row


if __name__=='__main__':
    lab()
