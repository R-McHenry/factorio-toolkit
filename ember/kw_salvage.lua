-- Recover spent assault fields behind the live perimeter.
-- Leave one mine in every four and keep all three external screens intact.
local s,f=game.surfaces.nauvis,game.forces.player
local count=0
for _,box in ipairs{
    {{165,-157},{205,-120}},
    {{323,174},{351,206}},
    {{302,222},{322,241}},
    {{446,-114},{464,-99}},
    {{421,71},{453,99}},
    {{481,-151},{518,-132}}
} do
  for _,e in pairs(s.find_entities_filtered{force=f,name="land-mine",area=box}) do
    local x,y=math.floor(e.position.x),math.floor(e.position.y)
    if (x+3*y)%4~=0 and e.order_deconstruction(f) then count=count+1 end
  end
end
rcon.print(helpers.table_to_json({recover=count}))
