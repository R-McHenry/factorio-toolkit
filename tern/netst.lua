-- netst.lua ITEM...: per roboport network, what it holds, by what kind of chest; and robots
local s=game.surfaces[1]; local f=game.forces.player
for _,n in pairs(f.logistic_networks[s.name] or {}) do
  rcon.print("net cells "..#n.cells.." constr "..n.available_construction_robots.."/"..n.all_construction_robots.." log "..n.available_logistic_robots.."/"..n.all_logistic_robots)
  for _,i in pairs(ARGS.words) do
    local o={}
    for _,k in pairs{"providers","storages","requesters"} do local c=0 for _,e in pairs(n[k]) do local ok,v=pcall(function() return e.get_item_count(i) end) if ok then c=c+v end end o[#o+1]=k:sub(1,4).."="..c end
    rcon.print("  "..i.." total "..n.get_item_count(i).." "..table.concat(o," "))
  end
end
