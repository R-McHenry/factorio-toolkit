-- the bench only: on ARGS surface=S, each ghost's nearest roboport of the network (chebyshev), those out of its reach apart; ports and their charge
local s = game.surfaces[ARGS.kv.surface]
local ports = {}
for _, r in pairs(s.find_entities_filtered{name = "roboport"}) do ports[#ports + 1] = r rcon.print("port " .. r.position.x .. "," .. r.position.y .. " " .. math.floor(r.energy / 1e6) .. " MJ status " .. r.status .. " robots " .. r.logistic_cell.stationed_construction_robot_count .. " net " .. tostring(r.logistic_network and r.logistic_network.network_id)) end
local inr, out = {}, {}
for _, g in pairs(s.find_entities_filtered{name = "entity-ghost"}) do
  local ok = false
  for _, r in pairs(ports) do if math.max(math.abs(g.position.x - r.position.x), math.abs(g.position.y - r.position.y)) <= 55 then ok = true end end
  local t = ok and inr or out
  local k = g.ghost_name t[k] = t[k] or {} t[k][#t[k] + 1] = math.floor(g.position.x) .. "," .. math.floor(g.position.y)
end
for n, t in pairs{["in reach"] = inr, out = out} do for k, l in pairs(t) do rcon.print(n .. " " .. k .. " " .. #l .. ": " .. table.concat(l, " "):sub(1, 90)) end end
