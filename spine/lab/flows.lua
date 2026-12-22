-- items and fluids a minute on a surface over the last minute: ARGS surface
local s, f = game.surfaces[ARGS.words[1]], game.forces.player
local function show(st, tag)
  local o = {}
  for _, c in ipairs{"input", "output"} do
    local r = {}
    for n in pairs(st[c .. "_counts"]) do
      local v = st.get_flow_count{name = n, category = c, precision_index = defines.flow_precision_index.one_minute}
      if v > 0.5 then r[#r + 1] = {n, v} end
    end
    table.sort(r, function(a, b) return a[2] > b[2] end)
    for i, x in ipairs(r) do r[i] = x[1] .. " " .. math.floor(x[2] + 0.5) end
    rcon.print(tag .. " " .. (c == "input" and "made" or "used") .. ": " .. table.concat(r, ", "))
  end
end
show(f.get_item_production_statistics(s), "items")
show(f.get_fluid_production_statistics(s), "fluids")
