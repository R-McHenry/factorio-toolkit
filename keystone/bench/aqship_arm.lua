-- after the paste: the load put into the hub (aqship_spares.json: spares
-- it rebuilds from, fuel cells; no rounds, rockets or fluid). ARGS: surface spares-json
local s=game.surfaces[ARGS.words[1]]
local h=s.platform.hub local o={}
local load=helpers.json_to_table(ARGS.words[2])
for n,c in pairs(load) do o[#o+1]=n.." "..h.insert{name=n,count=c} end
rcon.print("slots "..#h.get_inventory(defines.inventory.hub_main).." free "..h.get_inventory(defines.inventory.hub_main).count_empty_stacks().." weight "..s.platform.weight)
