"""Private supplied game. Exercise both fuel arms, then load just the turbines."""
import json
from pathlib import Path
from fk.api import Oracle,read_layout

def run():
    with Oracle(name='kw-lake-power',research='none') as game:
        def lua(code):
            return game._send("local s=game.get_surface('oracle') local f=game.forces.oracle "+code)
        # Reproduce the surveyed pump shoreline in this isolated lab only.
        spans=json.loads(Path('kw_rim_survey.json').read_text())['water']
        water='{'+','.join('{name="water",position={%d,%d}}'%(x,y) for a,y,b in spans
                        if 70<=y<=89 for x in range(max(480,a),min(495,b)+1))+'}'
        lua("s.request_to_generate_chunks({470,80},3) s.force_generate_chunk_requests() s.set_tiles("+water+",true)")
        p=game.paste(read_layout('kw_lakeside.fkp'))
        print('Station installed',p.revived,flush=True)
        lua("""for _,x in pairs{458,471} do
          local c=s.find_entity('steel-chest',{x+.5,80.5})
          c.insert{name='uranium-fuel-cell',count=6}
        end""")
        game.advance(6*3600)
        def read():
            return json.loads(lua("""local a={hot=0,steam=0,turbines=0,live=0,spent=0,extra=0,temperatures={}}
            for _,e in pairs(s.find_entities_filtered{area={{443,54},{492,106}}}) do
              if e.name=='nuclear-reactor' then table.insert(a.temperatures,e.temperature) end
              if e.name=='heat-exchanger' and e.temperature>=500 then a.hot=a.hot+1 end
              if e.name=='steam-turbine' then
                a.turbines=a.turbines+1
                if e.status==defines.entity_status.working then a.live=a.live+1 end
              end
              if e.name=='steel-chest' then a.spent=a.spent+e.get_item_count('depleted-uranium-fuel-cell') end
              if e.name=='electric-energy-interface' then a.extra=a.extra+e.power_production end
            end
            a.steam=f.get_fluid_production_statistics(s).get_output_count('steam')
            rcon.print(helpers.table_to_json(a))"""))
        print('Primed',read(),flush=True)
        print(lua("""local count=0
        for _,e in pairs(s.find_entities_filtered{name='electric-energy-interface'}) do
          e.power_production=0 e.energy=0 e.electric_buffer_size=20000000 e.power_usage=2500000
          count=count+1
        end rcon.print('Load banks '..count)"""),flush=True)
        game.advance(3600)
        a=read()
        game.advance(7200)
        b=read()
        print('Loaded',a,b)
        rate=(b['steam']-a['steam'])/120
        print('Steam/s',round(rate,1),'equivalent MW at 500 C',round(rate*0.097,2))
        assert len(b['temperatures'])==2 and b['hot']==16 and b['turbines']==32
        assert b['spent']>=4 and b['extra']==0 and rate>1400

if __name__=='__main__':run()
