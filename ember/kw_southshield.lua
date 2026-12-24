-- Close the route from (-82,246) to the coal field. Inner rows can be
-- built from the old cells. Add the outer rows as the relays energize.
local s,f=game.surfaces.nauvis,game.forces.player
local ports=s.find_entities_filtered{name='roboport',force=f}
local seen={}
for _,m in pairs(s.find_entities_filtered{name='land-mine',force=f}) do
  seen[math.floor(m.position.x)*4096+math.floor(m.position.y)]=true
end
local out={at=game.tick,issued=0,standing=0,blocked=0,outside=0}
local function post(x,y)
  if seen[x*4096+y] then out.standing=out.standing+1 return end
  local pos={x=x+.5,y=y+.5}
  if not s.can_place_entity{name='land-mine',position=pos,force=f} or
      s.count_entities_filtered{type='entity-ghost',position=pos,limit=1}>0 then
    out.blocked=out.blocked+1 return
  end
  for _,p in pairs(ports) do
    local c=p.logistic_cell
    if c and c.transmitting and c.logistic_network and
       math.abs(p.position.x-pos.x)<c.construction_radius-1 and
       math.abs(p.position.y-pos.y)<c.construction_radius-1 then
      if s.create_entity{name='entity-ghost',inner_name='land-mine',position=pos,force=f,expires=false} then
        out.issued=out.issued+1
      end
      return
    end
  end
  out.outside=out.outside+1
end
local mode=ARGS.words[1]
if mode=='back' or mode=='both' then
  for i=0,3 do
    for x=-52+i%2,16,3 do post(x,96+3*i) end
    for x=-141+i%2,-42,3 do post(x,81+3*i) end
    for y=83+i%2,99,3 do post(-51+i*3,y) end
  end
end
if mode=='front' or mode=='both' then
  for i=0,3 do
    for x=-141+i%2,51,3 do post(x,121+3*i) end
    for y=80+i%2,121,3 do post(-139+3*i,y) end
    for x=-91+i%2,2,3 do post(x,109+2*i) end
  end
end
if mode=='coal' then
  -- The original arc crossed the east edge of the drills. Intercept
  -- attackers west of the end drill and close both corners.
  for i=0,4 do
    for y=47+i%2,118,3 do post(-180+i*3,y) end
    for x=-180+i%2,-138,3 do post(x,116+3*i) end
    for x=-180+i%2,-144,3 do post(x,45+3*i) end
  end
  for i=0,2 do
    for y=62+i%2,98,2 do post(-166+2*i,y) end
    for x=-165+i%2,-138,3 do post(x,101+3*i) end
  end
end
if mode=='western' then
  -- Join the two cleared nesting sites once the central outpost is powered.
  for i=0,3 do
    for y=5+i%2,151,3 do post(-387+3*i,y) end
    for x=-386+i%2,-341,3 do post(x,145+3*i) end
    for x=-386+i%2,-348,3 do post(x,5+3*i) end
  end
end
out.line=mode
out.relays={}
for _,p in pairs(ports) do
  if p.position.x<0 and p.position.x>-150 and p.position.y>74 then
    out.relays[#out.relays+1]={p.position.x,p.position.y,p.logistic_cell.transmitting}
  end
end
rcon.print(helpers.table_to_json(out))
