-- BENCH ONLY: does a hand fill the spider's trunk where it stands?
local s=game.surfaces[1] local sp=s.find_entities_filtered{type='spider-vehicle'}[1]
if ARGS.words[1]=='set' then
 rcon.print('spider at '..sp.position.x..','..sp.position.y..' box '..serpent.line(sp.prototype.collision_box)..' sel '..serpent.line(sp.prototype.selection_box))
 local X,Y=300,150 for _,e in pairs(s.find_entities_filtered{area={{X-12,Y-12},{X+12,Y+12}},type={'tree','simple-entity','cliff'}}) do e.destroy() end
 sp.teleport({X,Y})
 for i,d in ipairs{{2,0,4},{-2,0,12},{0,2,8},{0,-2,0}} do local hx,hy=X+d[1]*0.75+(d[1]~=0 and 0.5*d[1]/2 or 0),Y end
 local function put(dx,dy,dir) local h=s.create_entity{name='burner-inserter',position={X+dx,Y+dy},direction=dir,force='player'} h.get_fuel_inventory().insert('coal') return h end
 -- hands at one and at two tiles from its middle, a chest beyond each
 local a=put(1.5,0.5,defines.direction.east) local c=s.create_entity{name='steel-chest',position={X+2.5,Y+0.5},force='player'} c.insert{name='transport-belt',count=400}
 local a2=put(-2.5,0.5,defines.direction.west) local c2=s.create_entity{name='steel-chest',position={X-3.5,Y+0.5},force='player'} c2.insert{name='small-electric-pole',count=400}
 local a3=put(0.5,2.5,defines.direction.south) local c3=s.create_entity{name='steel-chest',position={X+0.5,Y+3.5},force='player'} c3.insert{name='rocket',count=100}
end
local inv=sp.get_inventory(defines.inventory.spider_trunk) local am=sp.get_inventory(defines.inventory.spider_ammo)
rcon.print('trunk belts '..inv.get_item_count('transport-belt')..' poles '..inv.get_item_count('small-electric-pole')..' rockets '..inv.get_item_count('rocket')..' tubes '..(am and am.get_item_count('rocket') or -1)..' at '..sp.position.x..','..sp.position.y)
for _,h in pairs(s.find_entities_filtered{name='burner-inserter',position={300,150},radius=8}) do rcon.print(h.position.x..','..h.position.y..' target '..(h.drop_target and h.drop_target.name or 'nil')..' held '..(h.held_stack.valid_for_read and h.held_stack.name or '-')..' status '..h.status) end
