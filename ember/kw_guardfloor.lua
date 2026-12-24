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
-- Plug the pockets between turrets without closing the collector mouths.
for y=-3,-11,-1 do
  for _,side in ipairs{-1,1} do
    for i=6,13 do
      local x=(side<0 and -i-1 or i)
      if not laid(x,y) and not pending(x,y)
         and (laid(x,y+1) or pending(x,y+1) or laid(x-side,y) or pending(x-side,y)) then
        local g=s.create_entity{name='tile-ghost',inner_name=tile,position={x,y},force=f}
        if g then out.placed=out.placed+1 end
      end
    end
  end
end
rcon.print(helpers.table_to_json(out))
