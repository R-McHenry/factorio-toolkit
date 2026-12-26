-- What the land bench counts. Only looks. Ground is ours where a built and powered port reaches (54) and no worm or nest lives within 40; built on is every 8 x 8 cells that hold a building of ours, mines, poles and ports not counted.
local F, s = game.forces.player, game.surfaces.nauvis
local P = s.find_entities_filtered{name = "roboport", force = F} local X0, Y0, X1, Y1 = 1e9, 1e9, -1e9, -1e9 for _, q in pairs(P) do local p = q.position X0, Y0, X1, Y1 = math.min(X0, p.x), math.min(Y0, p.y), math.max(X1, p.x), math.max(Y1, p.y) end
local foes = s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{X0 - 100, Y0 - 100}, {X1 + 100, Y1 + 100}}}
local G, own = {}, 0
for _, q in pairs(P) do if q.energy > 0 then local p = q.position for x = math.floor((p.x - 54) / 8) + 1, math.floor((p.x + 54) / 8) - 1 do for y = math.floor((p.y - 54) / 8) + 1, math.floor((p.y + 54) / 8) - 1 do G[x * 10000 + y] = {x * 8 + 4, y * 8 + 4} end end end end
local B, ore = {}, {}
for k, c in pairs(G) do local free = true for _, f in pairs(foes) do if (f.position.x - c[1]) ^ 2 + (f.position.y - c[2]) ^ 2 < 1600 then free = false break end end
  if free and not s.get_tile(c[1], c[2]).collides_with("player") then own = own + 1 B[k] = true
    for _, o in pairs(s.find_entities_filtered{type = "resource", area = {{c[1] - 4, c[2] - 4}, {c[1] + 4, c[2] + 4}}}) do if o.name:find("ore") or o.name == "coal" then ore[o.name] = (ore[o.name] or 0) + o.amount end end end end
local built, seen = 0, {}
local NOT = {["land-mine"] = 1, ["electric-pole"] = 1, roboport = 1, ["entity-ghost"] = 1, ["logistic-robot"] = 1, ["construction-robot"] = 1, character = 1, ["cargo-pod"] = 1, ["item-request-proxy"] = 1, ["spider-vehicle"] = 1, ["spider-leg"] = 1}
for _, e in pairs(s.find_entities_filtered{force = F}) do if not NOT[e.type] then local k = math.floor(e.position.x / 8) * 10000 + math.floor(e.position.y / 8) if not seen[k] then seen[k] = true built = built + 1 end end end
local st, kl = F.get_item_production_statistics(s), F.get_kill_count_statistics(s) local en = F.get_entity_build_count_statistics(s)
local w for _, q in pairs(F.logistic_networks[s.name] or {}) do if not w or #q.cells > #w.cells then w = q end end local function n(k) return w and w.get_item_count(k) or 0 end
local lost = {} for _, k in pairs{"gun-turret", "land-mine", "construction-robot", "roboport", "big-electric-pole"} do lost[#lost + 1] = k .. "=" .. kl.get_output_count(k) end
local kills = 0 for k, v in pairs(kl.input_counts) do if k:find("spawner") or k:find("worm") then kills = kills + v end end
local o = {} for k, v in pairs(ore) do o[#o + 1] = string.format("%s=%.1fM", k, v / 1e6) end
rcon.print(string.format("LAND %.2f h own %d km2/1000 built %d ratio %.1f ports %d nests-in-100 %d killed %d | mines made %d standing %d store %d | builders %d of made %d | ports made %d store %d poles %d | lost %s | evo %.2f | %s", game.tick / 216000, own * 64 / 1000, built * 64 / 1000, own / math.max(built, 1), #P, #foes, kills, st.get_input_count("land-mine"), s.count_entities_filtered{name = "land-mine"}, n("land-mine"), w and w.all_construction_robots or 0, st.get_input_count("construction-robot"), st.get_input_count("roboport"), n("roboport"), n("big-electric-pole"), table.concat(lost, " "), game.forces.enemy.get_evolution_factor(s), table.concat(o, " ")))
