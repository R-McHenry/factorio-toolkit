-- The oxidizer plant can take most of the water on a dry deck. Once its
-- tank exceeds departure reserve, hold its iron pickup until fuel catches up.
-- This uses the existing filter and changes no material or fluid quantities.
local f=game.forces.player
local p
for _,v in pairs(f.platforms) do if v.name=='Kilnway' then p=v break end end
local s=p.surface
local fuel,oxygen=0,0
for _,tank in pairs(s.find_entities_filtered{name='storage-tank',force=f}) do
  fuel=fuel+tank.get_fluid_count('thruster-fuel')
  oxygen=oxygen+tank.get_fluid_count('thruster-oxidizer')
end
local arm=s.find_entity('inserter',{3.5,4.5})
local here=p.space_location and p.space_location.name or 'in-flight'
local hold=here=='nauvis' and fuel<16000 and oxygen>=16800 and ARGS.words[1]~='release'
if arm then arm.set_filter(1,hold and 'stone' or 'iron-ore') end
local guns=s.find_entities_filtered{force=f,name='gun-turret'}
rcon.print(helpers.table_to_json({tick=game.tick,at=here,speed=p.speed,hold=hold,
  armedCount=#guns,ironFeed=arm and arm.get_filter(1),fuel=math.floor(fuel),oxygen=math.floor(oxygen)}))
