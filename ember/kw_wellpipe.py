"""Pipe-to-ground stock for the oil, battery, water and uranium lines.

Judge the whole FK module, issue only its new equipment. The interface
borrows the lower ore trunk from westDig and the coal drop from westMix.
"""
import json
from math import dist
from pathlib import Path
import re
import sys
from fk.api import (Catalog,Oracle,asks,elaborate,force,judge,read_layout,
                    read_reading,standing_layout,write_layout)
from fk.layout.text import dumps
from kw_masonry import terrain

NAME='kw_wellpipe'
ANCHOR=(-128,61)
TIE=(-123,62)
PORT=(-106,47)
STORE=(-111,70)


def check(save=False):
    force(research='none')
    cat=Catalog.load()
    d=elaborate(NAME+'.fk')
    table=asks(d)
    whole=standing_layout(d)
    j=judge(d,whole,table)
    errors=[e for e in (*d.findings,*table.findings,*j.findings) if not e.warning]
    assert j.verdict.complete and not errors,errors[:3]
    old={k:whole.xy(e) for k,e in whole.entities.items() if k.startswith(('site/taps/','site/bore/'))}
    assert len(old)==13
    def spec(l,e):return e.name,l.dir(e) or 0,dict(e.attrs).get('ug')
    used={}
    for f in ('kw_westmill_pit','kw_westmill_bridge'):
        part=read_layout(f+'.fkp')
        used.update((part.xy(e),spec(part,e)) for e in part.entities.values())
    for k,q in old.items():assert used[q]==spec(whole,whole.entities[k]),q
    base=whole.with_entities(remove=set(old))
    path=NAME+'.fkp'
    if save:write_layout(base,path,catalog=cat)
    site=read_layout(path)
    # Compare without removing FK's automatic copper ties from the saved file.
    assert set(dumps(base,cat).splitlines())<=set(dumps(site,cat).splitlines())
    power={ANCHOR}
    ties=[(ANCHOR,TIE)]+[(site.xy(site.entities[w.a]),site.xy(site.entities[w.b])) for w in site.wires]
    assert all(dist(a,b)<=7.5 for a,b in ties)
    for _ in ties:
        for a,b in ties:
            if a in power or b in power:power.update((a,b))
    _,blocked,_,chunks=terrain()
    occupied=set()
    for e in site.entities.values():
        p=site.xy(e)
        cells=set(site.cells(cat,e))
        assert not cells.intersection(blocked|occupied),p
        assert all((x//32,y//32) in chunks for x,y in cells),p
        occupied.update(cells)
        assert all(-55<=x-PORT[0]<55 and -55<=y-PORT[1]<55 for x,y in cells)
        if e.name=='storage-chest':assert p==STORE
        if e.name.endswith('inserter') or e.name.startswith('assembling-machine'):
            assert any(max(abs(x-i),abs(y-j))<=2 for i,j in power for x,y in cells),p
        if 'logistic_condition' in dict(e.attrs) or p==STORE:
            assert all(-25<=x-PORT[0]<25 and -25<=y-PORT[1]<25 for x,y in cells)
    def clear(l,u=0,v=0):
        for e in l.entities.values():
            x,y=l.xy(e)
            if -132<=x+u<=-107 and 55<=y+v<=76:
                assert not occupied.intersection((i+u,j+v) for i,j in l.cells(cat,e)),(l.name,x,y)
    clear(read_reading('history90_layout.json').layout)
    plan=Path('kilnway-open.plan').read_text(encoding='utf8')
    for f,x,y,tail in re.findall(r'^  \w+: paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if f!=NAME and 'on platform' not in tail:clear(read_layout(f+'.fkp'),int(x),int(y))
    print(len(site.entities),'placements,',len(old),'shared tiles. Accepted',j.of('site/collect').got,'ends/s.',flush=True)
    return site


def lab(shop):
    from kw_westmill_test import fixture
    factory=fixture()
    order=[factory.entity('ends/'+k,e.name,*shop.xy(e),shop.dir(e),e.attrs) for k,e in shop.entities.items()]
    order.append(factory.entity('relay','roboport',*PORT))
    with Oracle(name='kw-wellpipe',research='none') as o:
        o.paste(factory.with_entities(add=order))
        def lua(body):
            return o._send("local s=game.get_surface('oracle') "+body)
        lua("""local old=s.find_entity('steel-chest',{-110.5,70.5})
          local chest={name='storage-chest',position=old.position,force=old.force}
          old.destroy()
          s.create_entity(chest)
        """)
        # Four unlocked slots hold only 200 coal. Refill through the same
        # hopper while the two mill rows and the pipe line run together.
        for i in range(1,26):
            lua("s.find_entity('iron-chest',{-77.5,50.5}).insert{name='coal',count=200}")
            o.advance(3600)
            if i%5:continue
            data=json.loads(lua("""
             local result={plates=0,ends=0,smelt=0}
             for _,e in pairs(s.find_entities_filtered{type='container'}) do
               result.plates=result.plates+e.get_item_count('iron-plate')
             end
             for _,e in pairs(s.find_entities_filtered{type='furnace'}) do
               if e.position.y>62 and e.position.x< -110 then result.smelt=result.smelt+e.products_finished end
             end
             result.ends=s.find_entity('storage-chest',{-110.5,70.5}).get_item_count('pipe-to-ground')
             rcon.print(helpers.table_to_json(result))
            """))
            print('Minute',i,data,flush=True)
            if i==5:assert data['ends']>0,data
        assert 180<=data['ends']<=182 and data['plates']>=6200,data


if __name__=='__main__':
    result=check('--build' in sys.argv)
    if '--lab' in sys.argv:lab(result)
