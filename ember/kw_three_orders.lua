-- Cancel duplicate delivery orders on the specific machines inspected at 3h.
-- Only edit the order list. Keep removal requests, other items and stock.
local s,f=game.surfaces.nauvis,game.forces.player
local cut={
  {-34,-23,"pipe","iron-plate",60},
  {22,56,"underground-belt","iron-plate",40},
  {0,-34,"battery","iron-plate",30},
  {-14,46,"fast-inserter","iron-plate",20},
  {0,6,"long-handed-inserter","iron-gear-wheel",0},
  {5,25,"automation-science-pack","iron-gear-wheel",20},
  {13,25,"automation-science-pack","iron-gear-wheel",20},
  {43,-25,"copper-cable","copper-plate",40}
}
local changes={}
for _,spec in ipairs(cut) do
  local x,y,recipe,item,cap=table.unpack(spec)
  for _,p in pairs(s.find_entities_filtered{type="item-request-proxy",force=f,position={x+.5,y+.5}}) do
    local e=p.proxy_target
    if e and e.valid and e.type=='assembling-machine' and e.get_recipe() and e.get_recipe().name==recipe then
      local keep,was,left={},0,cap
      for _,line in pairs(p.insert_plan or {}) do
        if line.id.name~=item then
          keep[#keep+1]=line
        else
          local spots={}
          for _,q in pairs(line.items.in_inventory or {}) do
            local n=q.count or 1
            was=was+n
            if left>0 then
              q.count=math.min(left,n)
              left=left-q.count
              spots[#spots+1]=q
            end
          end
          if #spots>0 then
            line.items.in_inventory=spots
            keep[#keep+1]=line
          end
        end
      end
      if was>cap then
        p.insert_plan=keep
        changes[#changes+1]={x,y,item,was,cap}
      end
    end
  end
end
rcon.print(helpers.table_to_json{reduced=changes})
