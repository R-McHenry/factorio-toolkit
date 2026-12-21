"""Lab only. Feed a stand-in hub with three sample ingredients and measure real plant outputs."""
from fk.api import Oracle,read_layout,force
from spine_build import Parts
from pathlib import Path
force(research='none')
p=Parts()
p.lines=[l for l in Path('kw_drive.ent').read_text().splitlines() if not l.startswith('thruster ')]
for x in [-3,0,3]:p.row(x,x,3,'S')
p.save('lab_kw_drive')
with Oracle(research='none') as o:
    o._send("local s=game.get_surface('oracle');s.set_property('gravity',0);s.set_property('pressure',0)")
    o.paste(read_layout('lab_kw_drive.fkp'))
    o._send("""local s=game.get_surface('oracle')
    for _,e in pairs(s.find_entities_filtered{type='transport-belt'}) do
        for i=1,4 do e.get_transport_line(1).insert_at((i-1)/4,{name=e.position.x<0 and 'carbon' or e.position.x<2 and 'ice' or 'iron-ore',count=1}) end
    end""")
    o.advance(3600)
    print(o._send("""local s=game.get_surface('oracle')
    local out={}
    for _,e in pairs(s.find_entities_filtered{type='assembling-machine'}) do out[e.get_recipe().name]=e.products_finished end
    for _,x in pairs({-3,2}) do local e=s.find_entity('pipe',{x+.5,11.5});out[tostring(x)]=e.get_fluid_contents() end
    rcon.print(helpers.table_to_json(out))"""))
