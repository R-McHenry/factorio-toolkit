-- the bench only. ARGS: X0 Y0 X1 Y1 (one block, alone on the surface but the bench's things). The bench's heat interface holds the warmth;
-- then prints what the surface has made and used so far, what is frozen and the states of the machines.
local s, F = game.planets.aquilo.surface, game.forces.player
local a = {} for i, w in ipairs(ARGS.words) do a[i] = tonumber(w) end
local area = {{a[1], a[2]}, {a[3] + 20, a[4]}}
local heat = 0 for _, e in pairs(s.find_entities_filtered{area = area, name = "heat-interface"}) do heat = heat + 1 end
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local out, st, frozen = {"tick " .. game.tick}, {}, 0
for _, p in ipairs{F.get_item_production_statistics(s), F.get_fluid_production_statistics(s)} do
  for n, v in pairs(p.input_counts) do out[#out + 1] = "made " .. n .. " " .. math.floor(v) end
  for n, v in pairs(p.output_counts) do out[#out + 1] = "used " .. n .. " " .. math.floor(v) end
end
for _, e in pairs(s.find_entities_filtered{area = area}) do
  if e.frozen then frozen = frozen + 1
  elseif e.status and (e.type == "assembling-machine" or e.type == "furnace" or e.type == "mining-drill" or e.type == "offshore-pump") then local k = e.name .. ":" .. tostring(e.get_recipe and pcall(function() return e.get_recipe() end) and (e.get_recipe() and e.get_recipe().name or "-") or "-") .. ":" .. tostring(sn[e.status]) st[k] = (st[k] or 0) + 1 end
end
out[#out + 1] = "frozen " .. frozen
for k, v in pairs(st) do out[#out + 1] = "state " .. k .. " " .. v end
rcon.print(table.concat(out, "\n"))
