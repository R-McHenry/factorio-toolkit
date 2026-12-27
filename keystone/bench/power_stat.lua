-- the bench only: what the plant makes and burns. ARGS: load MW|none | stat. Coal is cut by taking the belt at 371,-175 away
local s, F = game.surfaces.nauvis, game.forces.player
local a = ARGS.words[1]
local function load_at()
  return s.find_entities_filtered{area = {{341, -182}, {345, -178}}, name = "electric-energy-interface"}[1]
end
if a == "load" then
  local e = load_at()
  if not e then e = assert(s.create_entity{name = "electric-energy-interface", position = {342, -180}, force = F}) end
  local per = tonumber(ARGS.words[2]) * 1e6 / 60
  e.power_production = 0 e.electric_buffer_size = per * 2 e.power_usage = per e.energy = 0
  rcon.print("load " .. ARGS.words[2] .. " MW") return
end
if a == "cut" or a == "join" then
  -- the belt that carries the mine's coal from the field to the pilot boilers, at 371,-175
  if a == "cut" then
    local b = s.find_entities_filtered{position = {371.5, -174.5}, type = "transport-belt"}[1]
    if not b then rcon.print("no belt") return end
    storage_cut = nil
    b.destroy()
    rcon.print("cut")
  else
    assert(s.create_entity{name = "fast-transport-belt", position = {371.5, -174.5}, direction = defines.direction.north, force = F})
    rcon.print("joined")
  end
  return
end
local pole = s.find_entities_filtered{position = {368.5, -182.5}, type = "electric-pole"}[1]
local mpole = s.find_entities_filtered{area = {{338, -186}, {342, -177}}, name = "small-electric-pole"}[1]
local mw, pw, main, pil, burn = 0, 0, 0, 0, 0
local pid = pole and pole.electric_network_id
local mid = mpole and mpole.electric_network_id
for _, e in pairs(s.find_entities_filtered{name = "steam-engine", area = {{100, -200}, {370, -176}}}) do
  local p = e.energy_generated_last_tick * 60 / 1e6
  if e.electric_network_id == mid then mw = mw + p main = main + 1 elseif e.electric_network_id == pid then pw = pw + p pil = pil + 1 end
end
local drills, work, st = 0, 0, {}
for _, e in pairs(s.find_entities_filtered{name = "electric-mining-drill", area = {{370, -166}, {420, -143}}}) do
  drills = drills + 1
  if e.status == defines.entity_status.working then work = work + 1 end
end
local coalb, boilers, hands, dead = 0, 0, 0, 0
for _, e in pairs(s.find_entities_filtered{name = "boiler", area = {{100, -200}, {370, -176}}}) do
  boilers = boilers + 1
  if e.status == defines.entity_status.working then burn = burn + 1 end
end
for _, e in pairs(s.find_entities_filtered{name = "burner-inserter", area = {{100, -200}, {370, -176}}}) do
  hands = hands + 1
  if e.burner.remaining_burning_fuel <= 0 and e.get_fuel_inventory().is_empty() then dead = dead + 1 end
end
local stats = F.get_item_production_statistics(s)
local ghosts = s.count_entities_filtered{name = "entity-ghost"}
rcon.print(string.format("t=%.1fm main %.1f MW (%d eng) pilot %.2f MW (%d eng) drills %d/%d boilers working %d/%d hands unfuelled %d/%d coal mined %d burnt %d ghosts %d mid=%s pid=%s",
  game.tick / 3600, mw, main, pw, pil, work, drills, burn, boilers, dead, hands, stats.get_input_count("coal"), stats.get_output_count("coal"), ghosts, tostring(mid), tostring(pid)))
