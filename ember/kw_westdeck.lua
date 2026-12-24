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
-- Bridge the gap to the western solar panels beside the smelter.
local function place(x,y)
  if laid(x,y) or pending(x,y) then return end
  for _,delta in ipairs{{1,0},{-1,0},{0,1},{0,-1}} do
    local u,v=x+delta[1],y+delta[2]
    if laid(u,v) or pending(u,v) then
      if s.create_entity{name='tile-ghost',inner_name=tile,position={x,y},force=f} then
        out.placed=out.placed+1
      end
      return
    end
  end
end
for y=-2,2 do for x=-5,-12,-1 do place(x,y) end end
out.left={}
for _,e in pairs(s.find_entities_filtered{force=f,type='tile-ghost'}) do
  table.insert(out.left,{math.floor(e.position.x),math.floor(e.position.y)})
end
rcon.print(helpers.table_to_json(out))
