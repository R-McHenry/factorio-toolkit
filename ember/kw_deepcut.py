"""Reclaim the coal-fed burner row for six electric drills. Test its actual
riser, the western fork, eight pairs and four competing furnace intakes.
Run python -B kw_deepcut.py --build --lab with PYTHONPATH=C:/fk.
"""
import json, sys
from pathlib import Path
from dataclasses import replace
from collections import Counter

from fk.api import Catalog, Oracle, force, read_layout, read_reading, write_layout
from fk.terrain.file import Terrain
from kw_firstshift import signatures
from kw_nets_test import compiled, interrupt
import kw_steelcut


def mine(build=False):
    force(research='none')
    cat=Catalog.load()
    d,t,l=compiled('deepcut')
    interrupt(d,t,l,[(-4,74),(-12,74),(-12,73),(-13,72),(-17,72),(-18,71),
                     (-17,71),(-16,71),(-16,62),(-16,69),(-17,63),(-17,62)])
    old={l.xy(e):l.dir(e) or 0 for k,e in l.entities.items() if k.startswith('pit/riser/')}
    seed=read_reading('history90_layout.json').layout
    turn={(-16,70):8}
    belts={seed.xy(e):seed.dir(e) or 0 for e in seed.entities.values() if e.name=='transport-belt'}
    coal=read_layout('kw_steelstart.fkp')
    belts.update({coal.xy(e):coal.dir(e) or 0 for e in coal.entities.values()})
    assert belts[-16,70]==12
    belts.update(turn)
    assert all(belts.get(p)==v for p,v in old.items()),[(p,v,belts.get(p)) for p,v in old.items() if belts.get(p)!=v]
    new=l.with_entities(remove=[k for k in l.entities if k.startswith('pit/riser/')])
    name='kw_deepcut'
    new=replace(new,name=name)
    if build:write_layout(new,name+'.fkp',catalog=cat)
    assert signatures(read_layout(name+'.fkp'))==signatures(new)
    assert Counter(e.name for e in new.entities.values())=={
        'transport-belt':22,'underground-belt':2,'inserter':1,'small-electric-pole':1,'electric-mining-drill':6}
    print(len(new.entities),'sites,',len(d.nets),'nets, 12 cuts, inherited riser checked',flush=True)
    return l


def fixture(l):
    bank=kw_steelcut.fixture(kw_steelcut.project())
    extra=[]
    def put(n,x,y,d=0,attrs=()):
        extra.append(l.entity('test/b'+str(len(extra)),n,x,y,d,attrs))
    for e in bank.entities.values():
        x,y=bank.xy(e)
        if (x,y) in [(-33,60),(-33,61)] or (x in (-33,-35,-37) and y in (63,64)):continue
        put(e.name,x,y,bank.dir(e) or 0,e.attrs)
    for x in range(-19,-32,-1):put('transport-belt',x,62,12)
    for a,b in [(-9,70),(-4,70),(-11,78),(-5,80),(-16,73),(-13,64)]:
        put('medium-electric-pole',a,b)
    from kw_pitcross import crossing
    coal=crossing()
    for e in coal.entities.values():
        if coal.xy(e)!=(-14,70):put(e.name,*coal.xy(e),coal.dir(e) or 0,e.attrs)
    put('fast-inserter',1,69,4)
    put('steel-chest',2,69)
    put('small-electric-pole',1,68)
    # Keep ore moving in the northward tunnel for the entire coal test.
    put('fast-inserter',-1,71,8)
    put('steel-chest',-1,72)
    put('small-electric-pole',0,71)
    put('fast-inserter',-1,67,8)
    put('steel-chest',-1,66)
    put('small-electric-pole',0,67)
    put('inserter',-14,62,12)
    put('steel-chest',-13,62)
    out=l.with_entities(add=extra)
    cat=Catalog.load()
    assert {(-x,62) for x in range(18,39)} <= {out.xy(e) for e in out.entities.values() if e.name=='transport-belt'}
    cells=Counter(p for e in out.entities.values() for p in out.cells(cat,e))
    assert max(cells.values())==1,[p for p,n in cells.items() if n>1]
    return out


def lab(l):
    ore={(x,y):n for x,y,k,n in json.loads(Path('kw_masonry_survey.json').read_text())['ore']
         if k=='iron-ore' and -19<=x<=-1 and 69<=y<=79}
    ground=Terrain('nauvis',(-55,39,4,85),{}, {'iron-ore':ore})
    with Oracle(name='kw-deepcut',research='none') as o:
        p=o.paste(fixture(l),terrain=ground)
        print('Revived',p.revived,'dark',p.dark,flush=True)
        def send(body):return o._send("local s=game.get_surface('oracle')\n"+body)
        send("""
        for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
            if e.position.y>=71 then assert(e.insert{name='iron-ore',count=2000}==2000)
            elseif e.position.y>=68 then assert(e.insert{name='coal',count=1400}==1400) end
        end""")
        for m in (2,4,6,8,10):
            o.advance(7200)
            row=json.loads(send("""
            local r={west=0,east=0,engines=0,shops=0,coal=0,leak=0,tunnel=0}
            for _,e in pairs(s.find_entities_filtered{name='stone-furnace'}) do
                if e.position.y<50 then
                    local k=e.position.x< -41 and 'west' or 'east'
                    r[k]=r[k]+e.products_finished
                end
            end
            for _,e in pairs(s.find_entities_filtered{name='steel-chest'}) do
                if e.position.y<60 then
                    r[e.position.y<50 and 'engines' or 'shops']=e.get_item_count('steel-plate')
                elseif e.position.y<65 then
                    r.coal=e.get_item_count('coal')
                    r.leak=r.leak+e.get_item_count('iron-ore')
                elseif e.position.y<68 then
                    r.tunnel=e.get_item_count('iron-ore')
                    r.leak=r.leak+e.get_item_count('coal')
                end
            end
            rcon.print(helpers.table_to_json(r))"""))
            print('Minute',m,row,flush=True)
            if m==6:base=row
        assert row['tunnel']>1000 and row['leak']==0 and min(row[k] for k in ('engines','shops','coal','west','east'))>0,row
        rate=(row['west']+row['east']-base['west']-base['east'])/4
        print('Steel per minute in minutes 7 to 10',rate)
        assert rate>=17


if __name__=='__main__':
    l=mine('--build' in sys.argv)
    if '--lab' in sys.argv:lab(l)
