"""Compile the two FK connections against the actual long-arm press and shared mall.
Release the new press, reserve and hands together, preserving the original orders.
"""
from collections import Counter
import json
import sys

from fk.api import Catalog, Effort, Options, Oracle, Scoped, force, read_layout, read_reading, route, write_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt

def build(save=False):
    force(research='none')
    cat=Catalog.load()
    seed=read_reading('history90_layout.json').layout
    occupied={p for e in seed.entities.values() for p in seed.cells(cat,e)}
    d,t,l=compiled('clockwork')
    blocked=frozenset(p for p in occupied if -6<=p[0]<=6 and 0<=p[1]<=10)
    options=Options(keep_off=blocked,work=4000,effort=Scoped(Effort(ground=True,inserters=('inserter',))))
    view=route(d,l,t,options=options).layout
    hands={view.xy(e) for k,e in view.entities.items() if k not in l.entities and e.name=='inserter'}
    assert hands=={(2,5),(4,7)},hands
    interrupt(d,t,view,[*hands,(0,8)])
    first=sum((signatures(read_layout(n+'.fkp')) for n in ('kw_cases_core','kw_longs')),Counter())
    remove=[k for k in view.entities if k.startswith(('arms/starter/','arms/store/'))]
    stamp=view.with_entities(remove=remove)
    assert signatures(stamp)+first==signatures(view)
    assert len(stamp.entities)==4
    if save:write_layout(stamp,'kw_clockwork.fkp',catalog=cat)
    assert signatures(read_layout('kw_clockwork.fkp'))==signatures(stamp)
    # Keep the quick arm line on its original FK net. Move it to the
    # first open site south of the science belt under the existing pole.
    fast=read_layout('sb_fast.fkp')
    cells=[(x+1,y+7) for e in fast.entities.values() for x,y in fast.cells(cat,e)]
    cells.extend(p for e in view.entities.values() for p in view.cells(cat,e))
    assert len(cells)==len(set(cells)) and not occupied.intersection(cells),occupied.intersection(cells)
    print('Both gear hands routed around the standing mall. Long and fast arm footprints clear.',flush=True)
    return view,fast,seed

def lab(view,fast,seed):
    extra=[]
    def put(n,x,y,d=0,a=()):
        extra.append(view.entity('lab/s'+str(len(extra)),n,x,y,d,a))
    for e in fast.entities.values():
        x,y=fast.xy(e)
        put(e.name,x+1,y+7,fast.dir(e) or 0,e.attrs)
    for e in seed.entities.values():
        x,y=seed.xy(e)
        if 'electric-pole' in e.name and -8<=x<=12 and -3<=y<=16:
            put(e.name,x,y)
    with Oracle(name='kw-clockwork',research='none') as o:
        p=o.paste(view.with_entities(add=extra))
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(code):return o._send("local s=game.get_surface('oracle')\n"+code)
        send("""
        local function feed(x,y,n,c)
          local e=s.find_entity('assembling-machine-1',{x+0.5,y+0.5})
          assert(e.insert{name=n,count=c}==c,n..' into '..x..','..y)
        end
        feed(0,6,'inserter',40)
        feed(0,6,'iron-plate',80)
        feed(4,5,'iron-plate',100)
        feed(5,12,'inserter',20)
        feed(5,12,'iron-plate',40)
        feed(5,12,'electronic-circuit',40)
        """)
        for minute in (2,4):
            if minute==4:
                send("s.find_entity('assembling-machine-1',{4.5,5.5}).insert{name='iron-plate',count=100}")
                send("s.find_entity('assembling-machine-1',{0.5,6.5}).insert{name='inserter',count=40}")
            o.advance(7200)
            counts=json.loads(send("""
            local function count(x,y,n)
              return s.find_entities_filtered{position={x+0.5,y+0.5}}[1].get_item_count(n)
            end
            rcon.print(helpers.table_to_json{
              long=count(0,9,'long-handed-inserter'),gears=count(4,8,'iron-gear-wheel'),
              fast=count(5,15,'fast-inserter')})"""))
            print(minute,counts,flush=True)
        assert counts['long']>=35 and counts['gears']>=20 and counts['fast']==20

if __name__=='__main__':
    result=build('--build' in sys.argv)
    if '--lab' in sys.argv:lab(*result)
