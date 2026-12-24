"""Route the local gear transfer, then run on the actual machine shop's plate bend."""
from collections import Counter
import json
from unittest.mock import patch
import sys

from fk.api import Catalog, Effort, Options, Oracle, Scoped, force, read_layout, route, write_layout
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt

def build(save=False):
    force(research='none')
    d,t,l=compiled('rigshop')
    options=Options(work=1500,effort=Scoped(Effort(ground=True,inserters=('inserter',))))
    routed=route(d,l,t,options=options).layout
    additions=[e for k,e in routed.entities.items() if k not in l.entities]
    assert len(additions)==1 and additions[0].name=='inserter'
    assert len(d.nets)==6
    interrupt(d,t,routed,[routed.xy(additions[0]),(-79,43),(-83,43),(-75,33)])
    if save:write_layout(routed,'kw_rigshop.fkp',catalog=Catalog.load())
    built=read_layout('kw_rigshop.fkp')
    assert signatures(built)==signatures(routed)
    assert len(built.entities)==18
    print('Six nets. Direct gear hand routed at',routed.xy(additions[0]),flush=True)
    return built

def fixture(l):
    extra=[]
    def put(n,x,y,d=0):
        extra.append(l.entity('lab/s'+str(len(extra)),n,x,y,d))
    # Copy exactly the turning section that supplies all six iron arms.
    shop=read_layout('kw_machinefeed.fkp')
    belt={shop.xy(e):shop.dir(e) or 0 for e in shop.entities.values() if e.name=='transport-belt'}
    for x,y in [(-78,y) for y in range(38,46)]+[(x,38) for x in range(-77,-73)]:
        assert belt[x,y]==(4 if y==38 else 0)
        put('transport-belt',x,y,belt[x,y])
    # The output hands use the local network to cap both stocks.
    put('roboport',-88,39)
    put('small-electric-pole',-85,39)
    put('steel-chest',-78,47)
    put('fast-inserter',-78,46,8)
    put('small-electric-pole',-76,46)
    put('small-electric-pole',-76,42)
    view=l.with_entities(add=extra)
    cat=Catalog.load()
    occ=Counter(p for e in view.entities.values() for p in view.cells(cat,e))
    assert max(occ.values())==1
    return view

def lab(l):
    with Oracle(name='kw-rigshop',research='none') as o:
        # Keep the actual yellow chests so the output conditions see stock.
        with patch('fk.oracle.oracle.LOGISTIC_CHESTS',frozenset()):
            p=o.paste(fixture(l))
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(code):return o._send("local s=game.get_surface('oracle')\n"+code)
        send("""
        s.find_entity('steel-chest',{-77.5,47.5}).insert{name='iron-plate',count=2400}
        s.find_entity('assembling-machine-1',{-80.5,43.5}).insert{name='electronic-circuit',count=96}""")
        for minute in (2,4,6):
            o.advance(7200)
            totals=json.loads(send("""
            local a={drills=0,spares=0}
            for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
              a[e.position.x..','..e.position.y]={e.products_finished,e.status}
            end
            for _,pos in pairs{{-83.5,43.5},{-74.5,32.5}} do
              local e=s.find_entities_filtered{position=pos}[1]
              a[tostring(pos[1])]=e.name
              a.drills=a.drills+e.get_item_count('electric-mining-drill')
              a.spares=a.spares+e.get_item_count('iron-gear-wheel')
            end
            rcon.print(helpers.table_to_json(a))"""))
            print(minute,totals,flush=True)
        assert totals['-83.5']==totals['-74.5']=='storage-chest'
        assert 24<=totals['drills']<=25 and 120<=totals['spares']<=121

if __name__=='__main__':
    built=build('--build' in sys.argv)
    if '--lab' in sys.argv:lab(built)
