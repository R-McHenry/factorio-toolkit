-- over Aquilo, for the way to the edge. Given: the research, and what Aquilo's rockets would bring up (the hub is topped
-- up to the list; the freight carried there has been taken out). A player's clicks: the recipe of the rounds machines.
-- ARGS: surface spares-json
local F=game.forces.player
local function res(n) local t=F.technologies[n] if t.researched then return end for p in pairs(t.prerequisites) do res(p) end t.researched=true end
res("stellar-discovery-solar-system-edge") res("railgun")
local s=game.surfaces[ARGS.words[1]] local h=s.platform.hub.get_inventory(defines.inventory.hub_main)
h.remove{name="steel-plate",count=1000000}
local got={}
for n,c in pairs(helpers.json_to_table(ARGS.words[2])) do local miss=c-h.get_item_count(n) if miss>0 then got[n]=h.insert{name=n,count=miss} end end
local m=0 local cells={{6,108},{6,112}}
for _,e in pairs(s.find_entities_filtered{type="assembling-machine"}) do
  local x,y=math.floor(e.position.x+13),math.floor(e.position.y+111)
  if x==6 and (y==108 or y==112) then e.set_recipe("railgun-ammo") m=m+1 end end
rcon.print(helpers.table_to_json{tick=game.tick,loaded=got,recipes=m,free=h.count_empty_stacks(),slots=#h,weight=s.platform.weight})
