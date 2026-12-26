-- reading: every fluid well of SURFACE in what has been generated: kind, cell, yield (percent of a plain well), and whether a pumpjack stands on it and how it does
local s = game.surfaces[ARGS.words[1]] local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
for _, e in pairs(s.find_entities_filtered{type = "resource"}) do if e.prototype.infinite_resource then local p = s.find_entities_filtered{type = "mining-drill", position = e.position}[1]
  rcon.print(e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. math.floor(e.amount / e.prototype.normal_resource_amount * 100) .. "%" .. (p and " PUMPJACK " .. st[p.status] or "")) end end
