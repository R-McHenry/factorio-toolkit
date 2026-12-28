-- what stands: machines with their status and inventories, hands that hold something. ARGS: surface
local s=game.surfaces[ARGS.words[1]]
local function st(e) for k,v in pairs(defines.entity_status) do if v==e.status then return k end end return "?" end
local function at(e) return math.floor(e.position.x+13)..","..math.floor(e.position.y+111) end
local o={}
for _,e in pairs(s.find_entities_filtered{type={"assembling-machine","furnace","reactor"}}) do
  local t=e.name.."@"..at(e).." "..st(e)
  if e.type~="reactor" then
  local i=e.get_inventory(defines.inventory.crafter_input) if i then for _,c in pairs(i.get_contents()) do t=t.." i:"..c.name.."="..c.count end end
  local ou=e.get_inventory(defines.inventory.crafter_output) if ou then for _,c in pairs(ou.get_contents()) do t=t.." o:"..c.name.."="..c.count end end
  else local i=e.get_fuel_inventory() for _,c in pairs(i.get_contents()) do t=t.." fuel="..c.count end end
  for n,v in pairs(e.get_fluid_contents()) do t=t.." f:"..n.."="..math.floor(v) end
  o[#o+1]=t end
for _,b in pairs(s.find_entities_filtered{type={"transport-belt","underground-belt","splitter"}}) do
  local w=at(b) for _,q in ipairs{"7,31","13,31","21,31","12,37","12,25","18,25","28,89","15,34","26,30","10,95","8,82","11,118","12,113","19,118"} do if w==q then
   local t="belt "..w for l=1,b.get_max_transport_line_index() do for _,c in pairs(b.get_transport_line(l).get_contents()) do t=t.." l"..l..":"..c.name.."="..c.count end end o[#o+1]=t end end end
rcon.print(table.concat(o,"\n"))
