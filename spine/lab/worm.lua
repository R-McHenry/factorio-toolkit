-- the bench only: a spider with mines and robots beside the tungsten on Vulcanus. ARGS: X Y
local s, f = game.surfaces.vulcanus, game.forces.player
f.research_all_technologies()
for _, t in pairs(f.technologies) do
  if t.name:find("^physical%-projectile%-damage%-[67]") or t.name:find("^weapon%-shooting%-speed%-[67]") or t.name:find("^stronger%-explosives%-[4-7]") then t.researched = false end
end
local sp = s.create_entity{name = "spidertron", position = {tonumber(ARGS.words[1]), tonumber(ARGS.words[2])}, force = f}
sp.grid.put{name = "fission-reactor-equipment"} for i = 1, 4 do sp.grid.put{name = "personal-roboport-equipment"} end
for _, e in pairs(sp.grid.equipment) do e.energy = e.max_energy end
sp.insert{name = "construction-robot", count = 40} sp.insert{name = "land-mine", count = 600}
sp.entity_label = "worm-spider"
rcon.print("mines " .. f.get_ammo_damage_modifier("landmine") .. " spider " .. sp.position.x .. "," .. sp.position.y)
