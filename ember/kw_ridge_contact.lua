-- Emergency infill at a breach. Normal construction ghosts only.
-- Stop issuing orders as soon as the eastern ridge clears.
local s,f=game.surfaces.nauvis,game.forces.player
local mode=ARGS and ARGS.words and ARGS.words[1]
local south=mode=="south"
local y0,y1=south and -26 or -77,south and 45 or -9
local x0,x1=237,315
if mode=="coalend" then x0,x1,y0,y1=-187,-141,46,125 end
if mode=="westcoal" then x0,x1,y0,y1=-150,22,68,140 end
if mode=="core" then x0,x1,y0,y1=-83,82,-53,70 end
if mode=="pit" then x0,x1,y0,y1=481,568,-171,-114 end
if mode=="mill" then x0,x1,y0,y1=267,457,-121,-37 end
if mode=="works" then x0,x1,y0,y1=174,375,-36,150 end
if mode=="skirt" then x0,x1,y0,y1=230,366,160,254 end
if mode=="oil" then x0,x1,y0,y1=120,222,112,272 end
if mode=="steam" then x0,x1,y0,y1=-10,126,58,138 end
local a=s.find_entities_filtered{force="enemy",type="unit",area={{x0,y0},{x1,y1}}}
if #a==0 then return end
local n=0
local candidate={}
for x=x0,x1 do for y=y0,y1 do
  local p={x=x+0.5,y=y+0.5}
  local best=81
  for _,e in ipairs(a) do
    best=math.min(best,(e.position.x-p.x)^2+(e.position.y-p.y)^2)
  end
  if best<26 and not s.find_entities_filtered{position=p,type="entity-ghost",limit=1}[1]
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
rcon.print(helpers.table_to_json({ridge=#a,infill=n}))
