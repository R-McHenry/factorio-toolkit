-- the bench only: the starting load put into the hub: magazines and the spare parts the hub rebuilds from. ARGS: surface
local s=game.surfaces[ARGS.words[1]]
local h=s.platform.hub local o={}
for n,c in pairs{["firearm-magazine"]=400,["space-platform-foundation"]=200,["stone-wall"]=60,["transport-belt"]=50,["fast-transport-belt"]=30,
  ["inserter"]=15,["bulk-inserter"]=3,["fast-inserter"]=3,["gun-turret"]=5,["asteroid-collector"]=5,["pipe"]=20,["pipe-to-ground"]=4,["medium-electric-pole"]=10,
  ["solar-panel"]=5,["underground-belt"]=6,["splitter"]=2,["fast-splitter"]=1,["electric-furnace"]=2,["crusher"]=1} do o[#o+1]=n.." "..h.insert{name=n,count=c} end
rcon.print(table.concat(o,", ").." | slots "..#h.get_inventory(defines.inventory.hub_main))
