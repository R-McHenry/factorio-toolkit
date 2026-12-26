-- the bench only, for trying a whole base: what stages not built yet would have given. ARGS: nests | power MW X,Y | know TECH ...
local s, F, w = game.surfaces.nauvis, game.forces.player, ARGS.words
if w[1] == "nests" then local n = 0 for _, e in pairs(s.find_entities_filtered{force = "enemy"}) do if e.valid then e.destroy() n = n + 1 end end game.map_settings.enemy_expansion.enabled = false
  local g = s.map_gen_settings g.autoplace_controls["enemy-base"].size = 0 s.map_gen_settings = g rcon.print(n .. " of the enemy gone, none to come")
elseif w[1] == "power" then local x, y = w[3]:match("(-?%d+),(-?%d+)") local p = s.find_non_colliding_position("electric-energy-interface", {tonumber(x), tonumber(y)}, 6, 1, true)
  local e = s.create_entity{name = "electric-energy-interface", position = p, force = F} e.power_production = tonumber(w[2]) * 1e6 / 60 e.electric_buffer_size = tonumber(w[2]) * 1e6 e.power_usage = 0
  rcon.print(w[2] .. " MW at " .. e.position.x .. "," .. e.position.y .. " connected " .. tostring(e.is_connected_to_electric_network()))
else local n = 0 for i = 2, #w do local function go(t) if t.researched then return end for _, q in pairs(t.prerequisites) do go(q) end t.researched = true n = n + 1 end go(F.technologies[w[i]]) end rcon.print(n .. " learnt") end
