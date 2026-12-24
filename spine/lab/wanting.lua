-- Every item a chest or a hub's network asks for that neither the chest nor its network holds: what is asked of nobody. A few are only short for the moment;
-- one that stays here has no maker whose chest robots may take from. fk game --file lab/wanting.lua SURFACE
local s = game.surfaces[ARGS.words[1] or "nauvis"]
local said = {}
for _, c in pairs(s.find_entities_filtered{type = "logistic-container", force = "player"}) do
  local p, net = c.get_requester_point(), c.logistic_network
  for _, q in pairs(p and p.filters or {}) do
    if (q.count or 0) > 0 and c.get_inventory(1).get_item_count(q.name) == 0 and (not net or net.get_item_count(q.name) == 0) then
      said[q.name] = said[q.name] or {}
      table.insert(said[q.name], math.floor(c.position.x) .. "," .. math.floor(c.position.y))
    end
  end
end
local n = 0
for k, v in pairs(said) do n = n + 1 rcon.print(k .. " x" .. #v .. ": " .. table.concat(v, " ", 1, math.min(#v, 6))) end
rcon.print(n .. " items asked of nobody")
