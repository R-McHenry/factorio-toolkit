-- a ship's schedule as it stands: lab/sched.lua NAME
for _, p in pairs(game.forces.player.platforms) do if p.name == ARGS.words[1] then
  local s = p.schedule
  rcon.print("at " .. tostring(p.space_location and p.space_location.name) .. " current " .. tostring(s and s.current) .. " paused " .. tostring(p.paused))
  for i, r in pairs(s and s.records or {}) do rcon.print(i .. " " .. r.station .. (r.temporary and " temporary" or "") .. (r.created_by_interrupt and " interrupt" or "") .. " " .. serpent.line(r.wait_conditions):sub(1, 500)) end
end end
