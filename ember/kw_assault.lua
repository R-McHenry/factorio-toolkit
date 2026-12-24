-- Stay on one cluster through its final worm. Fighters must all be
-- available on the transmitting network and fly with real supplies.
local s,f=game.surfaces.nauvis,game.forces.player
local mode=ARGS and ARGS.words and ARGS.words[1]
local zones={
  {"gap",{{164,-157},{213,-119}}},
  {"west",{{-384,-42},{-325,32}}},
  {"southwest",{{-365,96},{-321,149}}},
  {"northwest",{{-271,-187},{-209,-111}}},
  {"north",{{62,-319},{117,-225}}},
  {"uranium",{{410,52},{472,112}}},
  {"headwaters",{{176,-284},{244,-239}}},
  {"inlet",{{302,155},{357,213}}},
  {"lakeside",{{264,269},{310,299}}},
  {"northmill",{{311,-222},{354,-175}}},
  {"oil",{{270,177},{343,270}}},
  {"icefield",{{462,-272},{491,-238}}},
  {"lagoon",{{577,36},{624,75}}},
  {"basin",{{475,-214},{531,-169}}},
  {"cliff",{{444,-115},{470,-80}}},
  {"shore",{{465,-63},{502,-21}}},
}
-- Dedicated follow-through after the western relay transmits. The first
-- wave left a spawning structure and a worm outside the previous cell.
if mode=='finishwest' then
  zones={{"western-tip",{{-397,114},{-341,175}}}}
end
if mode=='line' then
  zones={{"west-line",{{-395,-11},{-326,161}}}}
end
local out={at=game.tick,volley=0}
local function finish() rcon.print(helpers.table_to_json(out)) end
local function key(p) return math.floor(p.x)*4096+math.floor(p.y) end
local active={}
for _,e in pairs(s.find_entities_filtered{name="land-mine",force=f}) do active[key(e.position)]=true end
local targets
for _,z in ipairs(zones) do
  -- During cleanup a worm can keep replacement ghosts pending indefinitely.
  -- The slower sweep cadence reserves a new wave for the next live target.
  if mode~="sweep" and mode~="finishwest" and mode~="line" and s.count_entities_filtered{area=z[2],ghost_name="land-mine",force=f,limit=11}>10 then
    out.engaged=z[1]
    return finish()
  end
  local a=s.find_entities_filtered{area=z[2],force="enemy",type={"unit-spawner","turret"}}
  local ready=false
  for _,e in ipairs(a) do
    for _,port in pairs(s.find_entities_filtered{type="roboport",force=f,position=e.position,radius=78}) do
      local c=port.logistic_cell
      if c and c.transmitting and math.abs(port.position.x-e.position.x)<c.construction_radius
        and math.abs(port.position.y-e.position.y)<c.construction_radius then ready=true break end
    end
    if ready then break end
  end
  if ready then
    targets=a
    out.sector=z[1]
    out.remaining=#a
    break
  end
end
if not targets then out.noTargetInRange=true return finish() end
local rank={}
for _,e in ipairs(targets) do
  local p=e.position
  rank[e]=p.x^2+p.y^2
  if e.type=="turret" then rank[e]=rank[e]-100000 end
end
table.sort(targets,function(a,b)
  if rank[a]~=rank[b] then return rank[a]<rank[b] end
  return key(a.position)<key(b.position)
end)
local ports=s.find_entities_filtered{force=f,type="roboport"}
for _,target in ipairs(targets) do
  local t=target.position
  local count=50
  do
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
