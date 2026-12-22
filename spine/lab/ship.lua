-- each platform in a line: where, which stop, its magazines, how many of its requests are short
for _, p in pairs(game.forces.player.platforms) do
  if p.hub then
    local o, sh, n = {}, 0, 0
    for _, i in pairs(p.hub.get_inventory(1).get_contents()) do o[i.name] = i.count end
    for _, s in pairs(p.hub.get_logistic_sections().sections) do for _, f in pairs(s.filters) do if f.value then n = n + 1 if (o[f.value.name] or 0) < (f.min or 0) then sh = sh + 1 end end end end
    rcon.print(string.format("%.1f min %s state %d at %s stop %s dist %s speed %.0f mags %d ice %d short %d of %d", game.tick / 3600, p.name, p.state, tostring(p.space_location and p.space_location.name),
      tostring(p.schedule and p.schedule.current), tostring(p.distance and math.floor(p.distance * 100)), p.speed * 60, o["firearm-magazine"] or 0, o.ice or 0, sh, n))
  end
end
