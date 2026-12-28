-- the bench only: what one rock does to one railgun. ARGS: make | rock NAME | read
local F=game.forces.player
if ARGS.words[1]=="make" then
  for _,t in ipairs{"railgun","space-platform-thruster"} do local function res(n) local t=F.technologies[n] if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end res(t) end
  local p=F.create_space_platform{name="hit",planet="nauvis",starter_pack="space-platform-starter-pack"} p.apply_starter_pack() local s=p.surface
  local t={} for x=-40,40 do for y=-30,6 do t[#t+1]={name="space-platform-foundation",position={x,y}} end end s.set_tiles(t)
  for i,x in ipairs{-35,-25,-15,-5,7,17,27,35} do s.create_entity{name="railgun-turret",position={x+.5,-27.5},force=F} end
  rcon.print(s.name) return end
local s=game.surfaces[ARGS.words[2]]
if ARGS.words[1]=="rock" then local i=tonumber(ARGS.words[4]) local x=({-35,-25,-15,-5,7,17,27,35})[i]
  s.create_entity{name=ARGS.words[3],position={x+.5,-38},velocity={0,0.25}} return end
local o={} for _,e in pairs(s.find_entities_filtered{name="railgun-turret"}) do o[#o+1]=math.floor(e.position.x).." "..e.health end
local a={} for _,e in pairs(s.find_entities_filtered{type="asteroid"}) do a[#a+1]=e.name.." "..math.floor(e.position.x)..","..math.floor(e.position.y).." hp "..e.health end
rcon.print("railguns "..table.concat(o," | ").."  rocks "..table.concat(a," | "))
