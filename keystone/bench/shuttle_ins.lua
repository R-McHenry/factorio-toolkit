-- the bench only: the starting load put into the hub: magazines and the spare parts the hub rebuilds from. ARGS: surface
local s=game.surfaces[ARGS.words[1]]
local h=s.platform.hub local o={}
for n,c in pairs{["firearm-magazine"]=400,["transport-belt"]=100,["fast-transport-belt"]=50,["inserter"]=20,["bulk-inserter"]=4,["long-handed-inserter"]=6,["fast-inserter"]=4,["gun-turret"]=6,["asteroid-collector"]=4,["pipe"]=20,["pipe-to-ground"]=4,["medium-electric-pole"]=10,["solar-panel"]=10,["underground-belt"]=10,["splitter"]=2,["fast-splitter"]=2,["space-platform-foundation"]=300,["stone-wall"]=100,["electric-furnace"]=2,["crusher"]=1} do o[#o+1]=n.." "..h.insert{name=n,count=c} end
rcon.print(table.concat(o,", "))
