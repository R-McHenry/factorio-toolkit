-- bench only: an empty floor with free power and lit cells round the ring
local s = game.surfaces.loopbench or game.create_surface("loopbench", {width = 128, height = 128, default_enable_all_autoplace_controls = false, property_expression_names = {}, autoplace_settings = {entity = {treat_missing_as_default = false}, decorative = {treat_missing_as_default = false}}})
s.request_to_generate_chunks({0, 0}, 2); s.force_generate_chunk_requests()
local t = {} for x = -40, 40 do for y = -40, 40 do t[#t + 1] = {name = "refined-concrete", position = {x, y}} end end
s.set_tiles(t)
for _, e in pairs(s.find_entities_filtered{force = "neutral"}) do e.destroy() end
if not s.has_global_electric_network then s.create_global_electric_network() end
if s.count_entities_filtered{name = "electric-energy-interface"} == 0 then s.create_entity{name = "electric-energy-interface", position = {-20, -20}, force = "player"} end
game.forces.player.chart(s, {{-40, -40}, {40, 40}})
rcon.print("floor " .. s.name)
