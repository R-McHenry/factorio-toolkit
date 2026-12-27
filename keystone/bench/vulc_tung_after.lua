-- reading only: what is hurt or gone, where the other worms are, and what the base makes
local s, F = game.planets.vulcanus.surface, game.forces.player
local st = F.get_item_production_statistics(s)
local ours = s.find_entities_filtered{force = F}
local n, hurt, names = 0, {}, {}
for _, e in pairs(ours) do
  if e.type ~= "construction-robot" and e.type ~= "logistic-robot" and e.type ~= "entity-ghost" and e.type ~= "item-request-proxy" then
    n = n + 1
    if e.health and e.health < e.max_health then hurt[e.name] = (hurt[e.name] or 0) + 1 end
  end
end
local ghosts = s.count_entities_filtered{force = F, type = "entity-ghost"}
local h = {} for k, v in pairs(hurt) do h[#h + 1] = k .. "=" .. v end
-- every living demolisher whose head is within 300 tiles of one of our roboports, and how near it is to anything of ours
local worms = {}
local ports = s.find_entities_filtered{name = "roboport", force = F}
for _, t in pairs(s.get_territories()) do for _, u in pairs(t.get_segmented_units()) do
  local d = 1e9
  for _, b in pairs(u.get_body_nodes()) do for _, p in pairs(ports) do
    d = math.min(d, math.sqrt((b.x - p.position.x) ^ 2 + (b.y - p.position.y) ^ 2)) end end
  if d < 200 then local b = u.get_body_nodes()[1] worms[#worms + 1] = string.format("%d,%d hp %d nearest roboport %d mode %d", b.x, b.y, u.health, d, u.activity_mode) end
end end
local drills, work, why = 0, 0, {}
for _, e in pairs(s.find_entities_filtered{name = "big-mining-drill", force = F, area = {{-500, -60}, {-400, 40}}}) do
  drills = drills + 1
  if e.status == defines.entity_status.working then work = work + 1 else
    for k, v in pairs(defines.entity_status) do if v == e.status then why[#why + 1] = math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. k end end end
end
local made = st.get_input_count("metallurgic-science-pack")
rcon.print(string.format("t=%.1f pieces %d ghosts %d hurt [%s] drills %d/%d %s packs %d plate %d calcite %d worms-near [%s]", game.tick / 3600, n, ghosts, table.concat(h, " "), work, drills, table.concat(why, ";"), made, st.get_input_count("tungsten-plate"), st.get_input_count("calcite"), table.concat(worms, " | ")))
