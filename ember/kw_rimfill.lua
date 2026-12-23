-- Read the actual deck, then offer only connected foundation ghosts.
-- Each tile still has to be supplied to the hub by rocket.
local s=game.surfaces['platform-1']
local f=game.forces.player
local tile='space-platform-foundation'
local out={tick=game.tick,before={},placed=0}
local function laid(x,y) return s.get_tile(x,y).name==tile end
local function pending(x,y)
  local g=s.find_entities_filtered{type="tile-ghost",position={x+.5,y+.5},force=f,limit=1}
  return g[1]~=nil
end
for y=-12,-4 do
  local row=""
  for x=-4,4 do row=row..(laid(x,y) and '#' or pending(x,y) and '+' or '.') end
  out.before[#out.before+1]=row
end
if ARGS.words[1]=='fill' then
  for y=-5,-11,-1 do
    local width=(y<=-10 and 4 or 3)
    for x=-width,width do
      if not laid(x,y) and not pending(x,y) and (laid(x,y+1) or pending(x,y+1)) then
        local order=s.create_entity{name='tile-ghost',inner_name=tile,position={x,y},force=f}
        if order then out.placed=out.placed+1 end
      end
    end
  end
end
-- A single-entity planner paste would bypass delivery. Request only ghosts
-- on the exposed lip, then let the platform request the actual collectors.
local name='asteroid-collector'
if ARGS.words[1]=='order' then
  out.requested=0
  for _,x in ipairs{0,-3,3} do
    local pos={x+.5,-10.5}
    local spec={name='entity-ghost',inner_name=name,position=pos,direction=defines.direction.north,force=f}
    -- Test the collector itself. The generic ghost check expects three
    -- rows of deck, which conflicts with the empty leading row on this machine.
    local fits=s.can_place_entity{name=name,position=pos,direction=spec.direction,
                                  force=f,build_check_type=defines.build_check_type.manual}
    local occupied=s.count_entities_filtered{position=pos,ghost_name=name,force=f}>0
    out[tostring(x)]={fits=fits,occupied=occupied}
    if fits and not occupied then
      local ghost=s.create_entity(spec)
      if ghost then out.requested=out.requested+1 end
    end
  end
end
out.collectors=s.count_entities_filtered{name=name,force=f}
out.waiting=s.count_entities_filtered{ghost_name=name,force=f}
out.tech=f.technologies['space-science-pack'].researched
rcon.print(helpers.table_to_json(out))
