local f=game.forces.player
local r={}
for _,n in pairs{"burner-mining-drill","electric-mining-drill","assembling-machine-1","assembling-machine-2","inserter","long-handed-inserter","transport-belt","lab","stone-furnace","medium-electric-pole","small-electric-pole","roboport","steel-furnace","steel-plate","big-electric-pole","solar-panel","beacon","speed-module-2","productivity-module-2","express-transport-belt","rocket-part","space-platform-starter-pack","space-platform-foundation","cargo-landing-pad","rocket-silo","land-mine","thruster","asteroid-collector","crusher","electric-furnace","fast-inserter","splitter","underground-belt","pumpjack","oil-refinery","chemical-plant","storage-tank","spidertron","iron-chest","logistic-robot","construction-robot","flying-robot-frame","chemical-science-pack","production-science-pack","utility-science-pack","concrete","heat-exchanger","centrifuge","uranium-fuel-cell"} do
 local p=prototypes.recipe[n]; if p then local s={} for _,i in pairs(p.ingredients) do s[#s+1]=i.amount.." "..i.name end
 r[#r+1]=n.." ["..p.energy.."s x"..p.products[1].amount.."] "..table.concat(s,", ") end end
rcon.print(table.concat(r,"\n"))
local h={}
for _,e in pairs(game.surfaces[1].find_entities_filtered{type="simple-entity",area={{-60,-60},{110,110}}}) do h[#h+1]=e.name.." "..e.position.x..","..e.position.y end
rcon.print(table.concat(h,"; "))
rcon.print(script.active_mods.base.." "..tostring(script.active_mods["space-age"]).." "..tostring(game.map_settings.enemy_evolution.enabled).." "..tostring(game.surfaces[1].map_gen_settings.starting_area).." exp "..tostring(game.map_settings.enemy_expansion.enabled))
