-- The drills on an ore by forty-cell squares: how they stand, and what is left under them; and the furnaces that make its plate.   ore.lua copper-ore [copper-plate]
local ore, plate = ARGS.words[1], ARGS.words[2]
local s = game.surfaces.nauvis
local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local q = {}
for _, d in pairs(s.find_entities_filtered{type = "mining-drill"}) do
  local t = d.mining_target
  local r = s.count_entities_filtered{name = ore, position = d.position, radius = 3}
  if (t and t.name == ore) or r > 0 then
    local k = math.floor(d.position.x / 60) * 60 .. "," .. math.floor(d.position.y / 60) * 60
    q[k] = q[k] or {n = 0, left = 0}
    q[k].n = q[k].n + 1
    q[k][st[d.status]] = (q[k][st[d.status]] or 0) + 1
  end
end
for k, v in pairs(q) do rcon.print(k .. " " .. serpent.line(v)) end
if plate then
  local f = {}
  for _, e in pairs(s.find_entities_filtered{type = "furnace"}) do
    local r = e.get_recipe() or e.previous_recipe
    local n = r and (type(r.name) == "string" and r.name or r.name.name)
    if n == plate then
      local k = e.name .. " " .. math.floor(e.position.x / 20) * 20 .. "," .. math.floor(e.position.y / 60) * 60
      f[k] = f[k] or {}
      f[k][st[e.status]] = (f[k][st[e.status]] or 0) + 1
    end
  end
  for k, v in pairs(f) do rcon.print(k .. " " .. serpent.line(v)) end
end
