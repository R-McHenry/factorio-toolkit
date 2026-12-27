-- after the paste, a player's clicks: turrets told what to shoot at, and the load put into the hub (spares it rebuilds
-- from, fuel cells; no rounds, rockets or fluid). ARGS: surface [cells]
local s=game.surfaces[ARGS.words[1]]
local function aim(e,sizes) local i=1 for _,z in ipairs(sizes) do for _,k in ipairs{"metallic","carbonic","oxide"} do e.set_priority_target(i,z.."-"..k.."-asteroid") i=i+1 end end e.ignore_unprioritised_targets=true end
local g,r=0,0
for _,e in pairs(s.find_entities_filtered{name="gun-turret"}) do aim(e,{"small","medium"}) g=g+1 end
for _,e in pairs(s.find_entities_filtered{name="rocket-turret"}) do aim(e,{"big"}) r=r+1 end
local h=s.platform.hub local o={}
local load={["uranium-fuel-cell"]=tonumber(ARGS.words[2] or "40"),["space-platform-foundation"]=500,["stone-wall"]=150,["fast-transport-belt"]=100,["fast-underground-belt"]=30,["splitter"]=4,
 ["inserter"]=30,["fast-inserter"]=30,["bulk-inserter"]=6,["long-handed-inserter"]=10,["gun-turret"]=8,["rocket-turret"]=5,["asteroid-collector"]=8,["pipe"]=40,["pipe-to-ground"]=8,
 ["medium-electric-pole"]=15,["solar-panel"]=10,["crusher"]=2,["foundry"]=1,["chemical-plant"]=2,["assembling-machine-2"]=2,["heat-exchanger"]=1,["steam-turbine"]=1,["heat-pipe"]=4,["thruster"]=1,["pump"]=2,["storage-tank"]=1}
for n,c in pairs(load) do o[#o+1]=n.." "..h.insert{name=n,count=c} end
rcon.print("guns "..g.." rocket turrets "..r.." | slots "..#h.get_inventory(defines.inventory.hub_main).." free "..h.get_inventory(defines.inventory.hub_main).count_empty_stacks().." weight "..s.platform.weight)
