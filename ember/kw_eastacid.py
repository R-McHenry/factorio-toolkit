"""An FK-routed iron branch and a local sulfur to acid cell. --build --lab"""
from fk.api import Catalog,Effort,Options,Scoped,asks,elaborate,force,judge,route,standing_layout,write_layout,read_layout
from fk.design.source import load
from pathlib import Path
import re
from math import dist
import sys

NAME='kw_eastacid'
X,Y=190,25


def route_iron(save=False):
    force(research='none')
    cat=Catalog.load()
    d=elaborate(load(NAME+'.fk'),module='EastAcidWorks')
    t=asks(d)
    base=standing_layout(d)
    # Protect the y38 cable belt, adjacent board lane and every shared utility.
    # The plate spur starts just past the iron feed of the five eastern PCB cells.
    plan=Path('kilnway-open.plan').read_text(encoding='utf8')
    used={}
    for stem,sx,sy,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' in tail or stem==NAME:continue
        l=read_layout(stem+'.fkp')
        for e in l.entities.values():
            a,b=l.xy(e)
            if not 183<=a+int(sx)<=230 or not 18<=b+int(sy)<=53:continue
            for x,y in l.cells(cat,e):
                used[x+int(sx),y+int(sy)]=(e.name,l.dir(e) or 0)
    assert used[190,38]==('transport-belt',8) and used[200,38]==('transport-belt',8)
    for pt in [(213,37),(214,47),(222,42)]:assert used[pt][0]=='pipe'
    assert used[199,37][0]=='small-electric-pole'
    avoid={(a-X,b-Y) for a,b in used if 0<=a-X<=33 and 0<=b-Y<=23}
    avoid.add((200-X,39-Y))
    avoid.update((x,y) for x in range(34) for y in range(24) if y>14 or y<10)
    opts=Options(keep_off=frozenset(avoid),work=10000,
                 effort=Scoped(Effort(inserters=('inserter',),ground=True)))
    result=route(d,base,t,options=opts)
    layout=result.layout
    j=judge(d,layout,t)
    errors=[e for e in (*d.findings,*t.findings,*result.findings,*j.findings) if not e.warning]
    print(j.verdict,flush=True)
    for e in errors[:5]:print(str(e)[:260],flush=True)
    assert j.verdict.complete and not errors
    assert j.of('iron').got>=0.4 and j.of('acidLine').got>=20
    path={k:e for k,e in layout.entities.items() if k not in base.entities}
    assert path and all(k.startswith('~iron/') for k in path)
    for e in layout.entities.values():
        for x,y in layout.cells(cat,e):
            assert (x+X,y+Y) not in used,(x+X,y+Y,e.name)
    print('FK placed',len(path),'pieces to feed iron from the circuit bank.')
    from fk.circuits.copper import wires_of
    from fk.layout.text import dumps
    from dataclasses import replace
    from kw_masonry import terrain
    _,blocked,_,chunks=terrain()
    for e in layout.entities.values():
        for x,y in layout.cells(cat,e):
            assert (x+X,y+Y) not in blocked and ((x+X)//32,(y+Y)//32) in chunks,(x+X,y+Y)
    if save:write_layout(layout,NAME+'.fkp',catalog=cat)
    built=read_layout(NAME+'.fkp')
    assert dumps(replace(layout,wires=tuple(wires_of(layout,cat))),cat)==dumps(built,cat)
    ties=[((199-X,37-Y),(205-X,38-Y))]
    ties.extend((built.xy(built.entities[w.a]),built.xy(built.entities[w.b])) for w in built.wires)
    assert all(dist(a,b)<=7.5 for a,b in ties)
    powered={ties[0][0]}
    for _ in ties:
        for a,b in ties:
            if a in powered or b in powered:powered.update((a,b))
    for e in built.entities.values():
        if e.name.endswith('inserter') or e.name=='chemical-plant':
            assert any(max(abs(i-x),abs(k-y))<=2 for x,y in built.cells(cat,e) for i,k in powered)
    assert 'wire @199,37 small-electric-pole @205,38 small-electric-pole copper' in plan
    return built


def integrated():
    from dataclasses import replace
    from fk.api import place_into
    from fk.layout.record import InstRec
    from kw_ore_start_test import fixture
    site,terrain=fixture()
    labels={'field':('kw_district_oil',0,0),'backup':('kw_ignition_reserve',0,0),
            'crossing':('kw_flightpath_sour',0,0),'hoses':('kw_flightpath_hoses',0,0),
            'local':(NAME,X,Y)}
    for tag,(f,x,y) in labels.items():
        site=replace(site,insts={**site.insts,tag:InstRec(tag,'module',x,y,0)})
        site=place_into(site,read_layout(f+'.fkp'),x,y,prefix=tag)
    # Keep the surveyed total from kw_ignition. The oil pool is common to
    # all seven wells, so share the initial amount evenly in the fixture.
    points=sorted(site.xy(e) for e in site.entities.values() if e.name=='pumpjack')
    assert len(points)==7
    count,remainder=divmod(sum([349874,249108,666349,425974,584194,430500,241375]),len(points))
    terrain.resources['crude-oil']={p:count+(i<remainder) for i,p in enumerate(points)}
    return site.with_entities(add=[site.entity('plates','steel-chest',190,36),
                                    site.entity('arm','fast-inserter',190,37,0),
                                    site.entity('belt','transport-belt',190,38,8)]),terrain


def lab():
    from fk.api import Oracle
    from kw_ore_start_test import SURFACE,READ
    import json
    site,ground=integrated()
    with Oracle(name='kw-east-acid',research='none') as o:
        o._send("for _,f in pairs(game.forces) do f.technologies['uranium-mining'].researched=true end")
        o.paste(site,terrain=ground)
        print('Installed',len(site.entities),'positions. Supplied water and iron, no gas or acid.',flush=True)
        def lua(statement):return o._send(SURFACE+statement)
        lua("""
        local src=s.create_entity{name='infinity-pipe',position={7.5,-35.5},force='player'}
        src.set_infinity_pipe_filter{name='water',percentage=1,mode='at-least'}
        s.find_entity('steel-chest',{190.5,36.5}).insert{name='iron-plate',count=1600}
        s.find_entity('assembling-machine-2',{443.5,56.5}).insert{name='iron-plate',count=100}
        """)
        read=READ.replace("if e.type=='resource' then","if e.name=='uranium-ore' then")
        read=read.replace("rcon.print","""
        r.acid=s.find_entity('chemical-plant',{221.5,32.5}).products_finished
        r.sulfur=s.find_entity('chemical-plant',{217.5,32.5}).products_finished
        r.refined=0
        for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do
          if e.name=='oil-refinery' then r.refined=r.refined+e.products_finished end
        end
        rcon.print""")
        initial=json.loads(lua(read))['ore']
        for i in range(1,4):
            o.advance(5*3600)
            row=json.loads(lua(read))
            print(i*5,'minutes',initial-row['ore'],'uranium mined',row,flush=True)
            if min(row['acid'],row['refined'],row['processed'])==0:
                print(lua("""
                local r={}
                for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','mining-drill'}}) do
                  if e.name=='chemical-plant' or e.name=='oil-refinery' or e.name=='pumpjack' then
                    local st='?'
                    for k,v in pairs(defines.entity_status) do if e.status==v then st=k end end
                    r[e.position.x..','..e.position.y]={st,e.get_fluid_contents()}
                  end
                end
                rcon.print(helpers.table_to_json(r))
                """))
                raise AssertionError(row)
        assert row['spinning']==6 and row['processed']>=300 and initial-row['ore']>=3500,row


if __name__=='__main__':
    route_iron('--build' in sys.argv)
    if '--lab' in sys.argv:lab()
