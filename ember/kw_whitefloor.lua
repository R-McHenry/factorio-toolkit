-- Use normal connected tile orders for the narrow voids between the science
-- belts and machines. This also leaves a supported spine for the later tanks.
local f=game.forces.player
local s=game.surfaces['platform-1']
local tile='space-platform-foundation'
local out={tick=game.tick,existing=0,ordered=0,waiting=0,blocked=0,lines={}}
local function known(x,y)
  return s.get_tile(x,y).name==tile or s.count_entities_filtered{position={x+.5,y+.5},type='tile-ghost',force=f,limit=1}>0
end
for y=2,23 do
  for _,x in ipairs{0,-1,1,-2,2,-3,3,-4,4,-5,-6} do
    if s.get_tile(x,y).name==tile then out.existing=out.existing+1
    elseif known(x,y) then out.waiting=out.waiting+1
    elseif ARGS.words[1]=='build' and (known(x,y-1) or known(x-1,y) or known(x+1,y)) then
      local g=s.create_entity{name='tile-ghost',inner_name=tile,force=f,position={x,y}}
      if g then out.ordered=out.ordered+1 else out.blocked=out.blocked+1 end
    end
  end
  local row=''
  for x=-6,4 do row=row..(s.get_tile(x,y).name==tile and '#' or known(x,y) and '+' or '.') end
  out.lines[#out.lines+1]=row
end
out.machines={}
for _,e in pairs(s.find_entities_filtered{type='assembling-machine',force=f}) do
  local recipe=e.get_recipe()
  local key=recipe and recipe.name or e.name
  out.machines[key]=(out.machines[key] or 0)+e.products_finished
end
out.filters={}
for _,e in pairs(s.find_entities_filtered{name='asteroid-collector',force=f}) do
  local kind=e.position.x<0 and 'oxide' or (e.position.x>2 and 'carbonic' or 'metallic')
  local id=kind..'-asteroid-chunk'
  local ok=pcall(function() e.set_filter(1,id) end)
  local readable,v=pcall(function() return e.get_filter(1) end)
  out.filters[kind]={written=ok,read=readable,filter=readable and v or nil}
end
rcon.print(helpers.table_to_json(out))
