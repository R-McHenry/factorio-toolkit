"""Assemble Kilnway's native FK sections on a private test platform."""
import json
from pathlib import Path
from fk.api import Oracle,Catalog,read_layout
from fk.facts import platform

def run():
    cat=Catalog.load()
    with Oracle(name='kw-orbit-flight',research='none') as game:
        print(game._send("""local f=game.forces.oracle
        f.technologies['planet-discovery-vulcanus'].researched=true
        local p=f.create_space_platform{name='Kilnway',planet='nauvis',starter_pack='space-platform-starter-pack'}
        p.apply_starter_pack()
        local s=p.surface
        s.request_to_generate_chunks({0,0},3)
        s.force_generate_chunk_requests()
        rcon.print(helpers.table_to_json{hub=p.hub.position,tile=s.get_tile(0,0).name,ship=s.name})"""),flush=True)
        def lua(body):
            return game._send("""local f=game.forces.oracle
            local p for _,k in pairs(f.platforms) do if k.name=='Kilnway' then p=k end end
            local s=p.surface local hub=p.hub
            local stock=hub.get_inventory(defines.inventory.hub_main)
            """+body)
        def report():
            return json.loads(lua("""local r={stock={},machines={},armed=0,hits=0,speed=p.speed,place=p.space_location and p.space_location.name}
            for _,a in pairs(stock.get_contents()) do r.stock[a.name]=a.count end
            for _,e in pairs(s.find_entities_filtered{force=f}) do
                if e.health and e.health<e.max_health then r.hits=r.hits+1 end
                if e.name=='storage-tank' and e.position.x<0 then r.tank=e.get_fluid_count('thruster-fuel') end
                if e.name=='gun-turret' and e.get_item_count('piercing-rounds-magazine')>0 then r.armed=r.armed+1 end
                if e.name=='thruster' then
                    r.fuel=e.get_fluid_count('thruster-fuel')
                    r.oxidizer=e.get_fluid_count('thruster-oxidizer')
                end
                if e.type=='assembling-machine' or e.type=='furnace' then
                    local a=e.get_recipe() local k=a and a.name or e.name
                    r.machines[k]=(r.machines[k] or 0)+e.products_finished
                end
            end rcon.print(helpers.table_to_json(r))"""))
        deck=platform.starter_foundation()
        def build(name,parts):
            nonlocal deck
            shape=set()
            cmds=[]
            for n,q,d,attrs in parts:
                cells=cat.cells(n,q,d)
                shape.update(cells)
                if name=='intake' and n=='transport-belt':continue
                x,y=(sum(p[i]+.5 for p in cells)/len(cells) for i in (0,1))
                start=len(cmds)
                cmds.append(f"e=s.create_entity{{name='{n}',position={{{x},{y}}},direction={d},force=f}} assert(e,'{n} at {q}')")
                if 'recipe' in attrs:cmds.append(f"e.set_recipe('{attrs['recipe']}')")
                if 'filters' in attrs:
                    if n!='asteroid-collector':cmds.append('e.use_filters=true')
                    for filt in json.loads(attrs['filters']):
                        cmds.append(f"e.set_filter({filt['index']},'{filt['name']}')")
                cmds[start:]=[' '.join(cmds[start:])]
            if name!='collectors':
                add,_,islands=platform.foundation_pasted(deck,shape)
                assert not islands,islands
                deck=deck|add
                tiles=','.join('{name="space-platform-foundation",position={%s,%s}}'%q for q in sorted(add))
                lua('s.set_tiles({'+tiles+'},true)')
            for i in range(0,len(cmds),28):
                assert lua('local e '+'\n'.join(cmds[i:i+28])+" rcon.print('OK')").strip()=='OK'
            print(name,len(parts),len(deck),flush=True)
        def stage(name):
            l=read_layout('kw_cargo_'+name+'.fkp')
            build(name,[(e.name,l.xy(e),l.dir(e) or 0,dict(e.attrs)) for e in l.entities.values()])
        stage('intake')
        build('collectors',[('asteroid-collector',(x,-11),0,{'filters':json.dumps([dict(index=1,name=k+'-asteroid-chunk')])})
                            for x,k in [(-3,'oxide'),(0,'metallic'),(3,'carbonic')]])
        stage('solar')
        stage('orbit')
        for minute in (2,4,6):
            game.advance(7200)
            a=report()
            print('Natural collection',minute,'min',a['stock'].get('space-science-pack',0),'white packs in hub',flush=True)
        assert a['stock'].get('space-science-pack',0)>0
        stage('guard')
        # Test the ground magazine and repair shipment after the science trial.
        lua("""stock.insert{name='piercing-rounds-magazine',count=700}
               stock.insert{name='repair-pack',count=10}""")
        game.advance(3600)
        lua("""for _,a in pairs{{{-6,4},{5,24}},{{-6,2},{-4,4}}} do
            for _,e in pairs(s.find_entities_filtered{area=a,force=f}) do
              if e.valid and e.name~='space-platform-hub' then e.destroy() end
            end
        end""")
        stage('drive')
        # Simulate a replenishment to the same minimum after loading both wings.
        lua("stock.insert{name='piercing-rounds-magazine',count=700-stock.get_item_count('piercing-rounds-magazine')}")
        # Refit in the same way as the field order. The science furnaces
        # no longer consume ore after the flight deck takes over.
        print(lua("""for _,x in pairs{-5,4} do
          s.find_entity('inserter',{x+.5,-1.5}).destroy()
        end
        local inputs={ice=260,carbon=520,['iron-ore']=520}
        for name,n in pairs(inputs) do
          assert(stock.insert{name=name,count=n}==n,name)
        end
        local bonus=f.get_ammo_damage_modifier('bullet')
        assert(bonus==0)
        rcon.print('Lab raw materials onboard. Bullet damage bonus '..bonus)"""),flush=True)
        dep=Path('kw_cargo.lua').read_text().replace('game.forces.player','game.forces.oracle')
        for step in range(50):
            game.advance(1200)
            ready=json.loads(game._send("local ARGS={words={'depart'}} "+dep))
            if step%10==0 or ready.get('scheduled'):print('Departure',step,ready,flush=True)
            if ready.get('scheduled'):break
        if not ready.get('scheduled'):
            print('Refit stalled',report())
            raise AssertionError(ready)
        for step in range(1,24):
            game.advance(1200)
            a=report()
            if step%2==0 or a.get('place'):print('Flight',step*20,a.get('place'),round(a['speed']*60,1),'km/s',a['armed'],'armed',a['hits'],'damaged',round(a.get('tank',0)),'in tank',a['stock'].get('piercing-rounds-magazine',0),'in reserve',flush=True)
            if a.get('place')=='vulcanus':break
        assert a.get('place')=='vulcanus',a

if __name__=='__main__':run()
