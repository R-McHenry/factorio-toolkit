-- labs: how many, what they wait for, what they hold, and what the study under way costs
local s, f, st, inv, lack = game.surfaces.nauvis, game.forces.player, {}, {}, {}
local t = f.current_research
for _, l in pairs(s.find_entities_filtered{type = "lab"}) do
  local q for n, v in pairs(defines.entity_status) do if v == l.status then q = n end end
  st[q] = (st[q] or 0) + 1
  local h = {}
  for _, c in pairs(l.get_inventory(defines.inventory.lab_input).get_contents()) do inv[c.name] = (inv[c.name] or 0) + c.count h[c.name] = true end
  if t then for _, i in pairs(t.research_unit_ingredients) do if not h[i.name] then lack[i.name] = (lack[i.name] or 0) + 1 end end end
end
rcon.print(string.format("%.2f h  ", game.tick / 216000) .. serpent.line(st) .. " lacking " .. serpent.line(lack))
rcon.print(serpent.line(inv))
if t then local o = {} for _, i in pairs(t.research_unit_ingredients) do o[#o + 1] = i.amount .. " " .. i.name end
  rcon.print(t.name .. " " .. t.research_unit_count .. " x " .. t.research_unit_energy / 60 .. " s, " .. string.format("%.2f", f.research_progress) .. ": " .. table.concat(o, ", ") .. "  speed bonus " .. f.laboratory_speed_modifier) end
local q, P = f.get_item_production_statistics("nauvis"), defines.flow_precision_index.ten_minutes
for _, n in pairs{"automation", "logistic", "military", "chemical", "production", "utility"} do rcon.print(n .. " +" .. math.floor(q.get_flow_count{name = n .. "-science-pack", category = "input", precision_index = P} * 10) / 10 .. " -" .. math.floor(q.get_flow_count{name = n .. "-science-pack", category = "output", precision_index = P} * 10) / 10) end
