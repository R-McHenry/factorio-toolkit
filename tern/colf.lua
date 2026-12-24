local s=game.surfaces["platform-1"] local e=s.find_entities_filtered{name="asteroid-collector"}[1]


for _,c in pairs(s.find_entities_filtered{name="asteroid-collector"}) do local o={} for k=1,c.get_max_inventory_index() do local v=c.get_inventory(k) if v then o[#o+1]=k..":"..#v..":"..serpent.line(v.get_contents()) end end rcon.print(c.position.x..","..c.position.y.." "..table.concat(o," ")) end
local inv=game.create_inventory(1) inv[1].set_stack("blueprint") inv[1].create_blueprint{surface=s,force="player",area={{e.position.x-1,e.position.y-1},{e.position.x+1,e.position.y+1}}} rcon.print(serpent.line(inv[1].get_blueprint_entities())) inv.destroy()
