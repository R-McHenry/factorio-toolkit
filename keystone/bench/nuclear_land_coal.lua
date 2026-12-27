-- the bench only (nuclear on the real ground), after whole2's paste: five coal in each of the plant's three pilot boilers,
-- the only thing given (as whole_feed.lua does)
local s = game.surfaces.nauvis
local lit = 0
for _, b in ipairs(s.find_entities_filtered{name = "boiler", area = {{356, -192}, {370, -176}}}) do
  lit = lit + b.get_fuel_inventory().insert{name = "coal", count = 5} end
rcon.print("coal given " .. lit)
