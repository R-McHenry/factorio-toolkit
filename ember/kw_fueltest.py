"""Isolated fixture. Use the surveyed uranium ore, external acid, iron, and free power."""
from pathlib import Path
from types import SimpleNamespace
import json
from fk.api import force,Oracle,read_layout
from spine_build import Parts
force(research='none')
parts=Parts()
for stem in ('ridgeway','pitchblende','isotopes','cells'):
    parts.lines.extend(Path('kw_'+stem+'.ent').read_text().splitlines())
parts.save('lab_kw_ore')
rows=[json.loads(l) for l in Path('../.game/ember/plays/kw_range119.jsonl').open() if 'kw_range.lua' in l and 'ore' in l]
ore=json.loads(rows[-1]['changed']['lines'][0])['ore']
terrain=SimpleNamespace(resources={'uranium-ore':{(x,y):v for x,y,v in ore}})
with Oracle(research='none') as o:
    o._send("for _,f in pairs(game.forces) do f.technologies['uranium-mining'].researched=true end")
    o.paste(read_layout('lab_kw_ore.fkp'),x=-420,y=-90,terrain=terrain)
    o._send("""local s=game.get_surface('oracle')
    for _,e in pairs(s.find_entities_filtered{type='container'}) do if e.position.x< -8 then e.insert{name=\x27sulfuric-acid-barrel\x27,count=120} elseif e.position.x>24 and e.position.y< -32 then e.insert{name='iron-plate',count=100} end end""")
    for sec in (120,480):
        o.advance(60*sec)
        print(o._send("""local s=game.get_surface('oracle')
        local r={}
        for _,e in pairs(s.find_entities_filtered{type={'mining-drill','assembling-machine','storage-tank','container','pipe'}}) do
          local st='?'
          for k,v in pairs(defines.entity_status) do if v==e.status then st=k end end
          local key=e.name..' '..st
          if e.type=='assembling-machine' then key=key..' '..e.get_recipe().name end
          if e.type=='container' then key=key..helpers.table_to_json(e.get_inventory(defines.inventory.chest).get_contents()) end
          if e.type=='pipe' or e.type=='storage-tank' then key=key..(next(e.get_fluid_contents()) or 'dry') end
          r[key]=(r[key] or 0)+1
          if e.type=='assembling-machine' then r[e.get_recipe().name]=(r[e.get_recipe().name] or 0)+e.products_finished end
        end
        rcon.print(helpers.table_to_json(r))"""),flush=True)
