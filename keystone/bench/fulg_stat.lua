-- the bench only: one line. ARGS: "empty" to take what the drain chests hold (counted as got.ITEM), else they are left.
-- tick, made.X/used.X since the start, got.X (emptied this call), st.MACHINE:STATUS, mw (power drawn now)
local s, F = game.planets.fulgora.surface, game.forces.player
local out = {"tick=" .. game.tick}
local ist, fst = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
for n, v in pairs(ist.input_counts) do out[#out + 1] = "made." .. n .. "=" .. v end
for n, v in pairs(fst.input_counts) do out[#out + 1] = "made." .. n .. "=" .. math.floor(v) end
for n, v in pairs(ist.output_counts) do out[#out + 1] = "used." .. n .. "=" .. v end
for n, v in pairs(fst.output_counts) do out[#out + 1] = "used." .. n .. "=" .. math.floor(v) end
if ARGS.words[1] == "empty" then
  local got = {}
  for _, c in pairs(s.find_entities_filtered{name = "steel-chest", area = {{840, -160}, {1160, 160}}}) do
    local inv = c.get_inventory(defines.inventory.chest)
    for _, i in pairs(inv.get_contents()) do got[i.name] = (got[i.name] or 0) + i.count end
    inv.clear() end
  for n, v in pairs(got) do out[#out + 1] = "got." .. n .. "=" .. v end
end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local st = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "mining-drill"}, area = {{840, -160}, {1160, 160}}}) do
  local k = e.name .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1 end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
local hurt, gh = 0, 0
for _, e in pairs(s.find_entities_filtered{force = F, area = {{840, -160}, {1160, 160}}}) do
  if e.type == "entity-ghost" then gh = gh + 1 elseif e.health and e.max_health and e.health < e.max_health then hurt = hurt + 1 end end
out[#out + 1] = "hurt=" .. hurt out[#out + 1] = "ghosts=" .. gh
rcon.print(table.concat(out, " "))
