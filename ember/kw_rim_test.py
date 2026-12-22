"""Isolated Oracle exercise. Lab supplies never enter a campaign."""
from pathlib import Path
from fk.api import Oracle,read_layout
from kw_rim import BRANCHES,loops
import re,json

def fixture():
    files=re.findall(r'paste (kw_rim_(?:line|rim|spur)\w+)\.fkp',Path('kilnway.plan').read_text())
    assert len(set(files))==len(files)>20
    site=read_layout(files[0]+'.fkp')
    parts=[]
    for name in files[1:]:
        l=read_layout(name+'.fkp')
        for k,e in l.entities.items():
            parts.append(site.entity(name+'/'+k,e.name,*l.xy(e),l.dir(e),e.attrs))
    for n,p in enumerate(sorted({v[1] for v in BRANCHES.values()})):
        parts.append(site.entity('anchor'+str(n),'roboport',*p))
    return site.with_entities(add=parts)


def run():
    patrol=Path('kw_patrol.lua').read_text().replace('game.surfaces.nauvis','game.get_surface("oracle")').replace('game.forces.player','game.forces.oracle')
    with Oracle(name='kw-rim-test',research='all') as game:
        fixture_result=game.paste(fixture())
        game.advance(1200)
        print('Supplied layout',fixture_result.revived,'entities. Dark',fixture_result.dark,flush=True)
        cells=json.loads(game._send("""local s=game.get_surface('oracle')
local out={}
for _,net in pairs(game.forces.oracle.logistic_networks[s.name] or {}) do out[#out+1]=#net.cells end
rcon.print(helpers.table_to_json(out))"""))
        print("Connected ports",cells,flush=True)
        assert cells==[90],cells
        before=json.loads(game._send(patrol))
        print('Complete',before,flush=True)
        assert before['closed'] and before['rows']==list(map(len,loops()))
        # A new spawner in the western hollow. Supply one local roboport.
        setup=game._send("""local s=game.get_surface('oracle')
local p=s.find_entity("roboport",{-156,-43})
local chest=s.create_entity{name="storage-chest",position={-150.5,-48.5},force="oracle"}
local nest=s.create_entity{name="biter-spawner",position={-134,-36},force="enemy"}
local n=p.get_inventory(defines.inventory.roboport_robot).insert{name="construction-robot",count=80}
local m=chest.insert{name="land-mine",count=240}
rcon.print(helpers.table_to_json{bots=n,mines=m,target=nest.valid,tech=game.forces.oracle.technologies["land-mine"].researched})""")
        game.advance(120)
        print('Lab challenge',setup,flush=True)
        # Unbuilt mines at the other end of the factory must not block the
        # western attack. Keep the clock paused until the repeat test.
        remote=int(game._send("""local s=game.get_surface('oracle')
local n=0
for i=1,24 do
  local g=s.create_entity{name='entity-ghost',inner_name='land-mine',force='oracle',position={80.5+i,20.5},expires=false}
  if g then n=n+1 end
end
rcon.print(n)"""))
        assert remote==24
        reading=json.loads(game._send(patrol))
        repeated=json.loads(game._send(patrol))
        assert repeated['volley']==0,repeated
        print('Distant mine jobs',remote,'same-target repeat',repeated['volley'],flush=True)
        removed=int(game._send("""local s=game.get_surface('oracle')
local n=0
for _,g in pairs(s.find_entities_filtered{ghost_name='land-mine',area={{80,20},{106,21}},force='oracle'}) do
  if g.destroy() then n=n+1 end
end
rcon.print(n)"""))
        assert removed==remote
        print('First contact',reading,flush=True)
        assert reading['volley']==50 and not reading['closed']
        for k in range(3):
            game.advance(90*60)
            reading=json.loads(game._send(patrol))
            print((k+1)*90,'seconds',reading,flush=True)
            if reading['closed']:break
        assert reading['closed']
        # A detached biter in the meadow beyond the original ring's reach.
        print(game._send("""local s=game.get_surface('oracle')
local p=s.find_entity('roboport',{-70,124})
local c=s.create_entity{name='storage-chest',position={-66.5,127.5},force='oracle'}
local b=s.create_entity{name='small-biter',position={-50.5,131.5},force='enemy'}
local n=p.get_inventory(defines.inventory.roboport_robot).insert{name='construction-robot',count=25}
c.insert{name='land-mine',count=50}
rcon.print(helpers.table_to_json{contact=b.valid,bots=n})"""),flush=True)
        game.advance(60)
        sighting=json.loads(game._send(patrol))
        print('Meadow',sighting,flush=True)
        assert sighting['units']>=1 and not sighting['closed'] and sighting['volley']==12
        for k in range(3):
            game.advance(90*60)
            sweep=json.loads(game._send(patrol))
            print('Meadow sweep',sweep,flush=True)
            if sweep['closed']:break
        assert sweep['closed']
        # Drive a contact on the west face. Supply a nearby port so the
        # replacement flight does not need the entire circuit of the base.
        print(game._send("""local s=game.get_surface('oracle')
local p=s.find_entity('roboport',{-256,26})
local c=s.create_entity{name='storage-chest',position={-265.5,29.5},force='oracle'}
p.get_inventory(defines.inventory.roboport_robot).insert{name='construction-robot',count=50}
c.insert{name='land-mine',count=50}
local e=s.find_entities_filtered{name='land-mine',area={{-311,24},{-309,30}}}[1]
local b=s.create_entity{name='small-biter',position=e.position,force='enemy'}
rcon.print(helpers.table_to_json{contact=b.valid,position=e.position})"""),flush=True)
        game.advance(60)
        hit=json.loads(game._send(patrol))
        print('West contact',hit,flush=True)
        assert hit['missing']>0
        game.advance(90*60)
        recovery=json.loads(game._send(patrol))
        print('Rearm',recovery,flush=True)
        assert recovery['closed']


if __name__=='__main__':run()
