-- the bench only, the labs block at X,Y (n segments). ARGS: X,Y feed|tech NAME|lane K full|N|off|stat N
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local mode = ARGS.words[2]
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name) return e end
-- lane: kind, chest dx,dy, hand name, hand dx,dy, the side it picks from. The hand puts on the far lane.
local L = {
  red = {"automation-science-pack", -6, 2, "fast-inserter", -6, 1, 8}, green = {"logistic-science-pack", -6, -2, "fast-inserter", -6, -1, 0},
  blue = {"chemical-science-pack", -2, 3, "fast-inserter", -2, 2, 8}, military = {"military-science-pack", -2, -3, "long-handed-inserter", -2, -1, 0},
  production = {"production-science-pack", -2, 11, "long-handed-inserter", -2, 9, 8},
}
local function at(dx, dy) return {x + dx + 0.5, y + dy + 0.5} end
local function chest(l) return s.find_entities_filtered{position = at(l[2], l[3]), type = {"infinity-container", "container"}}[1] end
local function endless(l) ent{name = "infinity-chest", position = at(l[2], l[3])}.set_infinity_container_filter(1, {name = l[1], count = 100, mode = "at-least"}) end
local function connect(k) local l = L[k] endless(l) ent{name = l[4], position = at(l[5], l[6]), direction = l[7]} end
if mode == "feed" then
  for _, r in pairs({{0, 8}, {1, 3}, {7, 3}, {8, 8}}) do for k = 1, r[2] do ent{name = "transport-belt", position = at(-k, r[1]), direction = 4} end end
  for _, k in pairs({"red", "green", "blue"}) do connect(k) end
  ent{name = "electric-energy-interface", position = {x - 12, y + 4}}
  for _, p in pairs({{-9, 4}, {-4, 4}, {-4, -1}, {-4, 9}}) do ent{name = "medium-electric-pole", position = at(p[1], p[2])} end
  rcon.print("fed")
elseif mode == "connect" then connect(ARGS.words[3]) rcon.print("connected " .. ARGS.words[3])
elseif mode == "tech" then
  local function pre(t) for _, p in pairs(t.prerequisites) do if not p.researched then pre(p) p.researched = true end end end
  local t = F.technologies[ARGS.words[3]] pre(t)
  F.cancel_current_research() assert(F.add_research(t), "not queued")
  rcon.print(string.format("research %s level %d units %d unit_s %d lab_speed_bonus %g lab_prod %g hand %d", t.name, t.level, t.research_unit_count, t.research_unit_energy / 60, F.laboratory_speed_modifier, F.laboratory_productivity_bonus, F.inserter_stack_size_bonus))
elseif mode == "reset" then F.research_progress = 0
elseif mode == "lane" then
  local l, how = L[ARGS.words[3]], ARGS.words[4]
  local c = chest(l)
  local want = how == "full" and "infinity-chest" or "steel-chest"
  if c.name ~= want then c.destroy()
    if how == "full" then endless(l) return end
    c = ent{name = "steel-chest", position = at(l[2], l[3])}
  end
  if tonumber(how) and tonumber(how) > 0 then c.insert{name = l[1], count = tonumber(how)} end
else
  local n = tonumber(ARGS.words[3])
  local t = {"T tick " .. game.tick}
  local ps = F.get_item_production_statistics(s)
  for _, i in ipairs({"automation", "logistic", "chemical", "production"}) do t[#t + 1] = i .. " " .. math.floor(ps.get_output_count(i .. "-science-pack") * 1000) end
  t[#t + 1] = "progress " .. math.floor(F.research_progress * F.current_research.research_unit_count * 1000)
  rcon.print(table.concat(t, " "))
  F.research_progress = 0
  local area = {{x, y}, {x + 6 * n, y + 9}}
  local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
  local labs = s.find_entities_filtered{area = area, type = "lab"}
  table.sort(labs, function(a, b) return a.position.x < b.position.x end)
  local st, lack, most, row = {}, {}, {}, {}
  for i, e in ipairs(labs) do
    local k = sn[e.status] st[k] = (st[k] or 0) + 1
    row[#row + 1] = e.status == defines.entity_status.working and "w" or "."
    local inv = e.get_inventory(defines.inventory.lab_input)
    local have = {}
    for _, it in pairs(inv.get_contents()) do have[it.name] = (have[it.name] or 0) + it.count end
    for name, c in pairs(have) do most[name] = math.max(most[name] or 0, c) end
    for _, need in pairs(F.current_research.research_unit_ingredients) do if not have[need.name] then local z = need.name:match("^%a+") lack[z] = (lack[z] or 0) + 1 end end
  end
  local u = {"labs " .. #labs} for k, v in pairs(st) do u[#u + 1] = k .. "=" .. v end
  for k, v in pairs(lack) do u[#u + 1] = "lacking." .. k .. "=" .. v end
  for k, v in pairs(most) do u[#u + 1] = "most_held." .. k:match("^%a+") .. "=" .. v end
  rcon.print("S " .. table.concat(u, " "))
  rcon.print("R " .. table.concat(row))
  local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
  local es, kw = p.electric_network_statistics, {}
  local sum = 0
  for nm in pairs(es.input_counts) do sum = sum + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  rcon.print(string.format("P MW %.2f", sum * 60 / 1e6))
end
