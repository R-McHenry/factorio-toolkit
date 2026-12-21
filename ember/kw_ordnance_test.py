"""Measure both land-mine wings in an isolated FK Oracle with supplied inputs."""
from fk.api import Oracle,read_layout
from kw_ordnance import BAY,FEED,STORE,WEST,EAST,MINE,AM2
import json


def fixture():
    site=read_layout(BAY+'.fkp')
    pieces=[]
    for name in (FEED,STORE,WEST,EAST):
        l=read_layout(name+'.fkp')
        for k,e in l.entities.items():
            attrs=(('recipe',MINE),) if e.name==AM2 else e.attrs
            pieces.append(site.entity(name+'/'+k,e.name,*l.xy(e),l.dir(e),attrs))
    pieces.append(site.entity('station','roboport',-12,-36))
    return site.with_entities(add=pieces)


def run():
    with Oracle(name='kw-ordnance-test',research='none') as lab:
        lab.paste(fixture())
        def lua(code):
            return lab._send("""local s=game.get_surface('oracle')
            local function box(x) return s.find_entity('steel-chest',{x+.5,-41.5}) end
            """+code)
        lua("""for _,item in ipairs({'steel-plate','coal','sulfur'}) do
          box(4).insert{name=item,count=300}
        end
        for _,e in pairs(s.find_entities_filtered{type='pipe'}) do
          e.insert_fluid{name='water',amount=100}
        end""")
        readings=[]
        for i in range(1,8):
            lab.advance(3600)
            result=json.loads(lua("""local out={}
            for _,x in ipairs({-1,9}) do out[#out+1]=box(x).get_item_count('land-mine') end
            rcon.print(helpers.table_to_json(out))"""))
            print('Minute',i,'west/east',result,flush=True)
            readings.append(result)
        delta=[x-y for x,y in zip(readings[-1],readings[1])]
        print('Five minutes',delta,'total per minute',sum(delta)/5)
        if min(delta)<200:
            print(lua("""local out={}
            for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','chemical-plant','inserter'}}) do
              local st=''
              for k,v in pairs(defines.entity_status) do if e.status==v then st=k end end
              out[#out+1]={e.position.x,e.position.y,st}
            end
            rcon.print(helpers.table_to_json(out))"""))
        assert min(delta)>=200


if __name__=='__main__':run()
