-- bench: what robots and shipments would do for the Aquilo works. ARGS: floor | feed | look
local s, f = game.surfaces.aquilo, game.forces.player
local w = ARGS.words[1]
local function at(n, x, y) return s.find_entities_filtered{name = n, position = {x + 0.5, y + 0.5}, radius = 1.6}[1] end
if w == "clear" then
  for _, e in pairs(s.find_entities_filtered{force = "player"}) do e.destroy() end
  for _, e in pairs(s.find_entities_filtered{type = "simple-entity", area = {{-40, -40}, {110, 70}}}) do e.destroy() end
elseif w == "floor" then
  local n = 0
  for _, g in pairs(s.find_entities_filtered{name = "tile-ghost"}) do if g.revive() then n = n + 1 end end
  rcon.print(n .. " tiles")
elseif w == "feed" then
  for _, q in ipairs{{-20, -23}, {-20, -19}} do local e = at("heating-tower", q[1], q[2]) rcon.print("fuel " .. e.insert{name = "rocket-fuel", count = 10}) end
  rcon.print("ice " .. at("chemical-plant", -24, -14).insert{name = "ice", count = 50})
elseif w == "chests" then
  for _, c in pairs(s.find_entities_filtered{name = "requester-chest"}) do
    local g = c.get_logistic_sections() and c.get_logistic_sections().sections[1]
    for _, q in pairs(g and g.filters or {}) do if q.value then c.insert{name = q.value.name, count = q.min * 4} end end
  end
end
if w == "feed" then
  for _, c in pairs(s.find_entities_filtered{name = "requester-chest", area = {{-24, -26}, {-22, -16}}}) do c.insert{name = "rocket-fuel", count = 200} end
end
local r = {}
for _, e in pairs(s.find_entities_filtered{force = "player", type = {"assembling-machine", "furnace", "generator", "boiler", "reactor", "mining-drill", "rocket-silo"}}) do
  local t = ""
  for k, v in pairs(defines.entity_status) do if v == e.status then t = k end end
  r[#r + 1] = e.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. t .. (e.type == "reactor" and " " .. math.floor(e.temperature) or "") .. ((e.type == "assembling-machine" or e.type == "furnace") and " " .. e.products_finished or "")
end
rcon.print(table.concat(r, "\n"))
local fr = {}
for _, e in pairs(s.find_entities_filtered{force = "player"}) do if e.frozen then fr[e.name] = (fr[e.name] or 0) + 1 end end
rcon.print("frozen " .. serpent.line(fr))
local out, inp = {}, {}
local st = f.get_item_production_statistics(s)
for n, c in pairs(st.input_counts) do out[#out + 1] = n .. " " .. c end
rcon.print("made " .. table.concat(out, ", "))
