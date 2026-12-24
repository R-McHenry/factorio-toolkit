"""Measure the two belt presses with the same supplied iron line at three upgrade levels."""
import json
from pathlib import Path
import re

from fk.api import Oracle, read_layout
from fk.geom.transform import Node
from fk.layout.record import Layout


def fixture():
    shop=read_layout('kw_westbelts.fkp')
    all_arms={shop.xy(e) for e in shop.entities.values() if e.name=='inserter'}
    first={(-65,61),(-67,67),(-72,63),(-66,69),(-72,71)}
    plan=Path('kilnway-open.plan').read_text()
    upgrades={tuple(map(int,m)) for m in re.findall(
        r'^  upgrade @(-?\d+),(-?\d+) inserter fast-inserter$',plan,re.M)}
    assert all_arms<=upgrades and first<all_arms

    lab=Layout('belts',Node('belts'))
    parts=[]
    for i,fast in enumerate([set(),first,all_arms]):
        dx=(i-1)*80+68
        def add(k,n,x,y,d=None,a=()):
            parts.append(lab.entity(f'level{i}/{k}',n,x+dx,y-61,d,a))
        for k,e in shop.entities.items():
            p=shop.xy(e)
            add(k,'fast-inserter' if p in fast else e.name,*p,shop.dir(e),e.attrs)
        for x in range(-76,-63):
            add('feed'+str(x),'transport-belt',x,60,4)
        add('anchor','small-electric-pole',-71,61)
        add('port','roboport',-81,47)
    return lab.with_entities(add=parts)


def run():
    with Oracle(name='kw-westbelts',research='none') as game:
        pasted=game.paste(fixture())
        print('Field with three copies',pasted.revived,'dark',pasted.dark,flush=True)
        game._send("""local s=game.get_surface('oracle')
local f=game.forces.oracle
for _,x in ipairs{-80,0,80} do
 local function place(n,a,b,d)
  return s.create_entity{name=n,force=f,position={x+a+.5,b+.5},direction=d or 0}
 end
 local c=place('infinity-chest',-10,-1)
 c.set_infinity_container_filter(1,{name='iron-plate',count=100,mode='at-least'})
 local l=place('loader-1x1',-9,-1,4)
 l.loader_type='output'
 l.direction=4
 place('storage-chest',-4,1)
 place('storage-chest',-5,10)
 place('storage-chest',-8,1).insert{name='iron-plate',count=100}
end
rcon.print('ready')""")
        def stock():
            return json.loads(game._send("""local s=game.get_surface('oracle')
local a={}
for _,x in ipairs{-80,0,80} do
 local function n(i,j)
  return s.find_entity('storage-chest',{x+i+.5,j+.5}).get_item_count('transport-belt')
 end
 a[#a+1]={n(-4,1),n(-5,10)}
end
rcon.print(helpers.table_to_json(a))"""))
        game.advance(30*60)
        before=stock()
        game.advance(90*60)
        after=stock()
        gains=[[b-a for a,b in zip(row,final)] for row,final in zip(before,after)]
        print('Warmup',before,'deliveries over 90 seconds',gains,'total',after)
        assert all(sum(row)<600 for row in after)
        assert all(min(row)>0 for row in gains)
        assert sum(gains[2])>sum(gains[1])>sum(gains[0])


if __name__=='__main__':
    run()
