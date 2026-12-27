-- the bench only: the grids of what was pasted joined into one (a line of substations over each gap, the nearest first),
-- with a lightning rod beside each. The blocks are fed by nothing else. ARGS: x0 y0 x1 y1
local s, F = game.planets.fulgora.surface, game.forces.player
local a = {} for i, w in ipairs(ARGS.words) do a[i] = tonumber(w) end
local CU, n = defines.wire_connector_id.pole_copper, 0
local function join(p)
  for _, q in pairs(s.find_entities_filtered{type = "electric-pole", position = p.position, radius = 18}) do
    if q ~= p and q.electric_network_id ~= p.electric_network_id then q.get_wire_connector(CU, true).connect_to(p.get_wire_connector(CU, true)) end end end
for _ = 1, 60 do
  local nets, ids = {}, {}
  for _, p in pairs(s.find_entities_filtered{type = "electric-pole", area = {{a[1], a[2]}, {a[3], a[4]}}}) do
    local id = p.electric_network_id if not nets[id] then nets[id] = {} ids[#ids + 1] = id end table.insert(nets[id], p) end
  if #ids < 2 then break end
  table.sort(ids, function(x, y) return #nets[x] < #nets[y] end)
  local best
  for _, p in pairs(nets[ids[1]]) do for k = 2, #ids do for _, q in pairs(nets[ids[k]]) do
    local d = (p.position.x - q.position.x) ^ 2 + (p.position.y - q.position.y) ^ 2 if not best or d < best.d then best = {d = d, p = p, q = q} end end end end
  local d = math.sqrt(best.d) local reach = math.min(8, d / 2) local p, q = best.p.position, best.q.position
  local at = s.find_non_colliding_position("substation", {p.x + (q.x - p.x) * reach / d, p.y + (q.y - p.y) * reach / d}, 6, 1, true)
  if not at then break end
  local e = s.create_entity{name = "substation", position = at, force = F} join(e) n = n + 1
  local r = s.find_non_colliding_position("lightning-rod", at, 6, 1, true) if r then s.create_entity{name = "lightning-rod", position = r, force = F} end
end
local left, off = {}, 0
for _, p in pairs(s.find_entities_filtered{type = "electric-pole", area = {{a[1], a[2]}, {a[3], a[4]}}}) do left[p.electric_network_id] = true end
for _, m in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "mining-drill"}, area = {{a[1], a[2]}, {a[3], a[4]}}}) do if not m.is_connected_to_electric_network() then off = off + 1 end end
rcon.print("substations " .. n .. " grids left " .. table_size(left) .. " machines on none " .. off)
