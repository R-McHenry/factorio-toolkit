local s=game.surfaces[1] game.forces.player.technologies['land-mine'].researched=true
local e=s.find_entities_filtered{name="spidertron"}[1] e.teleport({28,33}) local i=e.get_inventory(defines.inventory.spider_trunk) i.clear() i.insert{name="construction-robot",count=20} i.insert{name="land-mine",count=300}
