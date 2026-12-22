-- game --file lab/lacks.lua SURFACE: what its ghosts wait for, what its machines do, its robots
local s = game.surfaces[ARGS.words[1]] local st, g, m = {}, {}, {}
for k, v in pairs(defines.entity_status) do st[v] = k end
for _, e in pairs(s.find_entities_filtered{type = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
for _, e in pairs(s.find_entities_filtered{force = "player", type = {"assembling-machine", "furnace", "mining-drill", "generator", "boiler", "agricultural-tower", "rocket-silo", "lab", "reactor"}}) do
  local ok, r = pcall(function() return e.get_recipe().name end)
  local k = e.name .. (ok and ":" .. r or "") .. " " .. (st[e.status] or "?")
  if ok and (st[e.status] or ""):find("ingredient") then      -- which of them
    for _, i in pairs(e.get_recipe().ingredients) do
      local have = i.type == "fluid" and e.get_fluid_count(i.name) or e.get_item_count(i.name)
      if have < i.amount then k = k .. string.format(" (%s %d/%d)", i.name, have, i.amount) end
    end
  end
  m[k] = (m[k] or 0) + 1
end
local function show(t) local o = {} for k, v in pairs(t) do o[#o + 1] = k .. "=" .. v end table.sort(o) return table.concat(o, "  ") end
rcon.print("ghosts: " .. show(g)) rcon.print("machines: " .. show(m))
for _, n in pairs(game.forces.player.logistic_networks[s.name] or {}) do rcon.print("net of " .. #n.cells .. " ports, builders " .. n.available_construction_robots .. "/" .. n.all_construction_robots .. ", carriers " .. n.available_logistic_robots .. "/" .. n.all_logistic_robots) end
