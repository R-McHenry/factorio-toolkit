-- how many of each item one rocket lifts, and the recipe that makes it: words = item names
local lift = prototypes.utility_constants and prototypes.utility_constants.rocket_lift_weight or 1e6
for _, n in ipairs(ARGS.words) do local i = prototypes.item[n] if i then local r = prototypes.recipe[n] local o = {} if r then for _, g in pairs(r.ingredients) do o[#o + 1] = g.amount .. " " .. g.name end o[#o + 1] = "-> " .. (r.products[1].amount or 1) .. " in " .. r.energy .. " s" end
 rcon.print(n .. ": " .. math.min(math.floor(lift / i.weight), i.stack_size * 1e9) .. " a rocket, stack " .. i.stack_size .. " | " .. table.concat(o, ", ")) else rcon.print("no " .. n) end end
