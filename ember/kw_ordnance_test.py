"""Check the actual mine workshop with one plant and with both wings supplied."""
from fk.api import Oracle, force, read_layout
from kw_ordnance import BAY, FEED, STORE, WEST, EAST, MINE, AM2, PLANTS, CP
import json


def fixture(single):
    site=read_layout(BAY+'.fkp')
    pieces=[]
    stamps=(FEED,STORE,WEST,PLANTS[0]) if single else (FEED,STORE,WEST,EAST,*PLANTS)
    for name in stamps:
        l=read_layout(name+'.fkp')
        for k,e in l.entities.items():
            attrs=dict(e.attrs)
            if e.name==AM2:attrs['recipe']=MINE
            if e.name==CP:attrs['recipe']='explosives'
            pieces.append(site.entity(name+'/'+k,e.name,*l.xy(e),l.dir(e),tuple(attrs.items())))
    pieces.append(site.entity('station','roboport',-12,-36))
    return site.with_entities(add=pieces)


def run(single):
    with Oracle(name='kw-ordnance-test',research='none') as lab:
        lab.paste(fixture(single))
        def lua(code):
            return lab._send("""local s=game.get_surface('oracle')
            local function box(x)
              return s.find_entities_filtered{position={x+.5,-41.5}}[1]
            end
            """+code)
        lua("""for _,item in ipairs({'steel-plate','coal','sulfur'}) do
          assert(box(4).insert{name=item,count=300}==300,item)
        end
        for _,e in pairs(s.find_entities_filtered{type='pipe'}) do
          e.insert_fluid{name='water',amount=100}
        end""")
        readings=[]
        for i in range(1,8):
            lab.advance(3600)
            result=json.loads(lua("""local out={}
            for _,x in ipairs({-1,9}) do
              local b=box(x)
              out[#out+1]=b and b.get_item_count('land-mine') or 0
            end
            rcon.print(helpers.table_to_json(out))"""))
            print('Minute',i,'west/east',result,flush=True)
            readings.append(result)
        delta=[x-y for x,y in zip(readings[-1],readings[1])]
        print('Five minutes',delta,'total per minute',sum(delta)/5)
        good=delta[0]>=150 and not delta[1] if single else min(delta)>=200
        if not good:
            print(lua("""local out={}
            for _,e in pairs(s.find_entities_filtered{type={'assembling-machine','chemical-plant','inserter'}}) do
              local st=''
              for k,v in pairs(defines.entity_status) do if e.status==v then st=k end end
              out[#out+1]={e.position.x,e.position.y,st}
            end
            rcon.print(helpers.table_to_json(out))"""))
        assert good,delta


if __name__=='__main__':
    force(research='none')
    for single in (True,False):
        print('Northern plant and west wing' if single else 'Complete workshop')
        run(single)
