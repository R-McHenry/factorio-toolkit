-- ARGS PLATFORM: what a ship's hub asks for and has not got, and from where; what that planet's port holds of it; its silo
local p for _, q in pairs(game.forces.player.platforms) do if q.name == ARGS.words[1] then p = q end end
local h, want = p.hub, {}
for _, s in pairs(h.get_logistic_sections().sections) do if s.active then for _, f in pairs(s.filters) do if f.value and (f.min or 0) > 0 then
  local w = want[f.value.name] or {n = 0, from = {}}
  w.n = w.n + f.min; w.from[f.import_from and f.import_from.name or "any"] = f.minimum_delivery_count or 0
  want[f.value.name] = w
end end end end
for item, w in pairs(want) do
  local have = h.get_item_count(item)
  if have < w.n then
    local o = {}
    for planet, least in pairs(w.from) do
      local s, k = game.surfaces[planet], 0
      if s then for _, net in pairs(game.forces.player.logistic_networks[planet] or {}) do k = k + net.get_item_count(item) end end
      o[#o + 1] = planet .. " (least " .. least .. ", its ports hold " .. k .. ")"
    end
    rcon.print(item .. " " .. have .. " of " .. w.n .. " from " .. table.concat(o, " "))
  end
end
