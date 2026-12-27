-- the bench only: which missing foundation tiles does the hub lay again? 32 sites, each a 5x5 of deck with its middle
-- cell taken out and ghosted; of the middle's eight neighbours some are taken out too (no ghost). ARGS: make|look [surface]
local F=game.forces.player
local FT="space-platform-foundation"
local O={{0,-1,"N"},{1,0,"E"},{0,1,"S"},{-1,0,"W"}} local D={{-1,-1},{1,-1},{1,1},{-1,1}}
local function at(i) local mask,diag=(i-1)%16,math.floor((i-1)/16) return mask,diag,-24+7*((i-1)%8),-34+6*math.floor((i-1)/8) end
if ARGS.words[1]=="make" then
  for _,t in ipairs{"construction-robotics","space-platform-thruster","logistics-2"} do local function res(n) local t=F.technologies[n] if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end res(t) end
  for _,p in pairs(F.platforms) do p.destroy(1) end
  local p=F.create_space_platform{name="pat",planet="nauvis",starter_pack="space-platform-starter-pack"} p.apply_starter_pack() local s=p.surface
  local t={} for x=-30,32 do for y=-38,8 do t[#t+1]={name=FT,position={x,y}} end end s.set_tiles(t)
  for i=1,32 do local mask,diag,x,y=at(i) local off={{name="empty-space",position={x,y}}}
    for k,o in ipairs(O) do if math.floor(mask/2^(k-1))%2==0 then off[#off+1]={name="empty-space",position={x+o[1],y+o[2]}} end end
    if diag==0 then for _,d in ipairs(D) do off[#off+1]={name="empty-space",position={x+d[1],y+d[2]}} end end
    s.set_tiles(off,true,false,false)
    s.create_entity{name="tile-ghost",inner_name=FT,position={x+.5,y+.5},force=F} end
  p.hub.get_inventory(defines.inventory.hub_main).insert{name=FT,count=100}
  rcon.print(s.name) return end
local s=game.surfaces[ARGS.words[2]]
for i=1,32 do local mask,diag,x,y=at(i) local n="" for k,o in ipairs(O) do n=n..(math.floor(mask/2^(k-1))%2==1 and o[3] or "-") end
  rcon.print("deck at "..n..(diag==1 and " +corners " or " no corners ")..(s.get_tile(x,y).name==FT and "laid" or "NOT laid")) end
