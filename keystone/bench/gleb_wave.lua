-- the guard's test, ARGS: send N S [post] | look. send: at each roboport a wave of pentapods from 45 tiles off:
-- 3N small wrigglers, N small strafers, and S small stompers. look: what still lives of the wave, what of ours is
-- gone or hurt, and the turrets and ghosts.
local s, F = game.planets.gleba.surface, game.forces.player
if ARGS.words[1] == "send" then
  local n, st, c = tonumber(ARGS.words[2]), tonumber(ARGS.words[3]), 0
  for _, r in pairs(s.find_entities_filtered{name = "roboport", force = F}) do
    local at = {r.position.x, r.position.y - 45}
    for i = 1, 4 * n + st do
      local name = i <= 3 * n and "small-wriggler-pentapod" or (i <= 4 * n and "small-strafer-pentapod" or "small-stomper-pentapod")
      local p = s.find_non_colliding_position(name, {at[1] + (i % 5) * 2, at[2] + math.floor(i / 5) * 2}, 20, 1)
      local u = p and s.create_entity{name = name, position = p, force = "enemy"}
      if u then c = c + 1 local ok = pcall(function() u.commandable.set_command{type = defines.command.attack_area, destination = r.position, radius = 20, distraction = defines.distraction.by_enemy} end) end
    end
  end
  rcon.print("sent " .. c)
else
  local alive = s.count_entities_filtered{force = "enemy", type = {"unit", "spider-unit"}, area = {{-120, -300}, {120, 300}}}
  local o = {"alive " .. alive}
  for _, n in pairs{"gun-turret", "agricultural-tower", "roboport"} do o[#o + 1] = n .. " " .. s.count_entities_filtered{name = n, force = F} end
  o[#o + 1] = "ghosts " .. s.count_entities_filtered{type = "entity-ghost", force = F}
  local hurt = 0 for _, e in pairs(s.find_entities_filtered{force = F}) do if e.health and e.max_health and e.health < e.max_health then hurt = hurt + 1 end end
  o[#o + 1] = "hurt " .. hurt
  rcon.print(table.concat(o, ", "))
end
