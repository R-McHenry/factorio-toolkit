local s=game.surfaces[1]
for _,e in pairs(s.find_entities_filtered{force="player",type={"container","logistic-container","spider-vehicle","roboport"}}) do
 for i=1,8 do local inv=e.get_inventory(i); if inv and not inv.is_empty() then local t={} for _,c in pairs(inv.get_contents()) do t[#t+1]=c.name.."="..c.count end rcon.print(e.name.." "..e.position.x..","..e.position.y.." inv"..i..": "..table.concat(t," ")) end end end
