-- the bench only, the sulfur block at X,Y. ARGS: X,Y feed|draw N|shut|open|count W
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local mode = ARGS.words[2]
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
local cp = {x - 5.5, y + 8.5}
local function chest() return s.find_entities_filtered{position = cp, type = {"infinity-container", "container"}}[1] end
if mode == "feed" then
  for _, t in pairs({"oil-gathering", "oil-processing", "sulfur-processing", "fluid-handling"}) do F.technologies[t].researched = true end
  for _, v in pairs({{"petroleum-gas", 0}, {"water", 2}}) do ent{name = "infinity-pipe", position = {x - 0.5, y + v[2] + 0.5}}.set_infinity_pipe_filter{name = v[1], percentage = 1, mode = "at-least"} end
  for k = 1, 3 do ent{name = "express-transport-belt", position = {x - k + 0.5, y + 8.5}, direction = 12} end
  ent{name = "express-loader", position = {x - 4, y + 8.5}, direction = 12, type = "input"}
  ent{name = "infinity-chest", position = cp}.remove_unfiltered_items = true
  ent{name = "electric-energy-interface", position = {x - 10, y + 6}}
  for _, p in pairs({{-7, 6}, {-2, 6}, {2, 6}}) do ent{name = "medium-electric-pole", position = {x + p[1] + 0.5, y + p[2] + 0.5}} end
  rcon.print("fed")
elseif mode == "shut" or mode == "draw" then
  local c = chest()
  if c.name ~= "steel-chest" then c.destroy() c = ent{name = "steel-chest", position = cp} c.get_inventory(defines.inventory.chest).set_bar(2) end
  if mode == "draw" then local have = c.get_item_count("sulfur") local n = tonumber(ARGS.words[3]) if have > 0 then c.remove_item{name = "sulfur", count = math.min(n, have)} end end
elseif mode == "open" then
  chest().destroy() ent{name = "infinity-chest", position = cp}.remove_unfiltered_items = true
else
  local w = tonumber(ARGS.words[3])
  local area = {{x, y}, {x + w, y + 17}}
  local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
  local st, held, made = {}, 0, 0
  for _, e in pairs(s.find_entities_filtered{area = area, type = "assembling-machine"}) do st[sn[e.status]] = (st[sn[e.status]] or 0) + 1 made = made + e.products_finished end
  for _, e in pairs(s.find_entities_filtered{area = {{x - 4, y}, {x + w, y + 17}}, type = "transport-belt"}) do held = held + e.get_item_count("sulfur") end
  local ip, fp = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)
  local c, taken = chest(), 0
  local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
  local kw = 0
  if p then local es = p.electric_network_statistics for nm in pairs(es.input_counts) do kw = kw + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end end
  local out = {tick = game.tick, made = ip.get_input_count("sulfur"), gas = math.floor(fp.get_output_count("petroleum-gas")), water = math.floor(fp.get_output_count("water")), onbelt = held, crafts = made, kW = math.floor(kw * 60 / 1000)}
  local t = {} for k, v in pairs(out) do t[#t + 1] = k .. " " .. v end
  local u = {} for k, v in pairs(st) do u[#u + 1] = k .. "=" .. v end
  rcon.print(table.concat(t, " ")) rcon.print(table.concat(u, " "))
end
