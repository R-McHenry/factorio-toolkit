-- an inserter's whole state at X Y
local w=ARGS.words local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{position={tonumber(w[1])+.5,tonumber(w[2])+.5},radius=0.6}) do
 if e.type=='inserter' then local f='' for i=1,5 do local x=e.get_filter(i) if x then f=f..' '..(x.name and (type(x.name)=='string' and x.name or x.name.name) or '?') end end
 rcon.print(e.name..' use_filters '..tostring(e.use_filters)..' filters'..f..' pick '..e.pickup_position.x..','..e.pickup_position.y..' drop '..e.drop_position.x..','..e.drop_position.y..' tgt '..(e.pickup_target and e.pickup_target.name or '-')..'>'..(e.drop_target and e.drop_target.name or '-')..' held '..(e.held_stack.valid_for_read and e.held_stack.name or '-'))
 elseif e.type=='assembling-machine' then local o='' for _,c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do o=o..' '..c.name..c.count end rcon.print(e.name..' '..e.get_recipe().name..' in'..o..' crafting '..tostring(e.is_crafting())) end end
