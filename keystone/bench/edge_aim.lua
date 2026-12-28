-- a player's clicks: the turrets told what to shoot at (a paste over the standing ship clears this). ARGS: surface
local s=game.surfaces[ARGS.words[1]]
local function aim(e,sizes) local i=1 for _,z in ipairs(sizes) do for _,k in ipairs{"metallic","carbonic","oxide"} do e.set_priority_target(i,z.."-"..k.."-asteroid") i=i+1 end end e.ignore_unprioritised_targets=true end
local g,r=0,0
for _,e in pairs(s.find_entities_filtered{name="gun-turret"}) do aim(e,{"small","medium"}) g=g+1 end
for _,e in pairs(s.find_entities_filtered{name="rocket-turret"}) do aim(e,{"big"}) r=r+1 end
local rg=0 for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do aim(e,{"huge","big"}) rg=rg+1 end
rcon.print("guns "..g.." rocket turrets "..r.." railguns "..rg)
