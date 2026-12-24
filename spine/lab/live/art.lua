local f=game.forces.player
for _,n in pairs{"artillery","artillery-shell-range-1","artillery-shell-speed-1","spidertron","tungsten-carbide","tungsten-steel","railgun","destroyer","power-armor-mk2","atomic-bomb","tank"} do
  local t=f.technologies[n]
  if t then local i={} for _,x in pairs(t.research_unit_ingredients) do i[#i+1]=x.name:gsub("%-science%-pack","") end
    local p={} for k,v in pairs(t.prerequisites) do p[#p+1]=k..(v.researched and "+" or "-") end
    rcon.print(n.." "..tostring(t.researched).." x"..t.research_unit_count.." "..table.concat(i,",").." after "..table.concat(p,",")) end
end
for _,n in pairs{"artillery-turret","artillery-shell","tungsten-plate"} do local r=prototypes.recipe[n] local i={} for _,x in pairs(r.ingredients) do i[#i+1]=x.amount.." "..x.name end rcon.print(n..": "..table.concat(i,", ")) end
local a=prototypes.entity["artillery-turret"] rcon.print("art stack "..prototypes.item["artillery-shell"].stack_size.." weight "..prototypes.item["artillery-shell"].weight.." turret weight "..prototypes.item["artillery-turret"].weight)
local g=a.guns and next(a.guns) if g then rcon.print("range "..prototypes.item[g].attack_parameters.range) end
local w=f.logistic_networks.nauvis[1] rcon.print("store tungsten "..w.get_item_count("tungsten-plate").." calcite "..w.get_item_count("calcite").." metal packs "..w.get_item_count("metallurgic-science-pack").." radar "..w.get_item_count("radar").." explosives "..w.get_item_count("explosives").." refined "..w.get_item_count("refined-concrete").." blue "..w.get_item_count("processing-unit"))
for _,p in pairs(f.platforms) do rcon.print(p.name.." at "..tostring(p.space_location and p.space_location.name).." tungsten "..p.hub.get_item_count("tungsten-plate").." calcite "..p.hub.get_item_count("calcite").." metal "..p.hub.get_item_count("metallurgic-science-pack")) end
rcon.print("queue "..#f.research_queue.." cur "..tostring(f.current_research and f.current_research.name))
