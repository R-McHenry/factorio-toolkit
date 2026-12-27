-- the bench only: the free paste lays deck under the collectors' mouths and then refuses them (a toolkit fault): lift it and revive them
local s=game.surfaces[ARGS.words[1]]
local t={}
for _,g in pairs(s.find_entities_filtered{type="entity-ghost"}) do
  local bb=g.bounding_box
  for x=math.floor(bb.left_top.x),math.floor(bb.right_bottom.x) do for y=math.floor(bb.left_top.y),math.floor(bb.right_bottom.y) do
    if x<=-16 or x>=15 or y<=-78 then t[#t+1]={name="empty-space",position={x,y}} end end end end
s.set_tiles(t)
local ok,no=0,0
for _,g in pairs(s.find_entities_filtered{type="entity-ghost"}) do local n=g.ghost_name local _,e=g.silent_revive() if e then ok=ok+1 else no=no+1 end end
rcon.print("cleared "..#t.." revived "..ok.." refused "..no)
