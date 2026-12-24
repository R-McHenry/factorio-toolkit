"""An extra plate feed for the underground-pipe machine. Run --build and --lab.

Use the upstream iron left over after making pipe and green circuits.
The input machine already belongs to the oil shop. Only place FK's new route.
"""
from dataclasses import replace
import json
import sys

from fk.api import (Catalog, Effort, Options, Oracle, Scoped, asks, elaborate, force,
                    judge, read_layout, route, standing_layout, write_layout)
from fk.design.source import load
from fk.judge import carriers, lanes
from fk.layout.text import dumps

X,Y = 179,82
NAME = 'kw_pipe_iron'


def placed(shop,path):
    return shop.with_entities(add=[
        shop.entity('spur/'+k,e.name,X+path.xy(e)[0],Y+path.xy(e)[1],path.dir(e),
                    tuple((a,b) for a,b in e.attrs if a!='net'))
        for k,e in path.entities.items()])


def check(build):
    force(research='none')
    cat=Catalog.load()
    shop=read_layout('kw_stores_oil.fkp')
    bus=read_layout('sb_oil_bus.fkp')
    used={(x-X,y-Y) for l in (shop,bus) for e in l.entities.values()
          for x,y in l.cells(cat,e) if X<=x<=X+12 and Y<=y<=Y+16}
    # Keep the ends of the circuit and pipe belts clear. The belt at
    # 189,90 takes finished underground pipes, so protect its intake too.
    used.update((x-X,y-Y) for x,y in [(185,91),(186,95),(188,90)])
    d=elaborate(load(NAME+'.fk'),module='PipeIron')
    t=asks(d)
    base=standing_layout(d)
    opts=Options(keep_off=frozenset(used),work=6000,
                 effort=Scoped(Effort(inserters=('inserter',),ground=True)))
    result=route(d,base,t,options=opts)
    j=judge(d,result.layout,t)
    assert j.verdict.complete and j.of('plates').got>=0.6
    assert not [f for f in (*d.findings,*t.findings,*result.findings,*j.findings) if not f.warning]
    path=replace(result.layout.with_entities(remove=base.entities),name=NAME,insts={})
    assert path.entities and all(k.startswith('~plates/') for k in path.entities)
    assert not used.intersection(q for e in path.entities.values() for q in path.cells(cat,e))
    dest=next(e for e in shop.entities.values() if shop.xy(e)==(189,93))
    assert dict(dest.attrs)['recipe']=='pipe-to-ground'
    poles=[shop.xy(e) for e in shop.entities.values() if e.name=='small-electric-pole']
    for e in path.entities.values():
        if 'inserter' in e.name:
            x,y=path.xy(e)
            assert min(max(abs(x+X-a),abs(y+Y-b)) for a,b in poles)<=2
    f=NAME+'.fkp'
    if build:
        write_layout(path,f,catalog=cat)
    assert dumps(path,cat)==dumps(read_layout(f),cat)
    site=placed(shop,path)
    at={site.xy(e):k for k,e in site.entities.items()}
    graph=lanes.build(carriers.graph(site,cat),cat)
    def walk(p):
        k=at[p]
        return lanes.reach(graph,[(k,'L'),(k,'R')])
    iron=walk((179,81))
    assert (dest.key,'') in iron and not any(k==at[189,90] for k,_ in iron)
    assert all(not any(k.startswith('spur/') for k,_ in walk(q)) for q in [(185,90),(186,94)])
    print(len(path.entities),'FK placements. Iron reaches the buried pipe machine at',j.of('plates').got,'plates/s. Output stays separate.')
    return shop,site


def trial(site):
    # Only the western plate inlet receives material. The normal eastern
    # inlet at 193,69 stays completely empty for the control and the reroute.
    with Oracle(name='kw-pipe-iron',research='none') as game:
        # Supply the logistics network needed by the output inserters' stock limits.
        hub=site.entity('labPort','roboport',201,86)
        paste=game.paste(site.with_entities(add=[hub]))
        print('Revived',paste.revived,'dark',paste.dark,flush=True)
        game._send("""local s=game.get_surface('oracle')
local f=game.forces.oracle
-- Restore the storage chest that Oracle substitutes with an ordinary chest.
local old=s.find_entity('steel-chest',{195.5,88.5})
local bin={name='storage-chest',position=old.position,force=old.force}
old.destroy()
s.create_entity(bin)
local c=s.create_entity{name='infinity-chest',position={179.5,67.5},force=f}
c.set_infinity_container_filter(1,{name='iron-plate',count=100,mode='at-least'})
local l=s.create_entity{name='loader-1x1',position={179.5,68.5},direction=8,force=f}
l.loader_type='output'
l.direction=8
rcon.print('fed')""")
        game.advance(60*480)
        a=json.loads(game._send("""local s=game.get_surface('oracle')
local function count(x,y)
 return s.find_entity('assembling-machine-2',{x+0.5,y+0.5}).products_finished
end
local b=s.find_entity('transport-belt',{189.5,90.5})
local iron=b.get_transport_line(1).get_item_count('iron-plate')+b.get_transport_line(2).get_item_count('iron-plate')
local c=s.find_entity('storage-chest',{195.5,88.5})
rcon.print(helpers.table_to_json{pipes=count(182,73),ends=2*count(189,93),iron=iron,
  delivered=c.get_item_count('pipe-to-ground'),plain=c.get_item_count('pipe')})"""))
        print('480 seconds',a,flush=True)
        return a


if __name__=='__main__':
    before,after=check('--build' in sys.argv)
    if '--lab' in sys.argv:
        ref,new=trial(before),trial(after)
        assert ref['pipes']>0 and ref['ends']==0 and new['delivered']>=32 and new['iron']==0
