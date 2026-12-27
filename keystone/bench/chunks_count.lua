-- the bench only: what every platform's collectors hold, emptied as it is read, one JSON line.
-- ARGS words: ID:DIST:SWEEP (DIST puts a platform back on its way, - leaves it; SWEEP 1 deletes the asteroids that need shooting)
local F, want, out = game.forces.player, {}, {}
for _, w in ipairs(ARGS.words) do local a, b, c = w:match("([^:]+):([^:]+):([^:]+)") want[a] = {d = tonumber(b), sweep = c == "1"} end
for _, p in pairs(F.platforms) do local cfg = want[p.name] if cfg then
  local o = {c = {metallic = 0, carbonic = 0, oxide = 0, promethium = 0}, full = 0, dead = 0, v = p.speed * 60, d = p.space_connection and p.distance or -1}
  for _, e in pairs(p.surface.find_entities_filtered{name = "asteroid-collector"}) do
    local inv = e.get_inventory(defines.inventory.chest)
    if inv.count_empty_stacks() < 3 then o.full = o.full + 1 end
    for _, i in pairs(inv.get_contents()) do local k = i.name:match("(%a+)%-asteroid%-chunk") if k then o.c[k] = o.c[k] + i.count end end
    inv.clear()
    if e.energy == 0 then o.dead = o.dead + 1 end
  end
  local st, kills = F.get_kill_count_statistics(p.surface), {}
  for name, v in pairs(st.input_counts) do kills[name] = v end
  o.kills = kills
  o.tiles = p.surface.count_tiles_filtered{name = "space-platform-foundation"}
  o.turrets = p.surface.count_entities_filtered{type = {"ammo-turret"}}
  o.around = #p.find_asteroid_chunks_filtered{}
  o.ast = p.surface.count_entities_filtered{type = "asteroid"}
  if cfg.sweep then for _, a in pairs(p.surface.find_entities_filtered{type = "asteroid"}) do a.destroy() end end
  if cfg.d and p.space_connection then p.distance = cfg.d end
  out[p.name] = o
end end
rcon.print(helpers.table_to_json(out))
