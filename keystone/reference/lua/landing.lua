-- the bench only: what the run has when it comes to a planet (on=PLANET). ready: the technologies of ents/known.txt (given as words) and the kit's spider with its robots in a chest where its pod would land; fill: whatever a
-- the pad asks for laid into it, if anything opened so far makes it (a stand-in for the freighter); trunk: goods into the spider's trunk; tell: the spider, the nests, the towers, what works
local w = ARGS.words local F, P = game.forces.player, ARGS.kv.on or "gleba" local s = game.planets[P].surface or game.planets[P].create_surface() local AT = {gleba = {-60, -330}, fulgora = {-40, -60}, vulcanus = {0, -100}, aquilo = {0, 0}}
local at = {x = tonumber(ARGS.kv.atx), y = tonumber(ARGS.kv.aty)}
if w[1] == "ready" then
  s.request_to_generate_chunks(AT[P], 14) s.force_generate_chunk_requests()
  for i = 2, #w do if F.technologies[w[i]] then F.technologies[w[i]].researched = true end end
  local c = s.create_entity{name = "steel-chest", position = {at.x + .5, at.y + .5}, force = F} local n
  for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{name = "spidertron"}) do for _, k in pairs{"spider_trunk", "spider_trash", "spider_ammo"} do e.get_inventory(defines.inventory[k]).clear() end n = e.mine{inventory = c.get_inventory(1), force = true} end
  for k, v in pairs(ARGS.kv) do if prototypes.item[k] then c.insert{name = k, count = tonumber(v)} end end
  rcon.print("spider packed " .. tostring(n) .. ", chest " .. serpent.line(c.get_inventory(1).get_contents())) return end
if w[1] == "trunk" then for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do local o = {} for k, v in pairs(ARGS.kv) do if prototypes.item[k] then o[#o + 1] = k .. "=" .. e.get_inventory(defines.inventory.spider_trunk).insert{name = k, count = tonumber(v)} end end rcon.print(table.concat(o, " ")) end return end
if w[1] == "fill" then local o = {}
  for _, e in pairs(s.find_entities_filtered{name = "cargo-landing-pad"}) do for _, p in pairs(e.get_logistic_point()) do local sig = "" for _, f in pairs(p.filters or {}) do sig = sig .. f.name .. f.count end if sig ~= "" and sig ~= storage.sig then storage.sig, storage.flown = sig, {} end      -- a new list: all it asks for flies again
    for _, f in pairs(p.filters or {}) do
    local r = F.recipes[f.name] local miss = f.count - e.get_item_count(f.name) if (not r or r.enabled) and miss > 0 then storage.flown = storage.flown or {} local key = f.name .. "=" .. f.count local had = storage.flown[key] or 0
      if had < f.count then local k = e.insert{name = f.name, count = f.count - had} storage.flown[key] = had + k o[#o + 1] = f.name .. "=" .. k end end end end end
  rcon.print("landed " .. table.concat(o, " ")) return end
for _, e in pairs(s.find_entities_filtered{name = "spidertron"}) do rcon.print("spider " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " hp " .. math.floor(e.health) .. " rockets " .. e.get_inventory(defines.inventory.spider_ammo).get_item_count("rocket") .. " holds " .. serpent.line(e.get_inventory(defines.inventory.spider_trunk).get_contents(), {nocode = true}):sub(1, 400)) end
local g = {} for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end rcon.print("ghosts " .. serpent.line(g):sub(1, 500))
local n = {} for _, e in pairs(s.find_entities_filtered{type = {"unit-spawner", "unit", "spider-unit"}, force = "enemy"}) do n[#n + 1] = e.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end rcon.print(#n .. " foes " .. table.concat(n, " "):sub(1, 700))
