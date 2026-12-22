"""Real header, both south taps and 24 red circuit assemblers in an isolated Oracle."""
from collections import Counter
import json
from fk.api import Oracle, read_layout


def fixture():
    site=read_layout('kw_bankfeed.fkp')
    assert any(site.xy(e)==(236,21) for e in site.entities.values())
    parts=[]
    for name in ('sb_redworks','kw_chip12_red'):
        module=read_layout(name+'.fkp')
        for k,e in module.entities.items():
            parts.append(site.entity(name+'/'+k,e.name,*module.xy(e),module.dir(e),e.attrs))
    # Let both green banks take copper down their original southbound belts
    # before they back up. Red's second output also has a tail for other shops.
    for x,y in ((154,13),(189,13),(236,47)):
        for j in range(6):
            parts.append(site.entity(f'tail{x}-{j}','transport-belt',x,y+j,8))
    return site.with_entities(add=parts)


def run():
    with Oracle(name='kw-cablefeed',research='none') as game:
        pasted=game.paste(fixture())
        print('Physical field placements',pasted.revived,'dark',pasted.dark,flush=True)
        print(game._send("""local s=game.get_surface('oracle')
local f=game.forces.oracle
local function supply(x,y,d,item)
  local chest=s.create_entity{name='infinity-chest',position={x+0.5-(d==4 and 1 or 0),y+0.5+(d==4 and 0 or 1)},force=f}
  chest.set_infinity_container_filter(1,{name=item,count=100,mode='at-least'})
  local l=s.create_entity{name='loader-1x1',position={x+0.5,y+0.5},direction=d,force=f}
  l.loader_type='output'
  l.direction=d
end
supply(106,51,0,'copper-plate')
supply(239,55,0,'electronic-circuit')
supply(233,45,4,'plastic-bar')
rcon.print('Header fed with copper. Southern returns fed with green circuits and plastic.')"""),flush=True)
        for seconds in (180,150,150):
            game.advance(seconds*60)
            result=json.loads(game._send("""local s=game.get_surface('oracle')
local out={copper={},machines={},inputs={}}
for _,q in ipairs{{154,18},{189,18},{236,52}} do
 local e=s.find_entity('transport-belt',{q[1]+0.5,q[2]+0.5})
 out.copper[#out.copper+1]=e.get_transport_line(1).get_item_count('copper-plate')+e.get_transport_line(2).get_item_count('copper-plate')
end
for _,q in ipairs{{106,50},{239,54},{234,45}} do
 local e=s.find_entities_filtered{position={q[1]+0.5,q[2]+0.5}}[1]
 out.inputs[#out.inputs+1]={e.name,e.get_transport_line(1).get_contents()}
end
for _,e in pairs(s.find_entities_filtered{type='assembling-machine',force='oracle'}) do
 local recipe=e.get_recipe()
 if recipe then
  out.machines[#out.machines+1]={recipe.name,math.floor(e.position.x),math.floor(e.position.y),e.products_finished,e.status,e.get_inventory(defines.inventory.crafter_input).get_contents()}
 end
end
rcon.print(helpers.table_to_json(out))"""))
            totals=Counter()
            active=Counter()
            for name,x,y,n,state,contents in result['machines']:
                totals[name]+=n
                if n:active[name]+=1
            print('Copper at west, east and southern tails',result['copper'],'makers',active,'crafts',totals,flush=True)
        if min(result['copper'])==0 or active!={'advanced-circuit':24,'copper-cable':5}:
            print(result['inputs'],[(x,y,n,c) for r,x,y,n,s,c in result['machines'] if not n][:5],flush=True)
            raise AssertionError(active)


if __name__=='__main__':run()
