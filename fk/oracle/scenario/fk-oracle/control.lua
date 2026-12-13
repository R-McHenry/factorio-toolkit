-- fk-oracle: the oracle's bare world (SPEC O1-O5; fk/oracle/oracle.py).
--
-- No freeplay, no player, no handler beyond on_init and the lane feeds' on_tick. At game
-- creation it makes:
--   * the surface "oracle": lab tiles everywhere, nothing autoplaced (no ore, trees, water,
--     cliffs or enemies), a fixed seed, always day, peaceful;
--   * the force "oracle": every recipe enabled, no technology researched (fk.oracle may
--     research them all through RCON when a test asks for it);
--   * pollution, evolution and expansion off, so nauvis (kept small and enemy-free by the
--     oracle's map-gen settings) does nothing that could reach a measurement.
-- The script is saved into the map like any scenario's; nothing is registered through RCON.
--
-- The lane feeds (fk/oracle/standin.py, lua_stand_lane): a driver port that takes its items on
-- one lane stands as a belt on its outside cell and a steel chest straight behind it, in line;
-- every tick this script moves one item from the chest onto that lane's back end when the lane
-- has room, as a loader would (a loader's belt stack is 1). It needs no room beside the port, so
-- ports one cell apart each get theirs. The oracle registers a feed in storage.fk_lanes:
-- {belt = LuaEntity, line = 1 (left lane looking downstream) | 2, chest = LuaEntity,
--  items = {names}, k = the last item fed (several items on a lane are fed in turn)}.
local SURFACE, FORCE = "oracle", "oracle"

local function feed_lanes()
  local feeds = storage.fk_lanes
  if not feeds then return end
  for _, f in pairs(feeds) do
    if f.belt.valid and f.chest.valid then
      local line = f.belt.get_transport_line(f.line)
      if line.can_insert_at_back() then
        local inv = f.chest.get_inventory(defines.inventory.chest)
        local n = #f.items
        for j = 0, n - 1 do
          local k = (f.k + j) % n + 1
          local it = f.items[k]
          if inv.get_item_count(it) > 0 and line.insert_at_back({name = it, count = 1}) then
            inv.remove{name = it, count = 1}
            f.k = k
            break
          end
        end
      end
    end
  end
end

script.on_event(defines.events.on_tick, feed_lanes)

script.on_init(function()
  local ms = game.map_settings
  ms.pollution.enabled = false
  ms.enemy_evolution.enabled = false
  ms.enemy_expansion.enabled = false
  local s = game.create_surface(SURFACE, {
    seed = 1,
    width = 0,
    height = 0,
    peaceful_mode = true,
    no_enemies_mode = true,
    starting_area = "none",
    default_enable_all_autoplace_controls = false,
    autoplace_settings = {
      entity = {treat_missing_as_default = false, settings = {}},
      decorative = {treat_missing_as_default = false, settings = {}},
    },
    cliff_settings = {richness = 0},
  })
  s.generate_with_lab_tiles = true
  s.always_day = true
  local f = game.create_force(FORCE)
  f.enable_all_recipes()
end)
