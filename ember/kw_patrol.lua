-- One plan invocation, no saved controller. Only construction ghosts are ordered.
-- The same coordinates used to compile the FK lines drive the completion report.
local s,f=game.surfaces.nauvis,game.forces.player
local hull={{-212,-332},{250,-332},{378,-204},{415,-204},{508,-297},{548,-297},{606,-239},{606,170},{510,266},{-210,266},{-310,166},{-310,-234}}
local tiles={{{-868684,12288,155},{1031862,8194,64},{1560372,12288,3},{1593140,12288,6},{1662772,12288,4},{1707826,8190,23},{1892101,8190,24},{2092759,12288,3},{2125527,12288,7},{2207447,12288,4},{2252505,8194,29},{2481940,3,34},{2482041,3,68},{2482244,3,35},{2474156,-8190,48},{2076938,-12288,240},{-868088,-8194,50},{-1269597,-3,33},{-1269695,-3,67},{-1269895,-3,34},{-1261804,8190,48}},{{-860490,12288,77},{81590,12288,77},{1023671,8194,64},{1552182,12288,13},{1707829,8190,23},{1896200,4094,2},{1908484,8190,22},{2088665,12288,13},{2244314,8194,15},{2363127,8194,14},{2473747,3,136},{2470058,-8190,24},{2277593,-8190,24},{2081032,-12288,120},{610568,-12288,120},{-859897,-8194,25},{-1060650,-8194,25},{-1261404,-3,133},{-1257706,8190,24},{-1061145,4094,2},{-1048861,8190,23}},{{-860488,12288,77},{81592,12288,77},{1023674,8194,64},{1552184,12288,7},{1634104,12288,7},{1716022,8190,23},{1900297,8190,24},{2100955,12288,12},{2244317,8194,28},{2465558,3,135},{2457770,-8190,47},{2068742,-12288,119},{610566,-12288,120},{-859900,-8194,49},{-1253215,-3,132},{-1245418,8190,47}},{{-856390,12288,153},{1019579,8194,64},{1543994,12288,14},{1711929,8190,23},{1900300,4094,2},{1912584,8190,22},{2096861,12288,12},{2240222,8194,27},{2457365,3,135},{2453673,-8190,46},{2076932,-12288,239},{-855805,-8194,48},{-1245021,-3,132},{-1241321,8190,47}}}
local function inside(p)
  local odd=false
  local a=hull[#hull]
  for _,b in ipairs(hull) do
    if (a[2]>p.y)~=(b[2]>p.y) and p.x<a[1]+(b[1]-a[1])*(p.y-a[2])/(b[2]-a[2]) then odd=not odd end
    a=b
  end
  return odd
end
local function key(p) return math.floor(p.x)*4096+math.floor(p.y) end
local out={patrol=true,at=game.tick,rows={0,0,0,0},missing=0,nests={},worms={},units=0,volley=0}
local active={}
for _,e in pairs(s.find_entities_filtered{name="land-mine",force=f}) do active[key(e.position)]=true end
for i,r in ipairs(tiles) do
  for _,run in ipairs(r) do
    local k=run[1]
    for j=1,run[3] do
      if active[k] then out.rows[i]=out.rows[i]+1 else out.missing=out.missing+1 end
      k=k+run[2]
    end
  end
end
local targets={}
for _,e in pairs(s.find_entities_filtered{force="enemy",type={"unit-spawner","turret","unit"},area={{-311,-333},{608,268}}}) do
  local p=e.position
  if inside(p) then
    if e.type=="unit" then out.units=out.units+1
    else
      local row=e.type=="turret" and out.worms or out.nests
      row[#row+1]={math.floor(p.x),math.floor(p.y)}
    end
    targets[#targets+1]=e
  end
end
out.closed=out.missing==0 and #out.nests+#out.worms+out.units==0
local function finish() rcon.print(helpers.table_to_json(out)) end
if #targets==0 or not f.technologies["land-mine"].researched then return finish() end
-- A survivor in a flight path has first claim on the next squad. A nest
-- cluster stays active while any enemy building is near a previous strike.
-- Recompute from the actual surface so the patrol needs no saved target.
local function box(t,r)
  local x,y=math.floor(t.x),math.floor(t.y)
  return {{x-r,y-r},{x+r+1,y+r+1}}
end
local rank={}
for _,e in ipairs(targets) do
  local t=e.position
  if e.type=="unit" then
    rank[e]=6
  else
    local worm=e.type=="turret"
    local traffic=worm and s.count_entities_filtered{force=f,area=box(t,28),
      type={"construction-robot","logistic-robot","roboport"},limit=1}>0
    local contact=s.count_entities_filtered{force=f,area=box(t,22),name="land-mine",limit=1}>0
    if traffic then rank[e]=1
    elseif contact then rank[e]=worm and 2 or 3
    else rank[e]=worm and 5 or 4 end
  end
end
table.sort(targets,function(a,b)
  if rank[a]~=rank[b] then return rank[a]<rank[b] end
  return key(a.position)<key(b.position)
end)
local ports=s.find_entities_filtered{force=f,type="roboport"}
for _,target in ipairs(targets) do
  local t=target.position
  local count=target.type=="unit" and 12 or 50
  -- A distant perimeter segment can have hundreds of pending mines.
  -- Avoid doubling a strike only in the square this volley will use.
  local incoming=s.count_entities_filtered{area=box(t,7),ghost_name="land-mine",force=f,limit=11}
  if incoming>10 and rank[target]<=3 then
    out.engaged={t.x,t.y}
    return finish()
  end
  if incoming<=10 then
    for _,port in pairs(ports) do
      local c=port.logistic_cell
      local net=c and c.transmitting and c.logistic_network
      if net and net.available_construction_robots>=count and net.get_item_count("land-mine")>=count and
         math.abs(port.position.x-t.x)<c.construction_radius+2 and math.abs(port.position.y-t.y)<c.construction_radius+2 then
        local spots={}
        for dx=-10,10 do for dy=-10,10 do
          local pos={x=math.floor(t.x)+dx+0.5,y=math.floor(t.y)+dy+0.5}
          if math.abs(port.position.x-pos.x)<c.construction_radius and math.abs(port.position.y-pos.y)<c.construction_radius
            and not active[key(pos)] and not s.find_entities_filtered{type="entity-ghost",position=pos,limit=1}[1]
            and s.can_place_entity{name="land-mine",position=pos,force=f} then
            spots[#spots+1]={p=pos,r=(pos.x-t.x)^2+(pos.y-t.y)^2}
          end
        end end
        if #spots>=count then
          table.sort(spots,function(a,b) if a.r==b.r then return key(a.p)<key(b.p) end return a.r<b.r end)
          for i=1,count do
            local g=s.create_entity{name="entity-ghost",inner_name="land-mine",position=spots[i].p,force=f,expires=false}
            if g then out.volley=out.volley+1 end
          end
          out.kind=target.type
          out.priority=rank[target]
          out.target={t.x,t.y}
          return finish()
        end
      end
    end
  end
end
finish()
