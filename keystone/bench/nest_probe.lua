-- the bench only (facts about the caught nest and its eggs): ARGS make | stat. Test ground at x 300.., y 300..
local s, F = game.surfaces.nauvis, game.forces.player
local what = ARGS.words[1]
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
if what == "make" then
  s.request_to_generate_chunks({360, 340}, 6) s.force_generate_chunk_requests()
  local area = {{270, 270}, {480, 420}}
  for _, e in pairs(s.find_entities_filtered{area = area}) do e.destroy() end
  local t = {} for x = 270, 479 do for y = 270, 419 do t[#t + 1] = {name = "grass-1", position = {x, y}} end end s.set_tiles(t)
  F.technologies["biter-egg-handling"].researched = true
  storage.nest = {}
  -- A: fed without end, output taken each look. B: 4 bioflux then nothing. C: fed, output never taken. D: one bioflux half spoiled
  for i, v in ipairs({"A", "B", "C", "D"}) do
    local sp = ent{name = "captive-biter-spawner", position = {300.5 + 30 * i, 300.5}}
    local fi = sp.get_fuel_inventory()
    if v == "A" or v == "C" then fi.insert{name = "bioflux", count = 100} end
    if v == "B" then fi.insert{name = "bioflux", count = 4} end
    if v == "D" then fi.insert{name = "bioflux", count = 2, spoil_percent = 0.5} end
    storage.nest[v] = {sp = sp, taken = 0, start = game.tick, burn0 = fi.get_item_count("bioflux")}
  end
  -- eggs: 100 in a chest (E), 24 in a chest (G), 26 in a chest (H)
  storage.egg = {}
  for i, n in ipairs({100, 24, 26}) do
    local c = ent{name = "steel-chest", position = {330.5 + 40 * i, 360.5}}
    c.insert{name = "biter-egg", count = n}
    storage.egg[i] = {n = n, c = c, start = game.tick}
  end
  rcon.print("made at tick " .. game.tick)
else
  local o = {"tick " .. game.tick}
  local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
  for _, v in ipairs({"A", "B", "C", "D"}) do
    local n = storage.nest[v]
    local sp = n.sp
    if sp.valid then
      local out = sp.get_output_inventory()
      local c = out.get_item_count("biter-egg")
      if v == "A" then n.taken = n.taken + c out.clear() end
      local fi = sp.get_fuel_inventory()
      local f = {} for _, it in pairs(fi.get_contents()) do f[#f + 1] = it.name .. "=" .. it.count end
      o[#o + 1] = string.format("%s hp %d %s out %d taken %d fuel [%s] burning %s left %.1f MJ made %d", v, sp.health, sn[sp.status] or "?", out.get_item_count("biter-egg"), n.taken,
        table.concat(f, " "), sp.burner.currently_burning and sp.burner.currently_burning.name.name or "-", sp.burner.remaining_burning_fuel / 1e6, sp.products_finished)
      local bo = fi.get_contents()
    else
      if not n.gone then n.gone = game.tick end
      local w = s.find_entities_filtered{position = {300.5 + 30 * ({A = 1, B = 2, C = 3, D = 4})[v], 300.5}, radius = 8, type = "unit-spawner"}
      o[#o + 1] = v .. " GONE seen at " .. n.gone .. " now " .. (w[1] and (w[1].name .. " force " .. w[1].force.name .. " hp " .. math.floor(w[1].health)) or "nothing")
    end
  end
  for i, e in ipairs(storage.egg) do
    local c = e.c
    local k = c.valid and c.get_item_count("biter-egg") or -1
    local units = {}
    for _, u in pairs(s.find_entities_filtered{force = "enemy", type = "unit", position = {330.5 + 40 * i, 360.5}, radius = 19}) do units[u.name] = (units[u.name] or 0) + 1 end
    local uu = {} for a, b in pairs(units) do uu[#uu + 1] = a .. "=" .. b end
    o[#o + 1] = "egg" .. e.n .. " left " .. k .. " spoilfrac " .. (k > 0 and string.format("%.2f", c.get_inventory(defines.inventory.chest)[1].spoil_percent) or "-") .. " hatched " .. table.concat(uu, " ")
  end
  rcon.print(table.concat(o, "\n"))
end
