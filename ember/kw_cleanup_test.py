"""Exercise the real patrol against isolated and clustered worms in a private FK Oracle."""
import json
from pathlib import Path
from fk.api import Oracle
from kw_rim_test import fixture


def patrol_text(path='kw_patrol.lua'):
    return Path(path).read_text().replace('game.surfaces.nauvis','game.get_surface("oracle")').replace('game.forces.player','game.forces.oracle')


def run():
    patrol=patrol_text()
    with Oracle(name='kw-cleanup-test',research='none') as game:
        game.paste(fixture())
        game.advance(1200)
        print(game._send("""local s=game.get_surface('oracle')
local f=game.forces.oracle
f.technologies['land-mine'].researched=true
local p=s.find_entity('roboport',{-156,-43})
local chest=s.create_entity{name='storage-chest',position={-150.5,-48.5},force=f}
local n=p.get_inventory(defines.inventory.roboport_robot).insert{name='construction-robot',count=120}
local m=chest.insert{name='land-mine',count=600}
rcon.print(helpers.table_to_json{bots=n,mines=m,damage=f.get_ammo_damage_modifier("landmine")})"""),flush=True)
        game.advance(120)
        def report():
            return json.loads(game._send("""local s=game.get_surface('oracle')
local p=s.find_entity('roboport',{-156,-43})
local left={}
for _,e in pairs(s.find_entities_filtered{force='enemy',type={'turret','unit-spawner'}}) do
 left[#left+1]={e.name,math.floor(e.position.x),math.floor(e.position.y),math.ceil(e.health)}
end
local box={{-180,-85},{-80,0}}
local net=p.logistic_cell.logistic_network
rcon.print(helpers.table_to_json{enemy=left,alive=net.all_construction_robots,ready=net.available_construction_robots,
mines=s.count_entities_filtered{name='land-mine',area=box},pending=s.count_entities_filtered{ghost_name='land-mine',area=box}})"""))
        def spawn(name,x,y):
            r=game._send(f"""local s=game.get_surface('oracle')
local e=s.create_entity{{name='{name}',position={{{x},{y}}},force='enemy'}}
rcon.print(e and e.valid and 'ok' or 'failed')""")
            assert 'ok' in r,r
        spawn('small-worm-turret',-115,-36)
        print('Single worm',report(),flush=True)
        for i in range(4):
            action=json.loads(game._send(patrol))
            print('Order',action.get('target'),action['volley'],flush=True)
            if action['closed']:break
            for seconds in (10,20,60):
                game.advance(seconds*60)
                print(seconds,report(),flush=True)
        assert not report()['enemy'],report()
        # Leave the original mines in the field. A surviving worm in that
        # fight competes with a new nest to the west, earlier in map order.
        spawn('small-worm-turret',-113,-25)
        spawn('biter-spawner',-184,-68)
        first=json.loads(game._send(patrol))
        print('Cleanup',first,flush=True)
        assert first['kind']=='turret' and first['volley']==50 and first['priority']<=2
        repeat=json.loads(game._send(patrol))
        assert repeat['volley']==0 and repeat['engaged']==first['target'],repeat
        game.advance(60*60)
        left=report()
        print('Before next fight',left,flush=True)
        assert [e[0] for e in left['enemy']]==['biter-spawner'],left
        for _ in range(6):
            action=json.loads(game._send(patrol))
            if action['closed']:break
            game.advance(60*60)
        print('After both fights',report(),flush=True)
        assert not report()['enemy'] and report()['pending']==0


if __name__=='__main__':
    run()
