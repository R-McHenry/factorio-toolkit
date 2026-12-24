-- Emergency infill at a breach. Normal construction ghosts only.
-- Stop issuing orders as soon as the pit clears.
local s,f=game.surfaces.nauvis,game.forces.player
local a=s.find_entities_filtered{force="enemy",type="unit",area={{-169,58},{-124,100}}}
if #a==0 then return end
local n=0
local candidate={}
for x=-160,-139 do for y=64,94 do
  local p={x=x+0.5,y=y+0.5}
  local best=81
  for _,e in ipairs(a) do
    best=math.min(best,(e.position.x-p.x)^2+(e.position.y-p.y)^2)
  end
  if best<64 and not s.find_entities_filtered{position=p,type="entity-ghost",limit=1}[1]
    and s.can_place_entity{name="land-mine",position=p,force=f} then
    candidate[#candidate+1]={p=p,r=best}
  end
end end
table.sort(candidate,function(a,b)
  if a.r~=b.r then return a.r<b.r end
  if a.p.x~=b.p.x then return a.p.x<b.p.x end
  return a.p.y<b.p.y
end)
for i=1,math.min(#candidate,24) do
  if s.create_entity{name="entity-ghost",inner_name="land-mine",force=f,position=candidate[i].p,expires=false} then n=n+1 end
end
rcon.print(helpers.table_to_json({pit=#a,infill=n}))
