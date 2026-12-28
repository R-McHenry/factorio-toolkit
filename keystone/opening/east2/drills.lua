-- reading only: drills and furnaces by status, and the plates the storage chests hold
local s = game.surfaces.nauvis
local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local out = {}
for _, nm in ipairs{"electric-mining-drill", "stone-furnace"} do
  local t = {}
  for _, e in pairs(s.find_entities_filtered{name = nm, force = "player"}) do local k = st[e.status] t[k] = (t[k] or 0) + 1 end
  local o = {} for k, v in pairs(t) do o[#o + 1] = k .. "=" .. v end table.sort(o)
  out[#out + 1] = nm .. " " .. table.concat(o, " ")
end
local dry = {}
for _, e in pairs(s.find_entities_filtered{name = "electric-mining-drill", force = "player"}) do
  if e.status == defines.entity_status.no_minable_resources then dry[#dry + 1] = math.floor(e.position.x) .. "," .. math.floor(e.position.y) end
end
rcon.print(string.format("DRILLS %.1f | %s | dry %s", game.tick / 3600, table.concat(out, " | "), table.concat(dry, " ")))
