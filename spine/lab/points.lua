-- the bench only: every logistic member of ARGS surface=S: its mode, whether a network has it, what it asks for
local s = game.surfaces[ARGS.kv.surface]
for _, c in pairs(s.find_entities_filtered{name = {"requester-chest", "cargo-landing-pad", "roboport", "storage-chest", "passive-provider-chest"}, force = "player"}) do
  local pts, o = c.get_logistic_point(), ""
  if pts and pts.object_name then pts = {pts} end
  for _, p in pairs(pts or {}) do
    local n = p.logistic_network
    o = o .. " | mode " .. p.mode .. " net " .. tostring(n and n.valid and n.network_id) .. " on " .. tostring(p.enabled) .. " asks " .. #(p.filters or {})
  end
  rcon.print(c.name .. " " .. c.position.x .. "," .. c.position.y .. o)
end
for _, n in pairs(game.forces.player.logistic_networks[s.name] or {}) do if n.valid then rcon.print("network " .. n.network_id .. " cells " .. #n.cells .. " " .. serpent.line(n.get_contents()):sub(1, 200)) end end
