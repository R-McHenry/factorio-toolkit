"""Reproduce and guard the second iron stack crossing in the FK Oracle."""
import json
from dataclasses import replace
from fk.api import Oracle
from kw_petrol import source, tunnel, LANE


def crossing():
    """Build both approaches on the same surface, with identical material supplies."""
    yard=source('kw_yard_mill')
    original=tunnel(source('sb_chemfeed'),[(116,58,4,2)])
    fixed=source(LANE)
    parts=[]
    def put(name,x,y,d=0,attrs=()):
        parts.append(fixed.entity('test'+str(len(parts)),name,x,y,d,attrs))
    for offset,lane in [(0,original),(12,fixed)]:
        for e in lane.entities.values():
            x,y=lane.xy(e)
            if y==58 and 116<=x<=139:
                put(e.name,x,y+offset,lane.dir(e) or 0,e.attrs)
        for e in yard.entities.values():
            x,y=yard.xy(e)
            if x in (128,138) and 55<=y<=57:
                assert e.name=='transport-belt' and yard.dir(e)==8
                put(e.name,x,y+offset,8)
        put('transport-belt',115,58+offset,4)
        put('transport-belt',140,58+offset,4)
        put('fast-inserter',141,58+offset,12)
        put('steel-chest',142,58+offset)
    return replace(fixed,entities={e.key:e for e in parts},wires=())


def test():
    with Oracle(name='kw-plastic-crossing',research='none') as o:
        placed=o.paste(crossing())
        print('Placed',placed.revived,flush=True)
        o.advance(120)
        for item,x,y in [('iron-ore',128,55),('coal',138,55),('plastic-bar',115,58)]:
            count=o._send(f"""local s=game.get_surface('oracle')
local amt=0
for _,dy in pairs{{0,12}} do
 local belt=s.find_entity('transport-belt',{{{x}.5,{y}.5+dy}})
 for lane=1,2 do
  if belt.get_transport_line(lane).insert_at_back{{name='{item}',count=1}} then amt=amt+1 end
 end
end
rcon.print(amt)""")
            assert int(count)==4,(item,count)
            o.advance(120)
        o.advance(1800)
        observed=json.loads(o._send("""local s=game.get_surface('oracle')
local out={}
for _,y in ipairs{58.5,70.5} do
 local box=s.find_entity('steel-chest',{142.5,y})
 out[#out+1]={box.get_item_count('plastic-bar'),box.get_item_count('iron-ore'),box.get_item_count('coal')}
end
rcon.print(helpers.table_to_json(out))"""))
        print('Plastic, ore and coal at each outlet',observed,flush=True)
        assert observed==[[2,2,2],[2,0,0]],observed


if __name__=='__main__':
    test()
