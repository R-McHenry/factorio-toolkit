-- Read only. Keep the group location separate from the nest it left.
local s,f=game.surfaces.nauvis,game.forces.player
local out={tick=game.tick,nests={},worms={},groups={},scouts={},tech={},mines=0}
local groups={}
local function coord(p) return math.floor(p.x),math.floor(p.y) end
for _,e in pairs(s.find_entities_filtered{area={{-570,-510},{640,520}},force="enemy",type={"unit-spawner","turret","unit"}}) do
  local p=e.position
  local x,y=coord(p)
  if e.type=="unit" then
    local g=e.commandable and e.commandable.parent_group
    if g then
      local a,b=coord(g.position)
      groups[a..","..b]={a,b,g.state,#g.members}
    elseif x>-290 and x<455 and y>-266 and y<286 then
      local k=math.floor(x/16)*16 ..","..math.floor(y/16)*16
      out.scouts[k]=(out.scouts[k] or 0)+1
    end
  else
    local q=e.type=="turret" and out.worms or out.nests
    q[#q+1]={x,y,math.floor(s.get_pollution(p))}
  end
end
for _,v in pairs(groups) do table.insert(out.groups,v) end
for _,t in pairs(f.research_queue or {}) do table.insert(out.tech,t.name) end
for _,e in pairs(s.find_entities_filtered{force=f,type="spider-vehicle"}) do
  out.spider={e.position,e.get_inventory(defines.inventory.spider_trunk).get_contents()}
end
out.mines=s.count_entities_filtered{name="land-mine",force=f}
rcon.print(helpers.table_to_json(out))
