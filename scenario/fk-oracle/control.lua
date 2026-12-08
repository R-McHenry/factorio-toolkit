-- fk-oracle: the oracle's bare world (SPEC.md O1-O5; fkcore/oracle.py).
--
-- No freeplay, no player, no handler beyond on_init. At game creation it makes:
--   * the surface "oracle": lab tiles everywhere, nothing autoplaced (no ore, trees, water,
--     cliffs or enemies), a fixed seed, always day, peaceful;
--   * the force "oracle": every recipe enabled, no technology researched (fkcore.oracle may
--     research them all through RCON when a test asks for it);
--   * pollution, evolution and expansion off, so nauvis (kept small and enemy-free by the
--     oracle's map-gen settings) does nothing that could reach a measurement.
-- The script is saved into the map like any scenario's; nothing is registered through RCON.
local SURFACE, FORCE = "oracle", "oracle"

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
