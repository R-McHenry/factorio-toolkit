-- the bench only (uranium). ARGS: X,Y (the layout's origin) then
--   ground   bare grass, the ore patch under the mine, the technologies
--   feed     acid on the mine's west port, iron on the plant's, a chest that takes the cells, one that gives used cells
--   drain on|off      the cells' chest takes, or stops taking (the belt fills)
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local what = ARGS.words[2]
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
if what == "ground" then
  s.request_to_generate_chunks({x + 40, y + 30}, 4) s.force_generate_chunk_requests()
  for _, e in pairs(s.find_entities_filtered{area = {{x - 20, y - 6}, {x + 90, y + 70}}, type = {"tree", "simple-entity", "resource", "cliff"}}) do e.destroy() end
  local t = {} for i = x - 20, x + 90 do for j = y - 6, y + 70 do t[#t + 1] = {name = "grass-1", position = {i, j}} end end s.set_tiles(t)
  local n = 0
  for i = x, x + 29 do for j = y + 31, y + 41 do s.create_entity{name = "uranium-ore", position = {i + 0.5, j + 0.5}, amount = 5000} n = n + 1 end end
  for _, t in pairs({"uranium-mining", "uranium-processing", "nuclear-power", "kovarex-enrichment-process"}) do F.technologies[t].researched = true end
  F.technologies["kovarex-enrichment-process"].researched = false
  rcon.print("ground, ore " .. n)
elseif what == "feed" then
  ent{name = "infinity-pipe", position = {x - 0.5, y + 34.5}}.set_infinity_pipe_filter{name = "sulfuric-acid", percentage = 1, mode = "at-least"}
  local function port(px, py, d, item)   -- a belt and a loader west (d = 4, gives) or east (d = 4, takes) of the port cell
    local west = px < 40
    local sx = west and -1 or 1
    for k = 1, 3 do ent{name = "fast-transport-belt", position = {x + px + sx * k + 0.5, y + py + 0.5}, direction = d} end
    ent{name = "fast-loader", position = {x + px + sx * 3.5 + 0.5 * sx + 0.5 * sx, y + py + 0.5}, direction = d, type = (item and "output" or "input")}
    local c = ent{name = "infinity-chest", position = {x + px + sx * 5.5 + 0.5, y + py + 0.5}}
    if item then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  end
  for k = 1, 3 do ent{name = "fast-transport-belt", position = {x + 29 - k + 0.5, y + 49.5}, direction = 4} end
  ent{name = "fast-loader", position = {x + 25, y + 49.5}, direction = 4, type = "output"}
  ent{name = "infinity-chest", position = {x + 23.5, y + 49.5}}.set_infinity_container_filter(1, {name = "iron-plate", count = 100, mode = "at-least"})
  -- cells out east, used cells in from the east
  for k = 1, 3 do ent{name = "fast-transport-belt", position = {x + 68 + k + 0.5, y + 46.5}, direction = 4} end
  ent{name = "fast-loader", position = {x + 73, y + 46.5}, direction = 4, type = "input"}
  ent{name = "infinity-chest", position = {x + 74.5, y + 46.5}}.remove_unfiltered_items = true
  for k = 1, 3 do ent{name = "fast-transport-belt", position = {x + 68 + k + 0.5, y + 50.5}, direction = 12} end
  ent{name = "fast-loader", position = {x + 73, y + 50.5}, direction = 12, type = "output"}
  ent{name = "electric-energy-interface", position = {x + 25, y + 43}}.power_production = 2e6
  ent{name = "substation", position = {x + 28, y + 44}}
  rcon.print("fed")
elseif what == "drain" then  -- off: the loader goes, the cells stay on their belt (on: it comes back)
  local l = s.find_entities_filtered{area = {{x + 72, y + 46}, {x + 74, y + 47}}, name = "fast-loader"}[1]
  if ARGS.words[3] == "off" then if l then l.destroy() end
  elseif not l then ent{name = "fast-loader", position = {x + 73, y + 46.5}, direction = 4, type = "input"} end
  rcon.print("drain " .. ARGS.words[3])
elseif what == "spent" then   -- used cells from the reactors: ARGS n, put onto the east belt
  local c = s.find_entities_filtered{position = {x + 74.5, y + 50.5}, type = "infinity-container"}[1]
  local k = 0
  if not c then c = ent{name = "infinity-chest", position = {x + 74.5, y + 50.5}} end
  k = c.insert{name = "depleted-uranium-fuel-cell", count = tonumber(ARGS.words[3])}
  rcon.print("spent " .. k)
end
