"""Module effects by tier and quality, beacons by quality, machines by quality: asked of the running game's prototypes. -> static.json"""
import json
from g import lua
o = lua('''local Q={"normal","uncommon","rare","epic","legendary"} local R={modules={},beacon={},machines={},recipes={},q={}}
for n,p in pairs(prototypes.item) do if p.type=="module" and not p.hidden then R.modules[n]={cat=p.category,tier=p.tier} for _,q in ipairs(Q) do R.modules[n][q]=p.get_module_effects(q) end end end
local b=prototypes.entity.beacon R.beacon={eff=b.distribution_effectivity,per=b.distribution_effectivity_bonus_per_quality_level,counter=b.beacon_counter,profile=b.profile,slots=b.module_inventory_size,qslots=b.quality_affects_module_slots,allowed=b.allowed_effects,cats=b.allowed_module_categories}
for _,q in ipairs(Q) do R.beacon[q]={area=b.get_supply_area_distance(q),usage=b.get_max_energy_usage(q)*60} R.q[q]={} for _,k in ipairs{"module_speed_multiplier","module_consumption_multiplier","module_productivity_multiplier","module_quality_multiplier","module_pollution_multiplier"} do R.q[q][k]=prototypes.quality[q][k] end end
for n,p in pairs(prototypes.entity) do if (p.type=="assembling-machine" or p.type=="furnace" or p.type=="rocket-silo") and not p.hidden then local m={w=p.tile_width,h=p.tile_height,slots=p.module_inventory_size,qslots=p.quality_affects_module_slots,allowed=p.allowed_effects,cats=p.allowed_module_categories,rc=p.effect_receiver,crafting=p.crafting_categories,drain=p.electric_energy_source_prototype and p.electric_energy_source_prototype.drain*60 or 0,burner=p.burner_prototype~=nil} for _,q in ipairs(Q) do m[q]={speed=p.get_crafting_speed(q),usage=p.get_max_energy_usage(q)*60} end R.machines[n]=m end end
for n,p in pairs(prototypes.recipe) do if not p.hidden then R.recipes[n]={maxprod=p.maximum_productivity,allowed=p.allowed_effects,cats=p.allowed_module_categories,energy=p.energy} end end
helpers.write_file("static.json",helpers.table_to_json(R)); rcon.print("ok")''')
print(o)
