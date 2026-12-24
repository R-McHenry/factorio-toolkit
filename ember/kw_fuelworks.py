"""Issue the two uranium orders and test both sides of the research delay.

PYTHONPATH=C:/fk python -B kw_fuelworks.py --build --lab
The private lab uses the surveyed ore amounts, an acid source at the
campaign pump intake and one stack of iron at the fuel press.
"""
from collections import Counter
from pathlib import Path
import json, sys

from fk.api import Catalog, Oracle, force, read_layout
from fk.terrain.file import Terrain
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt
from kw_westbelts import compile_site


def factory(build=False):
    force(research='none')
    cat=Catalog.load()
    d,t,l=compiled('fuelworks')
    # The end buffer belongs to the separator order. Nothing in the later
    # order has to stand for the bank to empty all six machines.
    bank=compile_site(cat,build,'kw_fuelbank')
    outlet=compile_site(cat,build,'kw_fuelout')
    mine=read_layout('kw_leach_mine.fkp')
    pressure=read_layout('kw_leach_line.fkp')
    assert signatures(l)==sum(map(signatures,(mine,pressure,bank,outlet)),Counter())
    interrupt(*compiled('fuelbank'),[(441,65),(421,64),(429,60),(432,59),(442,59)])
    interrupt(*compiled('fuelout'),[(443,54),(443,58)])
    interrupt(d,t,l,[(274,69),(417,101),(441,66),(429,64),(421,60),
                     (441,59),(442,59),(443,58),(443,54)])
    print(len(l.entities),'sites. Two extraction orders and two production orders.',
          len(d.nets),'joint nets, 16 cuts.',flush=True)
    return l


def terrain():
    survey=None
    with Path('../.game/ember/plays/kw_switch124.jsonl').open('rb') as f:
        for line in f:
            if b'kw_range.lua' in line and b'hostiles' in line:
                survey=json.loads(json.loads(line)['changed']['lines'][0])
    ore={(x,y):n for x,y,n in survey['ore']}
    assert ore
    return Terrain('nauvis',(270,50,470,135),{}, {'uranium-ore':ore})


def support(l):
    extra=[]
    for stem in ('kw_ridgeway','kw_ore_service'):
        field=read_layout(stem+'.fkp')
        for e in field.entities.values():
            p=field.xy(e)
            if e.name=='small-electric-pole' and (p[0]>=411 or p==(272,70)):
                extra.append(l.entity('grid/g'+str(len(extra)),e.name,*p,0,e.attrs))
    return l.with_entities(add=extra)


def lab(layout):
    ground=terrain()
    with Oracle(name='kw-fuelworks',research=['uranium-mining','uranium-processing']) as o:
        p=o.paste(support(layout),terrain=ground)
        print('Revived',p.revived,'dark',p.dark,'ore tiles',len(p.ground),flush=True)
        def send(body):
            return o._send("""local s=game.get_surface('oracle')
            local function find(name,x,y)
                return assert(s.find_entity(name,{x+0.5,y+0.5}),name)
            end
            local stock=find('steel-chest',443,59)
            local press=find('assembling-machine-2',443,56)
            local cells=find('steel-chest',443,53)
            """+body)
        send("""press.set_recipe(nil)
            local src=assert(s.create_entity{name='infinity-pipe',position={273.5,69.5},force=game.forces.oracle})
            src.set_infinity_pipe_filter{name='sulfuric-acid',percentage=1,mode='at-least'}""")
        previous=0
        for m in (2,6,10,14,18,24,30,36):
            o.advance((m-previous)*3600)
            previous=m
            row=json.loads(send("""
            local n=0
            for _,e in pairs(s.find_entities_filtered{name='electric-mining-drill'}) do
                if e.status==defines.entity_status.working or e.mining_progress>0 then n=n+1 end
            end
            local done,least=0,999999
            for _,e in pairs(s.find_entities_filtered{name='centrifuge'}) do
                done=done+e.products_finished
                least=math.min(least,e.products_finished)
            end
            rcon.print(helpers.table_to_json{drills=n,done=done,slowest=least,
                rare=stock.get_item_count('uranium-235'),common=stock.get_item_count('uranium-238'),
                fuel=cells.get_item_count('uranium-fuel-cell')})
            """))
            print('Minute',m,row,flush=True)
            if m==6:
                assert row['done']>=85 and row['slowest']>0 and row['common']>65 and row['fuel']==0,row
                send("""press.set_recipe('uranium-fuel-cell')
                     assert(press.insert{name='iron-plate',count=100}==100)""")
            if m>=14 and row['fuel']>=20:break
        assert row['fuel']>=10 and row['done']>=18*m and row['slowest']>0,row


if __name__=='__main__':
    plant=factory('--build' in sys.argv)
    if '--lab' in sys.argv:lab(plant)
