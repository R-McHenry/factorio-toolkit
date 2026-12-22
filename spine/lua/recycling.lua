-- what recycling each item gives and how long it takes at speed 1: ARGS item names
for _, n in ipairs(ARGS.words) do
  local r = prototypes.recipe[n .. "-recycling"]
  if r then local o = {} for _, p in pairs(r.products) do o[#o + 1] = p.name .. "*" .. ((p.amount or (p.amount_min + p.amount_max) / 2) * (p.probability or 1) + (p.extra_count_fraction or 0)) end
    rcon.print(n .. " " .. r.energy .. " -> " .. table.concat(o, " ")) else rcon.print(n .. " none") end
end
