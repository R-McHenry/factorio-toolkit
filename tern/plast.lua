-- every refinery, chemical plant and pumpjack: recipe, status, products made, fluids held; and the tanks
local s=game.surfaces[1]; local N={} for k,v in pairs(defines.entity_status) do N[v]=k end
for _,n in ipairs{"pumpjack","oil-refinery","chemical-plant","storage-tank"} do
  for _,e in pairs(s.find_entities_filtered{name=n,force="player"}) do
    local f={} for k,v in pairs(e.get_fluid_contents()) do f[#f+1]=k.."="..math.floor(v) end
    local ok,r=pcall(function() return e.get_recipe() end)
    local it={} pcall(function() for _,q in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do it[#it+1]=q.name.."="..q.count end end)
    local p=0 pcall(function() p=e.products_finished end)
    rcon.print(n.." "..e.position.x..","..e.position.y.." "..(ok and r and r.name or "-").." "..(N[e.status] or "?").." made "..tostring(p).." "..table.concat(f," ").." | "..table.concat(it," "))
  end
end
