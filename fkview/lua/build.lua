-- One picture's build on the viewer's surface "fkview", on the ground ground.lua and the
-- terrain laid (fkview.viewer.picture fills the __NAMES__). Comments are stripped and the lines
-- joined into one console line.
local s = game.surfaces["fkview"]
local inv = game.create_inventory(1)
local st = inv[1]
st.set_stack({name = "blueprint"})
local imported = st.import_stack("__BP__")
local want = {}
local n = 0
for _, e in pairs(st.get_blueprint_entities() or {}) do want[e.name] = (want[e.name] or 0) + 1 n = n + 1 end
local ghosts = st.build_blueprint({surface = s, force = "player", position = {__AX__, __AY__},
  build_mode = defines.build_mode.forced, skip_fog_of_war = false})
local built, refused, failed = 0, {}, {}
for _, g in pairs(ghosts) do
  if g.valid and g.type == "entity-ghost" then
    local name, pos = g.ghost_name, g.position
    -- silent: no build smoke, which would hang in the air with time paused (SPEC V4)
    local _, ent = g.silent_revive({raise_revive = false})
    if ent then built = built + 1 else
      refused[#refused + 1] = name .. " at " .. pos.x .. "," .. pos.y
      failed[name] = (failed[name] or 0) + 1
    end
  end
end
-- what the game placed no ghost for at all (the ground or another entity in the way)
local have = {}
for _, e in pairs(s.find_entities_filtered({force = "player"})) do
  if e.type ~= "entity-ghost" then have[e.name] = (have[e.name] or 0) + 1 end
end
for name, k in pairs(want) do
  local d = k - (have[name] or 0) - (failed[name] or 0)
  if d > 0 then refused[#refused + 1] = d .. " " .. name .. " placed nowhere" end
end
-- modules and the like are part of what is built: each request into its own slot (2.0's
-- insert_plan: an item, and the inventory and stack it goes to)
local modules, missed = 0, 0
for _, p in pairs(s.find_entities_filtered({type = "item-request-proxy"})) do
  local t = p.proxy_target
  for _, plan in pairs(p.insert_plan or {}) do
    for _, at in pairs((plan.items or {}).in_inventory or {}) do
      local slot = t and t.get_inventory(at.inventory)
      if slot and slot[at.stack + 1].set_stack({name = plan.id.name, count = at.count or 1, quality = plan.id.quality}) then
        modules = modules + 1 else missed = missed + 1 end
    end
  end
  p.destroy()
end
-- an unpowered machine's alt-mode mark blinks with real time: a run state, never shown (SPEC
-- V4). Each entity's own buffer is filled; no entity is added and no time passes.
for _, e in pairs(s.find_entities()) do
  local ok, size = pcall(function() return e.electric_buffer_size end)
  if ok and size and size > 0 then e.energy = size end
end
inv.destroy()
helpers.write_file("__OUT__", helpers.table_to_json({surface = s.index, imported = imported,
  blueprint_entities = n, built = built, refused = refused, modules = modules, modules_missed = missed}))
