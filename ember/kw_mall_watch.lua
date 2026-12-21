-- Inspect the physical machines on Nauvis, independent of global production totals.
local s=game.surfaces.nauvis
local report={minute=game.tick/3600,benches={},relays={},technology={}}
local names={}
for k,v in pairs(defines.entity_status) do names[v]=k end
for _,e in pairs(s.find_entities_filtered{force="player",type={"assembling-machine","roboport"}}) do
 local x,y=math.floor(e.position.x),math.floor(e.position.y)
 local key=x..","..y
 if e.type=="roboport" then
  report.relays[key]=e.logistic_cell.transmitting
 elseif (x>=89 and x<=141 and y>=62 and y<=130) or (x>=-4 and x<=29 and y>=-4 and y<=35) then
  local recipe=e.get_recipe()
  if recipe then
   report.benches[key]={recipe.name,e.products_finished,names[e.status] or "unknown"}
  end
 end
end
for _,name in pairs({"logistics-2","bulk-inserter","logistics-3","stack-inserter"}) do
 local t=game.forces.player.technologies[name]
 local deps={}
 for k,u in pairs(t.prerequisites) do if not u.researched then table.insert(deps,k) end end
 report.technology[name]={t.researched,deps}
end
rcon.print(helpers.table_to_json({workshop=report}))
