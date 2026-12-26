-- recipe, launch weight and stack of the things a far ship is made of. ARGS: ITEM ...
for _, n in ipairs(ARGS.words) do local r, i = prototypes.recipe[n], prototypes.item[n]
  local o = {} if r then for _, x in pairs(r.ingredients) do o[#o + 1] = x.amount .. " " .. x.name end end
  local p = {} if r then for _, x in pairs(r.products) do p[#p + 1] = tostring(x.amount or (x.amount_min .. "-" .. x.amount_max)) .. " " .. x.name end end
  rcon.print(n .. (i and (" | launch " .. math.floor(1e6 / i.weight) .. " stack " .. i.stack_size) or "") .. " | " .. (r and (r.energy .. "s " .. table.concat(o, " + ") .. " -> " .. table.concat(p, " + ") .. (r.surface_conditions and (" on " .. serpent.line(r.surface_conditions)) or "")) or "no recipe")) end
