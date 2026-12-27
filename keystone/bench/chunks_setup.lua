-- the bench only: all research, damage high enough that turrets stop everything, and no platforms left from before
local F = game.forces.player
F.research_all_technologies()
for _, t in ipairs{"physical-projectile-damage-7", "stronger-explosives-7", "refined-flammables-7", "railgun-damage-1", "railgun-shooting-speed-1"} do
  local x = F.technologies[t] if x then x.level = x.level + 15 end end
for _, p in pairs(F.platforms) do p.destroy(1) end
rcon.print("cleared")
