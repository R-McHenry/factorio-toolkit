-- recipes with where they may be made, and technologies with cost and prerequisites: ARGS NAME...
for _, n in ipairs(ARGS.words) do
  local r = prototypes.recipe[n]
  if r then
    local i, p, c, m = {}, {}, {}, {}
    for _, x in pairs(r.ingredients) do i[#i + 1] = x.amount .. " " .. x.name end
    for _, x in pairs(r.products) do p[#p + 1] = (x.amount or "?") .. " " .. x.name end
    for _, x in pairs(r.surface_conditions or {}) do c[#c + 1] = x.property .. ":" .. x.min .. "-" .. x.max end
    for _, k in pairs(r.categories or {}) do m[#m + 1] = tostring(k) end
    rcon.print(n .. " [" .. table.concat(m, " ") .. "] " .. r.energy .. "s " .. table.concat(i, ", ") .. " -> " .. table.concat(p, ", ") .. (c[1] and " {" .. table.concat(c, " ") .. "}" or ""))
  end
  local t = prototypes.technology[n]
  if t then
    local i, q = {}, {}
    for _, x in pairs(t.research_unit_ingredients) do i[#i + 1] = x.name:gsub("%-science%-pack", "") end
    for k in pairs(t.prerequisites) do q[#q + 1] = k end
    rcon.print("  tech " .. n .. (t.research_trigger and " trigger " .. serpent.line(t.research_trigger) or " x" .. t.research_unit_count .. " " .. t.research_unit_energy / 60 .. "s " .. table.concat(i, ",")) .. " <- " .. table.concat(q, ", "))
  end
end
