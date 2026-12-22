-- what recipes take and give. ARGS: recipe names
for _, n in ipairs(ARGS.words) do local r = prototypes.recipe[n] if r then
  local a, b = {}, {}
  for _, i in pairs(r.ingredients) do a[#a + 1] = i.amount .. " " .. i.name end
  for _, i in pairs(r.products) do b[#b + 1] = (i.amount or (i.amount_min .. "-" .. i.amount_max)) .. " " .. i.name .. ((i.independent_probability or 1) < 1 and " p" .. i.independent_probability or "") end
  rcon.print(n .. " [" .. table.concat(r.categories or {}, "+") .. " " .. r.energy .. "s] " .. table.concat(a, ", ") .. " -> " .. table.concat(b, ", "))
else rcon.print(n .. " ?") end end
