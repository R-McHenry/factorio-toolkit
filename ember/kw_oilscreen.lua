-- Backstop below the steam works and overlapping minefields on the oil road.
-- Only order legal ghosts in live construction range. Leave the wells and pipes intact.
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
for lane=0,3 do
  local shift=lane%2
  for x=125+shift,229,3 do post(x,254+lane*3) end
  for x=139+shift,220,3 do post(x,193+lane*3) end
  for y=121+shift,252,3 do post(128+lane*3,y) end
  for x=3+shift,124,3 do post(x,100+lane*2) end
  for x=43+shift,126,3 do post(x,128+lane*3) end
end
-- A group staging near 229,277 skirts the east end of the old curtain.
-- Bend the outer line north and stagger a second catch line at the oil road.
if ARGS and ARGS.words[1]=='hook' then
  for i=0,3 do
    for x=228+i%2,270,3 do post(x,254+3*i) end
    for j=1,12 do post(268-3*i,254-3*j+i%2) end
    for x=195+i%2,260,3 do post(x,228+3*i) end
    for x=215+i%2,263,3 do post(x,193+3*i) end
  end
end
-- A western approach can turn the outside corner toward the steam works.
-- Close the gap between the last pumpjack line and the northbound curtain.
if ARGS and ARGS.words[1]=='bend' then
  for lane=0,3 do
    for y=208+lane%2,255,3 do post(141+lane*3,y) end
    for x=140+lane%2,196,3 do post(x,238+3*lane) end
    for y=135+lane%2,191,3 do post(142+3*lane,y) end
    for x=85+lane%2,142,3 do post(x,112+3*lane) end
  end
end
rcon.print(helpers.table_to_json(out))
