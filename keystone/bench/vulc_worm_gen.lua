-- the bench only: make and chart Vulcanus round the tungsten worm (our seed). ARGS: (gen) | info
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
local F = game.forces.player
if ARGS.words[1] == "gen" then
  s.request_to_generate_chunks({-256, 0}, 17) s.force_generate_chunk_requests()
  F.chart(s, {{-672, -416}, {256, 320}}) rcon.print("generated") return
end
local function fmt(p) return string.format("%d,%d", math.floor((p.x or p[1])), math.floor((p.y or p[2]))) end
for i, t in pairs(s.get_territories()) do
  local u = t.get_segmented_units()[1]
  local c = t.get_chunks()
  local near = false for _, k in pairs(c) do if k.x >= -18 and k.x < -2 and k.y >= -8 and k.y < 8 then near = true end end
  if near and u then
    local b = u.get_body_nodes()
    rcon.print(string.format("T%d %s chunks=%d hp=%d pos=%s head=%s state=%s", i, u.prototype.name, #c, u.health, fmt(b[1]), fmt(b[#b]), tostring(select(2, pcall(function() return u.activity_mode end)))))
    local p = t.get_patrol_path() local o = {} for _, q in pairs(p) do o[#o + 1] = fmt(q) end
    rcon.print("  path(" .. #p .. ") " .. table.concat(o, " "))
  end
end
if ARGS.words[1] == "map" then
  local ids = {} for i, t in pairs(s.get_territories()) do ids[i] = t end
  local function id(t) for i, x in pairs(ids) do if x == t then return i end end end
  local T = s.get_territory_for_chunk({-9, -1})
  rcon.print("tungsten ground is T" .. id(T) .. " units " .. #T.get_segmented_units())
  for cy = -12, 8 do local l = "" for cx = -20, 7 do local t = s.get_territory_for_chunk({cx, cy}) l = l .. (t and string.format("%3d", id(t)) or "  .") end rcon.print(string.format("%5d ", cy * 32) .. l) end
end
